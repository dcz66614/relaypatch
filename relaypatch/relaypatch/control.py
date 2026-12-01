"""Control events, idempotency, root budgets and no-progress blocking (W04).

This module has no model or network client. Control messages are data:
``ack``, ``progress``, ``heartbeat`` and ``retry_notification`` are recorded
by code and never create an execution intent; only a legal ``task_ready``
transition in ``runtime.Runtime.ready`` does that.

Three separate guarantees live here:

1. Idempotency keys bind a scope (tenant/task) to a request fingerprint.
   The same key with the same payload returns the original result without
   re-running the work; the same key with a different payload is a
   conflict. This is local idempotency only. It does not claim global
   exactly-once: a tool with an external side effect needs its own
   operation key and a state check on the far side.
2. Root budgets are assigned by the trusted host (``register_root``).
   Every execution intent and repair is charged against the root budget,
   not against a per-sub-task budget, so changing a sub-task, handoff or
   idempotency key cannot reset the quota. Charges are atomic
   compare-and-swap updates, so restart and concurrency cannot overrun
   the limit.
3. No-progress blocking is bounded and deterministic. When the same agent
   pair repeats a handoff with the same artifact digest and the same
   passed-condition digest ``NO_PROGRESS_WINDOW`` times in a row, exactly
   one blocking record is written. A new artifact or a changed condition
   clears the block. Independent root tasks never block each other.

Envelope kinds (W01: ``control.ack`` / ``control.progress``) and these
runtime event kinds are related but distinct: ``heartbeat`` and
``retry_notification`` are local runtime events with no envelope kind yet.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Any, Callable, Iterator

from .canonical import (
    SCHEMA_VERSION,
    RelayError,
    canonical,
    check_digest,
    decode,
    digest,
    exact_keys,
    identifier,
)
from .store import Store

CONTROL_KINDS = {"ack", "progress", "heartbeat", "retry_notification"}
CONTROL_EVENT_KEYS = {"schema_version", "kind", "tenant", "task", "handoff",
                      "sequence", "data"}

# Engineering defaults, not spec values: three identical handoffs in a row
# with no new artifact and no changed condition is enough to stop and say
# so. The window is a parameter everywhere it matters, not a hidden constant.
NO_PROGRESS_WINDOW = 3

_CONTROL_TABLES = """
CREATE TABLE IF NOT EXISTS root_budgets (
 tenant TEXT, root_task_id TEXT, lineage_id TEXT, intent_limit INTEGER NOT NULL,
 used INTEGER NOT NULL DEFAULT 0, repair_limit INTEGER NOT NULL,
 repairs_used INTEGER NOT NULL DEFAULT 0, cost_reserved TEXT NOT NULL DEFAULT '0',
 PRIMARY KEY (tenant, root_task_id));
CREATE TABLE IF NOT EXISTS handoff_roots (
 tenant TEXT, task TEXT, handoff TEXT, root_task_id TEXT, lineage_id TEXT,
 PRIMARY KEY (tenant, task, handoff));
CREATE TABLE IF NOT EXISTS idempotency (
 tenant TEXT, task TEXT, key TEXT, fingerprint TEXT, result_digest TEXT,
 result BLOB NOT NULL, PRIMARY KEY (tenant, task, key));
CREATE TABLE IF NOT EXISTS no_progress (
 tenant TEXT, root_task_id TEXT, agent_pair TEXT, artifact_digest TEXT,
 condition_digest TEXT, streak INTEGER NOT NULL,
 PRIMARY KEY (tenant, root_task_id, agent_pair));
CREATE TABLE IF NOT EXISTS blocks (
 tenant TEXT, root_task_id TEXT, agent_pair TEXT, reason TEXT,
 artifact_digest TEXT, condition_digest TEXT, streak INTEGER NOT NULL,
 PRIMARY KEY (tenant, root_task_id, agent_pair));
"""


def ensure_control_tables(store: Store) -> None:
    # One statement at a time, never executescript: executescript issues an
    # implicit COMMIT first, which would commit a caller's in-flight
    # transaction (for example Runtime.ready charging a task budget before
    # the root claim) and break its atomicity.
    for statement in _CONTROL_TABLES.split(";"):
        statement = statement.strip()
        if statement:
            store.db.execute(statement)


@contextmanager
def _maybe_transaction(store: Store) -> Iterator[None]:
    """Open a transaction unless the caller already holds one. Runtime
    methods call these helpers inside their own transaction; a nested
    BEGIN IMMEDIATE would fail, so an active transaction is reused."""
    if store.db.in_transaction:
        yield
    else:
        with store.transaction():
            yield


def control_event(kind: str, *, tenant: str, task: str, handoff: str,
                  sequence: int, data: Any) -> dict[str, Any]:
    """Build one validated control event. Pure data: building it calls no
    model, creates no intent and touches no database."""
    if kind not in CONTROL_KINDS:
        raise RelayError("unknown control event kind")
    identifier(tenant)
    identifier(task)
    identifier(handoff)
    if type(sequence) is not int or sequence < 0:
        raise RelayError("control sequence must be a non-negative integer")
    canonical(data)
    event = {"schema_version": SCHEMA_VERSION, "kind": kind, "tenant": tenant,
             "task": task, "handoff": handoff, "sequence": sequence, "data": data}
    exact_keys(event, CONTROL_EVENT_KEYS)
    return event


def register_root(store: Store, tenant: str, root_task_id: str, lineage_id: str,
                  *, intent_limit: int = 16, repair_limit: int = 2,
                  cost_reserved: str = "0") -> dict[str, Any]:
    """Register a root budget. Only the trusted host calls this: the ids and
    the limits come from the workflow definition, never from model content.
    Re-registering the same root with the same lineage and limits is a
    no-op; changing any of them is an error."""
    ensure_control_tables(store)
    identifier(tenant)
    identifier(root_task_id)
    identifier(lineage_id)
    if type(intent_limit) is not int or not 1 <= intent_limit <= 1_000_000:
        raise RelayError("invalid root intent limit")
    if type(repair_limit) is not int or not 0 <= repair_limit <= 1_000_000:
        raise RelayError("invalid root repair limit")
    if not isinstance(cost_reserved, str):
        raise RelayError("cost_reserved must be a decimal string")
    from decimal import Decimal, InvalidOperation

    try:
        reserved = Decimal(cost_reserved)
    except InvalidOperation as exc:
        raise RelayError("invalid cost_reserved decimal string") from exc
    if not reserved.is_finite() or reserved < 0:
        raise RelayError("cost_reserved must be finite and non-negative")
    with _maybe_transaction(store):
        row = store.db.execute(
            "SELECT lineage_id,intent_limit,repair_limit,cost_reserved FROM root_budgets"
            " WHERE tenant=? AND root_task_id=?", (tenant, root_task_id)).fetchone()
        if row is None:
            store.db.execute(
                "INSERT INTO root_budgets VALUES (?, ?, ?, ?, 0, ?, 0, ?)",
                (tenant, root_task_id, lineage_id, intent_limit, repair_limit, cost_reserved))
        elif (row["lineage_id"], row["intent_limit"], row["repair_limit"],
              row["cost_reserved"]) != (lineage_id, intent_limit, repair_limit, cost_reserved):
            raise RelayError("root already registered with different lineage or limits")
    return root_budget(store, tenant, root_task_id)


def root_budget(store: Store, tenant: str, root_task_id: str) -> dict[str, Any]:
    ensure_control_tables(store)
    identifier(tenant)
    identifier(root_task_id)
    row = store.db.execute(
        "SELECT lineage_id,intent_limit,used,repair_limit,repairs_used,cost_reserved"
        " FROM root_budgets WHERE tenant=? AND root_task_id=?",
        (tenant, root_task_id)).fetchone()
    if row is None:
        raise RelayError("root not registered; trusted host must register it first")
    return {"tenant": tenant, "root_task_id": root_task_id, **dict(row)}


def claim_root_intent(store: Store, tenant: str, root_task_id: str) -> int:
    """Atomically charge one execution intent against the root budget.
    Returns the new used count. The conditional UPDATE is the guard:
    concurrent claims cannot overrun the limit, and a restart cannot
    lose a charge that was already committed."""
    ensure_control_tables(store)
    identifier(tenant)
    identifier(root_task_id)
    with _maybe_transaction(store):
        updated = store.db.execute(
            "UPDATE root_budgets SET used=used+1 WHERE tenant=? AND root_task_id=? AND used<intent_limit",
            (tenant, root_task_id)).rowcount
        if updated != 1:
            raise RelayError("root execution intent budget exceeded; no new execution ticket")
        used = store.db.execute(
            "SELECT used FROM root_budgets WHERE tenant=? AND root_task_id=?",
            (tenant, root_task_id)).fetchone()["used"]
    return used


def claim_root_repair(store: Store, tenant: str, root_task_id: str) -> int:
    ensure_control_tables(store)
    identifier(tenant)
    identifier(root_task_id)
    with _maybe_transaction(store):
        updated = store.db.execute(
            "UPDATE root_budgets SET repairs_used=repairs_used+1 WHERE tenant=? AND root_task_id=? AND repairs_used<repair_limit",
            (tenant, root_task_id)).rowcount
        if updated != 1:
            raise RelayError("root repair budget exceeded")
        used = store.db.execute(
            "SELECT repairs_used FROM root_budgets WHERE tenant=? AND root_task_id=?",
            (tenant, root_task_id)).fetchone()["repairs_used"]
    return used


def bind_handoff_root(store: Store, tenant: str, task: str, handoff: str,
                      root_task_id: str, lineage_id: str) -> dict[str, Any]:
    """Bind one handoff to a registered root. A handoff bound to one root
    can never be rebound to another, so a sub-task cannot escape its root
    budget by changing ids."""
    ensure_control_tables(store)
    identifier(tenant)
    identifier(task)
    identifier(handoff)
    registered = root_budget(store, tenant, root_task_id)
    if lineage_id != registered["lineage_id"]:
        raise RelayError("lineage does not match the registered root")
    with _maybe_transaction(store):
        row = store.db.execute(
            "SELECT root_task_id,lineage_id FROM handoff_roots WHERE tenant=? AND task=? AND handoff=?",
            (tenant, task, handoff)).fetchone()
        if row is None:
            store.db.execute("INSERT INTO handoff_roots VALUES (?, ?, ?, ?, ?)",
                             (tenant, task, handoff, root_task_id, lineage_id))
        elif (row["root_task_id"], row["lineage_id"]) != (root_task_id, lineage_id):
            raise RelayError("handoff already bound to another root")
    return {"tenant": tenant, "task": task, "handoff": handoff,
            "root_task_id": root_task_id, "lineage_id": lineage_id}


def handoff_root(store: Store, tenant: str, task: str, handoff: str) -> dict[str, Any] | None:
    ensure_control_tables(store)
    identifier(tenant)
    identifier(task)
    identifier(handoff)
    row = store.db.execute(
        "SELECT root_task_id,lineage_id FROM handoff_roots WHERE tenant=? AND task=? AND handoff=?",
        (tenant, task, handoff)).fetchone()
    if row is None:
        return None
    return {"tenant": tenant, "task": task, "handoff": handoff, **dict(row)}


def _agent_pair(sender: str, receiver: str) -> str:
    return identifier(sender) + "->" + identifier(receiver)


def record_attempt(store: Store, tenant: str, root_task_id: str, sender: str,
                   receiver: str, artifact_digest: str, condition_digest: str,
                   *, window: int = NO_PROGRESS_WINDOW) -> dict[str, Any]:
    """Record one handoff attempt by an agent pair under a root task.
    Returns {"blocked": bool, "streak": int, "block": dict | None}. When
    the same pair repeats the same artifact and the same passed-condition
    digest ``window`` times in a row, exactly one blocking record is
    written; further identical attempts keep returning that same record.
    A new artifact or a changed condition clears the block and restarts
    the streak. Independent root tasks have separate rows and never block
    each other."""
    ensure_control_tables(store)
    identifier(tenant)
    identifier(root_task_id)
    pair = _agent_pair(sender, receiver)
    check_digest(artifact_digest)
    check_digest(condition_digest)
    if type(window) is not int or not 1 <= window <= 100:
        raise RelayError("no-progress window must be between 1 and 100")
    with _maybe_transaction(store):
        block = store.db.execute(
            "SELECT reason,artifact_digest,condition_digest,streak FROM blocks"
            " WHERE tenant=? AND root_task_id=? AND agent_pair=?",
            (tenant, root_task_id, pair)).fetchone()
        if block is not None:
            if (block["artifact_digest"], block["condition_digest"]) != (artifact_digest, condition_digest):
                store.db.execute("DELETE FROM blocks WHERE tenant=? AND root_task_id=? AND agent_pair=?",
                                 (tenant, root_task_id, pair))
                store.db.execute("DELETE FROM no_progress WHERE tenant=? AND root_task_id=? AND agent_pair=?",
                                 (tenant, root_task_id, pair))
            else:
                return {"blocked": True, "streak": block["streak"],
                        "block": {"tenant": tenant, "root_task_id": root_task_id,
                                  "agent_pair": pair, **dict(block)}}
        row = store.db.execute(
            "SELECT artifact_digest,condition_digest,streak FROM no_progress"
            " WHERE tenant=? AND root_task_id=? AND agent_pair=?",
            (tenant, root_task_id, pair)).fetchone()
        if row is not None and (row["artifact_digest"], row["condition_digest"]) == (artifact_digest, condition_digest):
            streak = row["streak"] + 1
        else:
            streak = 1
        store.db.execute(
            "INSERT INTO no_progress VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(tenant, root_task_id, agent_pair) DO UPDATE SET"
            " artifact_digest=excluded.artifact_digest,"
            " condition_digest=excluded.condition_digest, streak=excluded.streak",
            (tenant, root_task_id, pair, artifact_digest, condition_digest, streak))
        if streak < window:
            return {"blocked": False, "streak": streak, "block": None}
        store.db.execute(
            "INSERT INTO blocks VALUES (?, ?, ?, 'no_progress', ?, ?, ?)",
            (tenant, root_task_id, pair, artifact_digest, condition_digest, streak))
        return {"blocked": True, "streak": streak,
                "block": {"tenant": tenant, "root_task_id": root_task_id, "agent_pair": pair,
                          "reason": "no_progress", "artifact_digest": artifact_digest,
                          "condition_digest": condition_digest, "streak": streak}}


def apply_idempotent(store: Store, tenant: str, task: str, key: str,
                     payload: Any, work: Callable[[], Any]) -> Any:
    """Run ``work`` once per idempotency key, keyed by the payload's
    fingerprint. The same key with the same payload returns the stored
    result without re-running the work; the same key with a different
    payload is a conflict. ``work`` must be a local, deterministic
    function that opens no transaction of its own. This is local
    idempotency only and never a claim of global exactly-once."""
    ensure_control_tables(store)
    identifier(tenant)
    identifier(task)
    identifier(key)
    fingerprint = digest(payload)
    with _maybe_transaction(store):
        row = store.db.execute(
            "SELECT fingerprint,result_digest,result FROM idempotency"
            " WHERE tenant=? AND task=? AND key=?", (tenant, task, key)).fetchone()
        if row is not None:
            if row["fingerprint"] != fingerprint:
                raise RelayError("idempotency key reused with a different payload")
            result = decode(row["result"])
            if digest(result) != row["result_digest"] or canonical(result) != row["result"]:
                raise RelayError("idempotency record integrity failure")
            return result
        result = work()
        canonical(result)
        store.db.execute("INSERT INTO idempotency VALUES (?, ?, ?, ?, ?, ?)",
                         (tenant, task, key, fingerprint, digest(result), canonical(result)))
        return result


def control_counts(store: Store) -> dict[str, int]:
    """How many control records exist. Used by audit tooling, not by the
    runtime path: control events themselves are counted in Runtime.audit
    through the event chain."""
    ensure_control_tables(store)
    out = {}
    for table in ("root_budgets", "handoff_roots", "idempotency", "no_progress", "blocks"):
        out[table] = store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    return out
