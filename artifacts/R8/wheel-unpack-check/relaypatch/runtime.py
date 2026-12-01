"""Deterministic handoff control. This module has no model or network client."""
from __future__ import annotations

import sqlite3
from typing import Any

from .canonical import RelayError, canonical, check_digest, decode, digest, exact_keys, identifier
from .control import (
    bind_handoff_root,
    claim_root_intent,
    control_event,
    ensure_control_tables,
    handoff_root,
)
from .store import Store, fields_checked

ENVELOPE_KEYS = {"protocol", "tenant", "task", "handoff_id", "idempotency_key", "source",
    "receiver", "epoch", "request_id", "artifact_digest", "required_fields", "contract"}
ERROR_CODES = {"missing_required_evidence", "missing_base", "stale_revision", "epoch_changed",
    "401", "403", "invalid_credentials", "forbidden", "scope_violation", "rate_limited",
    "network_timeout", "budget_exceeded", "schema_hash_mismatch", "unsupported_native", "verification_failed"}


def validate_envelope(value: Any) -> dict[str, Any]:
    canonical(value)
    exact_keys(value, ENVELOPE_KEYS)
    if value["protocol"] != "relaypatch/0" or value["contract"] != "exact_projection/v1":
        raise RelayError("unsupported envelope protocol or task contract")
    for key in ("tenant", "task", "handoff_id", "idempotency_key", "source", "receiver", "epoch", "request_id"):
        identifier(value[key])
    check_digest(value["artifact_digest"])
    result = dict(value)
    result["required_fields"] = fields_checked(value["required_fields"])
    return result


class Runtime:
    def __init__(self, store: Store, max_execution_intents: int = 16) -> None:
        if type(max_execution_intents) is not int or not 1 <= max_execution_intents <= 1_000_000:
            raise RelayError("invalid trusted task execution limit")
        self.store = store
        self.max_execution_intents = max_execution_intents

    def _row(self, tenant: str, task: str, handoff: str) -> sqlite3.Row:
        self.store.scope(tenant, task)
        identifier(handoff)
        row = self.store.db.execute("SELECT * FROM handoffs WHERE tenant=? AND task=? AND handoff=?", (tenant, task, handoff)).fetchone()
        if row is None:
            raise RelayError("handoff unavailable")
        parsed = decode(row["envelope"])
        if digest(parsed) != row["envelope_digest"] or canonical(parsed) != row["envelope"]:
            raise RelayError("envelope integrity failure")
        return row

    def _event(self, tenant: str, task: str, handoff: str, key: str, kind: str, data: Any) -> str:
        old = self.store.db.execute("SELECT digest,payload FROM events WHERE tenant=? AND task=? AND handoff=? AND event_key=?", (tenant, task, handoff, key)).fetchone()
        if old:
            body = decode(old["payload"])
            if body["kind"] != kind or canonical(body["data"]) != canonical(data) or digest(body) != old["digest"]:
                raise RelayError("event idempotency conflict or corruption")
            return old["digest"]
        last = self.store.db.execute("SELECT seq,digest FROM events WHERE tenant=? AND task=? AND handoff=? ORDER BY seq DESC LIMIT 1", (tenant, task, handoff)).fetchone()
        body = {"sequence": last["seq"] + 1 if last else 1, "previous": last["digest"] if last else None,
            "kind": kind, "data": data}
        ref = digest(body)
        self.store.db.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tenant, task, handoff, body["sequence"], key, ref, canonical(body)))
        return ref

    def _reserve_request(self, tenant: str, task: str, receiver: str, epoch: str, request: str, handoff: str) -> None:
        try:
            self.store.db.execute("INSERT INTO request_uses VALUES (?, ?, ?, ?, ?, ?)", (tenant, task, receiver, epoch, request, handoff))
        except sqlite3.IntegrityError as exc:
            raise RelayError("request identity already used; allocate a new request") from exc

    def status(self, tenant: str, task: str, handoff: str) -> dict[str, Any]:
        row = self._row(tenant, task, handoff)
        return {"handoff_id": handoff, "state": row["state"], "epoch": row["epoch"],
            "request_id": row["request_id"], "repairs": row["repairs"], "fallbacks": row["fallbacks"], "error_code": row["error_code"]}

    def offer(self, envelope: Any) -> dict[str, Any]:
        env = validate_envelope(envelope)
        tenant, task, handoff = env["tenant"], env["task"], env["handoff_id"]
        ref = digest(env)
        with self.store.transaction():
            old = self.store.db.execute("SELECT handoff,envelope_digest FROM handoffs WHERE tenant=? AND task=? AND idem=?", (tenant, task, env["idempotency_key"])).fetchone()
            if old:
                if old["envelope_digest"] != ref:
                    raise RelayError("idempotency key reused with a different payload")
                return self.status(tenant, task, old["handoff"])
            if self.store.db.execute("SELECT 1 FROM handoffs WHERE tenant=? AND task=? AND handoff=?", (tenant, task, handoff)).fetchone():
                raise RelayError("handoff identity already exists")
            self.store.require_epoch(tenant, task, env["receiver"], env["epoch"])
            self.store.db.execute("INSERT OR IGNORE INTO task_budgets (tenant,task,intent_limit) VALUES (?, ?, ?)", (tenant, task, self.max_execution_intents))
            self._reserve_request(tenant, task, env["receiver"], env["epoch"], env["request_id"], handoff)
            self.store.db.execute("INSERT INTO handoffs (tenant,task,handoff,idem,envelope_digest,envelope,state,epoch,request_id) VALUES (?, ?, ?, ?, ?, ?, 'OFFERED', ?, ?)",
                (tenant, task, handoff, env["idempotency_key"], ref, canonical(env), env["epoch"], env["request_id"]))
            self._event(tenant, task, handoff, "offer", "offer", {"envelope_digest": ref})
        return self.status(tenant, task, handoff)

    def accept(self, tenant: str, task: str, handoff: str) -> dict[str, Any]:
        with self.store.transaction():
            row = self._row(tenant, task, handoff)
            if row["state"] == "OFFERED":
                self.store.db.execute("UPDATE handoffs SET state='ACCEPTED' WHERE tenant=? AND task=? AND handoff=?", (tenant, task, handoff))
                self._event(tenant, task, handoff, "accept", "accept", {})
            elif row["state"] not in ("ACCEPTED", "READY", "COMPLETED"):
                raise RelayError("cannot accept in this state")
        return self.status(tenant, task, handoff)

    def ack(self, tenant: str, task: str, handoff: str, message_id: str) -> dict[str, Any]:
        identifier(message_id)
        with self.store.transaction():
            self._row(tenant, task, handoff)
            self._event(tenant, task, handoff, "ack:" + message_id, "ack", {"message_id": message_id})
        return self.status(tenant, task, handoff)

    def record_control(self, tenant: str, task: str, handoff: str, kind: str,
                       sequence: int, data: Any) -> dict[str, Any]:
        """Record one control event (ack / progress / heartbeat /
        retry_notification). Code only: recording it never creates an
        execution intent, charges no budget and calls no model. Replaying
        the same kind, sequence and data returns the original event
        digest; the same kind and sequence with different data conflicts."""
        event = control_event(kind, tenant=tenant, task=task, handoff=handoff,
                              sequence=sequence, data=data)
        with self.store.transaction():
            self._row(tenant, task, handoff)
            ref = self._event(tenant, task, handoff, f"control:{kind}:{sequence}",
                              kind, {"sequence": sequence, "data": data})
        return {"event_digest": ref, "kind": event["kind"], "sequence": sequence}

    def bind_root(self, tenant: str, task: str, handoff: str, root_task_id: str,
                  lineage_id: str) -> dict[str, Any]:
        """Bind a handoff to a root registered by the trusted host. The
        binding is permanent: a later attempt to bind the same handoff to
        another root fails, so a sub-task cannot escape its root budget."""
        self._row(tenant, task, handoff)
        return bind_handoff_root(self.store, tenant, task, handoff, root_task_id, lineage_id)

    def ready(self, tenant: str, task: str, handoff: str, receipt_ref: str) -> dict[str, Any]:
        """Return a persisted execution ticket, never execute it or call a model."""
        with self.store.transaction():
            row = self._row(tenant, task, handoff)
            if row["state"] not in ("ACCEPTED", "READY"):
                raise RelayError("task cannot become ready in this state")
            env = decode(row["envelope"])
            receipt = self.store.receipt(tenant, task, receipt_ref)
            expected = {"receiver": env["receiver"], "epoch": row["epoch"], "request_id": row["request_id"], "source_digest": env["artifact_digest"]}
            if any(receipt[key] != value for key, value in expected.items()):
                raise RelayError("receipt belongs to another receiver, request, epoch or artifact")
            required = env["required_fields"]
            if row["fallbacks"]:
                required = None  # Explicit full-object selection is not a bounded field projection.
            if receipt["fields"] != required:
                raise RelayError("materialized fields do not satisfy this delivery contract")
            ticket = digest({"tenant": tenant, "task": task, "handoff": handoff, "epoch": row["epoch"], "request_id": row["request_id"]})
            charged = self.store.db.execute("SELECT 1 FROM execution_intents WHERE tenant=? AND task=? AND ticket=?", (tenant, task, ticket)).fetchone()
            if not charged:
                updated = self.store.db.execute("UPDATE task_budgets SET used=used+1 WHERE tenant=? AND task=? AND used<intent_limit", (tenant, task)).rowcount
                if updated != 1:
                    raise RelayError("task execution intent budget exceeded; no new execution ticket")
                bound = handoff_root(self.store, tenant, task, handoff)
                if bound is not None:
                    # Same transaction: a root-budget failure rolls back
                    # the task-budget charge and the ticket with it.
                    claim_root_intent(self.store, tenant, bound["root_task_id"])
                self.store.db.execute("INSERT INTO execution_intents VALUES (?, ?, ?, ?, ?, ?)", (tenant, task, ticket, handoff, row["epoch"], row["request_id"]))
            self._event(tenant, task, handoff, "ready:" + row["epoch"] + ":" + row["request_id"], "task_ready", {"ticket": ticket, "receipt_digest": receipt_ref})
            self.store.db.execute("UPDATE handoffs SET state='READY',ticket=? WHERE tenant=? AND task=? AND handoff=?", (ticket, tenant, task, handoff))
        return {"ticket": ticket, "request_id": row["request_id"], "state": "READY"}

    def complete(self, tenant: str, task: str, handoff: str, ticket: str, result: Any) -> dict[str, Any]:
        result_ref = digest(result)
        with self.store.transaction():
            row = self._row(tenant, task, handoff)
            if ticket != row["ticket"]:
                raise RelayError("execution ticket mismatch")
            if row["state"] in ("COMPLETED", "ERROR") and row["completion"] is not None:
                self._verify_derived_state(row, self.events(tenant, task, handoff))
                if row["result_digest"] != result_ref:
                    raise RelayError("completed task replay changed its result")
                return decode(row["completion"])
            if row["state"] != "READY":
                raise RelayError("task has no active execution ticket")
            env = decode(row["envelope"])
            self.store.require_epoch(tenant, task, env["receiver"], row["epoch"])
            source = self.store.get(tenant, task, env["artifact_digest"])
            expected = {key: source[key] for key in env["required_fields"]}
            passed = canonical(expected) == canonical(result)
            completion = {"handoff_id": handoff, "request_id": row["request_id"], "ticket": ticket,
                "result_digest": result_ref, "passed": passed, "validator": "exact_projection/v1",
                "scope": "exact selected JSON fields; not general semantic correctness",
                "state": "COMPLETED" if passed else "ERROR"}
            self._event(tenant, task, handoff, "complete:" + row["epoch"] + ":" + row["request_id"], "complete" if passed else "verification_error", completion)
            self.store.db.execute("UPDATE handoffs SET state=?,completion=?,result_digest=?,error_code=? WHERE tenant=? AND task=? AND handoff=?",
                (completion["state"], canonical(completion), result_ref, None if passed else "verification_failed", tenant, task, handoff))
        return completion

    def error(self, tenant: str, task: str, handoff: str, code: str) -> dict[str, Any]:
        identifier(code)
        if code not in ERROR_CODES:
            raise RelayError("unrecognized error classification")
        with self.store.transaction():
            row = self._row(tenant, task, handoff)
            if row["state"] == "COMPLETED":
                raise RelayError("completed task is terminal")
            if row["state"] == "ERROR" and row["error_code"] is not None:
                if row["error_code"] != code:
                    raise RelayError("an existing error cannot be relabeled to obtain retries")
                return self.status(tenant, task, handoff)
            self._event(tenant, task, handoff, "error:" + row["epoch"] + ":" + row["request_id"], "error", {"code": code})
            self.store.db.execute("UPDATE handoffs SET state='ERROR',error_code=? WHERE tenant=? AND task=? AND handoff=?", (code, tenant, task, handoff))
        return self.status(tenant, task, handoff)

    def retry(self, tenant: str, task: str, handoff: str, epoch: str,
              request_id: str, full_context: bool = False) -> dict[str, Any]:
        identifier(request_id)
        if type(full_context) is not bool:
            raise RelayError("full_context must be boolean")
        with self.store.transaction():
            row = self._row(tenant, task, handoff)
            if row["state"] != "ERROR":
                raise RelayError("only an errored attempt can be repaired")
            if row["error_code"] != "missing_required_evidence":
                raise RelayError("this error is not eligible for automatic evidence repair")
            if full_context:
                if row["repairs"] != 2 or row["fallbacks"] >= 1:
                    raise RelayError("one full-context fallback is allowed after two repairs")
            elif row["repairs"] >= 2 or row["fallbacks"]:
                raise RelayError("repair budget exhausted")
            env = decode(row["envelope"])
            self.store.require_epoch(tenant, task, env["receiver"], epoch)
            self._reserve_request(tenant, task, env["receiver"], epoch, request_id, handoff)
            self._event(tenant, task, handoff, "retry:" + epoch + ":" + request_id, "full_context_fallback" if full_context else "repair", {"epoch": epoch, "request_id": request_id})
            self.store.db.execute("UPDATE handoffs SET state='ACCEPTED',epoch=?,request_id=?,repairs=?,fallbacks=?,ticket=NULL,completion=NULL,result_digest=NULL,error_code=NULL WHERE tenant=? AND task=? AND handoff=?",
                (epoch, request_id, row["repairs"] + (not full_context), row["fallbacks"] + full_context, tenant, task, handoff))
        return self.status(tenant, task, handoff)

    def events(self, tenant: str, task: str, handoff: str) -> list[dict[str, Any]]:
        self._row(tenant, task, handoff)
        rows = self.store.db.execute("SELECT seq,digest,payload FROM events WHERE tenant=? AND task=? AND handoff=? ORDER BY seq", (tenant, task, handoff)).fetchall()
        previous = None
        out = []
        for seq, row in enumerate(rows, 1):
            body = decode(row["payload"])
            if row["seq"] != seq or body["sequence"] != seq or body["previous"] != previous or digest(body) != row["digest"] or canonical(body) != row["payload"]:
                raise RelayError("event chain integrity failure")
            out.append({**body, "digest": row["digest"]})
            previous = row["digest"]
        return out

    def budget(self, tenant: str, task: str) -> dict[str, int]:
        self.store.scope(tenant, task)
        row = self.store.db.execute("SELECT intent_limit,used FROM task_budgets WHERE tenant=? AND task=?", (tenant, task)).fetchone()
        if row is None:
            raise RelayError("task budget unavailable")
        return dict(row)

    def _verify_derived_state(self, row: sqlite3.Row, events: list[dict[str, Any]]) -> None:
        """Cross-check mutable SQLite projections against the hash-checked event log."""
        env = decode(row["envelope"])
        expected: dict[str, Any] = {"state": None, "ticket": None, "completion": None,
            "result_digest": None, "error_code": None, "epoch": env["epoch"],
            "request_id": env["request_id"], "repairs": 0, "fallbacks": 0}
        for event in events:
            kind, data = event["kind"], event["data"]
            if kind == "offer":
                if data != {"envelope_digest": row["envelope_digest"]}:
                    raise RelayError("offer/envelope integrity failure")
                expected["state"] = "OFFERED"
            elif kind == "accept":
                expected["state"] = "ACCEPTED"
            elif kind == "task_ready":
                expected.update(state="READY", ticket=data["ticket"])
            elif kind in ("complete", "verification_error"):
                passed = kind == "complete"
                if type(data.get("passed")) is not bool or data["passed"] != passed or data["ticket"] != expected["ticket"] or data["request_id"] != expected["request_id"] or data["handoff_id"] != row["handoff"]:
                    raise RelayError("completion event integrity failure")
                state = "COMPLETED" if passed else "ERROR"
                if data["state"] != state:
                    raise RelayError("completion event state mismatch")
                expected.update(state=state, completion=canonical(data), result_digest=data["result_digest"],
                    error_code=None if passed else "verification_failed")
            elif kind == "error":
                expected.update(state="ERROR", error_code=data["code"])
            elif kind in ("repair", "full_context_fallback"):
                expected.update(state="ACCEPTED", epoch=data["epoch"], request_id=data["request_id"],
                    ticket=None, completion=None, result_digest=None, error_code=None)
                expected["repairs" if kind == "repair" else "fallbacks"] += 1
            elif kind in ("progress", "heartbeat", "retry_notification"):
                pass  # Control events never change the derived handoff state.
            elif kind != "ack":
                raise RelayError("unknown control event")
        if any(row[key] != value for key, value in expected.items()):
            raise RelayError("handoff state/completion projection does not match event evidence")

    def audit(self) -> dict[str, int]:
        counts = self.store.audit_artifacts()
        rows = self.store.db.execute("SELECT tenant,task,handoff FROM handoffs").fetchall()
        counts["handoffs"] = len(rows)
        counts["events"] = 0
        for row in rows:
            events = self.events(*row)
            self._verify_derived_state(self._row(*row), events)
            counts["events"] += len(events)
        budgets = self.store.db.execute("SELECT tenant,task,intent_limit,used FROM task_budgets").fetchall()
        for budget in budgets:
            actual = self.store.db.execute("SELECT COUNT(*) FROM execution_intents WHERE tenant=? AND task=?", (budget["tenant"], budget["task"])).fetchone()[0]
            if type(budget["used"]) is not int or type(budget["intent_limit"]) is not int or not 0 <= budget["used"] <= budget["intent_limit"] or budget["used"] != actual:
                raise RelayError("task budget integrity failure")
        counts["task_budgets"] = len(budgets)
        ensure_control_tables(self.store)
        roots = self.store.db.execute("SELECT tenant,root_task_id,intent_limit,used,repair_limit,repairs_used FROM root_budgets").fetchall()
        for root in roots:
            if not 0 <= root["used"] <= root["intent_limit"] or not 0 <= root["repairs_used"] <= root["repair_limit"]:
                raise RelayError("root budget integrity failure")
        counts["root_budgets"] = len(roots)
        return counts
