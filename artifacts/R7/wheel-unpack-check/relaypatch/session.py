"""Provider sessions and delivery records (W05).

This module has no model or network client. It records what was delivered,
to whom, in which request — never what a model understood. A receipt's
meaning stays ``available_not_understood`` (see ``Store.materialize``):
a hash and a receipt are not model understanding or memory.

Four evidence layers are kept apart:

- ``stored``: the object is in the store, digest-verified on read.
- ``materialized``: the worker holds the exact fields locally (a receipt).
- ``submitted``: the fields were sent into this model request.
- ``continuable``: the provider reported a session and a revision it can
  continue from.

A closed revision is recorded as ``unknown``. A model revision is never
guessed from an alias or a date: ``revision_visibility`` is either
``provider_reported`` (the provider returned the revision) or ``unknown``.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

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

LAYERS = {"stored", "materialized", "submitted", "continuable"}
DELIVERY_METHODS = {"exact_projection", "full_context", "cache_hit", "not_provided"}
REVISION_VISIBILITY = {"provider_reported", "unknown"}
SESSION_KEYS = {"schema_version", "provider", "model_revision", "revision_visibility",
                "session_id", "epoch", "request_id", "artifact_digest", "fragments",
                "delivery", "layer", "system_prompt_digest", "template_digest"}

_SESSION_TABLES = """
CREATE TABLE IF NOT EXISTS provider_sessions (
 tenant TEXT, task TEXT, session_id TEXT, provider TEXT,
 model_revision TEXT NOT NULL, revision_visibility TEXT NOT NULL,
 epoch TEXT NOT NULL, PRIMARY KEY (tenant, task, session_id));
CREATE TABLE IF NOT EXISTS deliveries (
 tenant TEXT, task TEXT, delivery_digest TEXT, session_id TEXT,
 epoch TEXT NOT NULL, request_id TEXT NOT NULL, artifact_digest TEXT NOT NULL,
 receipt_digest TEXT, layer TEXT NOT NULL, delivery TEXT NOT NULL,
 fragments BLOB NOT NULL, provider TEXT NOT NULL, model_revision TEXT NOT NULL,
 system_prompt_digest TEXT NOT NULL, template_digest TEXT NOT NULL,
 PRIMARY KEY (tenant, task, delivery_digest));
"""


def ensure_session_tables(store: Store) -> None:
    # One statement at a time, never executescript: executescript issues an
    # implicit COMMIT first, which would commit a caller's in-flight
    # transaction (see W04, artifacts/W04/control_lineage.md §4).
    for statement in _SESSION_TABLES.split(";"):
        statement = statement.strip()
        if statement:
            store.db.execute(statement)


@contextmanager
def _maybe_transaction(store: Store) -> Iterator[None]:
    if store.db.in_transaction:
        yield
    else:
        with store.transaction():
            yield


def _check_revision(model_revision: str, revision_visibility: str) -> None:
    if revision_visibility not in REVISION_VISIBILITY:
        raise RelayError("unknown revision visibility")
    if revision_visibility == "unknown":
        if model_revision != "unknown":
            raise RelayError("a closed revision must be recorded as unknown")
    elif model_revision in ("", "unknown"):
        raise RelayError("a provider-reported revision must name the revision")


def session_record(*, provider: str, model_revision: str, session_id: str,
                   epoch: str, request_id: str, artifact_digest: str,
                   fragments: Any, delivery: str, layer: str,
                   system_prompt_digest: str, template_digest: str,
                   revision_visibility: str = "provider_reported") -> dict[str, Any]:
    """Build one validated delivery record. Pure data: building it calls
    no model, touches no database and proves nothing about understanding."""
    identifier(provider)
    identifier(session_id)
    identifier(epoch)
    identifier(request_id)
    check_digest(artifact_digest)
    check_digest(system_prompt_digest)
    check_digest(template_digest)
    if delivery not in DELIVERY_METHODS:
        raise RelayError("unknown delivery method")
    if layer not in LAYERS:
        raise RelayError("unknown evidence layer")
    _check_revision(model_revision, revision_visibility)
    canonical(fragments)
    record = {"schema_version": SCHEMA_VERSION, "provider": provider,
              "model_revision": model_revision,
              "revision_visibility": revision_visibility,
              "session_id": session_id, "epoch": epoch, "request_id": request_id,
              "artifact_digest": artifact_digest, "fragments": fragments,
              "delivery": delivery, "layer": layer,
              "system_prompt_digest": system_prompt_digest,
              "template_digest": template_digest}
    exact_keys(record, SESSION_KEYS)
    return record


def register_provider_session(store: Store, tenant: str, task: str, provider: str,
                              model_revision: str, session_id: str, epoch: str,
                              *, revision_visibility: str = "provider_reported") -> dict[str, Any]:
    """Register a provider session. Re-registering the same session with
    the same values is a no-op; changing the provider or the revision is
    an error. An epoch change is not silent: use
    ``rotate_provider_session`` for that."""
    ensure_session_tables(store)
    identifier(tenant)
    identifier(task)
    identifier(provider)
    identifier(session_id)
    identifier(epoch)
    _check_revision(model_revision, revision_visibility)
    with _maybe_transaction(store):
        row = store.db.execute(
            "SELECT provider,model_revision,revision_visibility,epoch FROM provider_sessions"
            " WHERE tenant=? AND task=? AND session_id=?", (tenant, task, session_id)).fetchone()
        if row is None:
            store.db.execute(
                "INSERT INTO provider_sessions VALUES (?, ?, ?, ?, ?, ?, ?)",
                (tenant, task, session_id, provider, model_revision, revision_visibility, epoch))
        elif (row["provider"], row["model_revision"], row["revision_visibility"],
              row["epoch"]) != (provider, model_revision, revision_visibility, epoch):
            raise RelayError("provider session already registered with different values")
    return provider_session(store, tenant, task, session_id)


def rotate_provider_session(store: Store, tenant: str, task: str, session_id: str,
                            epoch: str, *, model_revision: str | None = None) -> dict[str, Any]:
    """Rotate a provider session to a new epoch, explicitly. The old epoch
    stays recorded in past deliveries; nothing is rewritten."""
    ensure_session_tables(store)
    identifier(tenant)
    identifier(task)
    identifier(session_id)
    identifier(epoch)
    with _maybe_transaction(store):
        current = provider_session(store, tenant, task, session_id)
        revision = model_revision if model_revision is not None else current["model_revision"]
        _check_revision(revision, current["revision_visibility"])
        store.db.execute(
            "UPDATE provider_sessions SET epoch=?, model_revision=? WHERE tenant=? AND task=? AND session_id=?",
            (epoch, revision, tenant, task, session_id))
    return provider_session(store, tenant, task, session_id)


def provider_session(store: Store, tenant: str, task: str, session_id: str) -> dict[str, Any]:
    ensure_session_tables(store)
    identifier(tenant)
    identifier(task)
    identifier(session_id)
    row = store.db.execute(
        "SELECT provider,model_revision,revision_visibility,epoch FROM provider_sessions"
        " WHERE tenant=? AND task=? AND session_id=?", (tenant, task, session_id)).fetchone()
    if row is None:
        raise RelayError("provider session not registered")
    return {"tenant": tenant, "task": task, "session_id": session_id, **dict(row)}


def record_delivery(store: Store, tenant: str, task: str, record: dict[str, Any]) -> str:
    """Persist a validated delivery record. The delivery digest is the
    record's own digest, so recording the same delivery twice returns the
    same digest without a second row."""
    ensure_session_tables(store)
    identifier(tenant)
    identifier(task)
    if not isinstance(record, dict) or any(key not in record for key in SESSION_KEYS):
        raise RelayError("delivery record is missing required fields")
    checked = session_record(**{key: record[key] for key in SESSION_KEYS if key != "schema_version"})
    ref = digest(checked)
    with _maybe_transaction(store):
        store.db.execute(
            "INSERT OR IGNORE INTO deliveries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (tenant, task, ref, checked["session_id"], checked["epoch"],
             checked["request_id"], checked["artifact_digest"],
             record.get("receipt_digest"), checked["layer"], checked["delivery"],
             canonical(checked["fragments"]), checked["provider"],
             checked["model_revision"], checked["system_prompt_digest"],
             checked["template_digest"]))
    return ref


def delivery(store: Store, tenant: str, task: str, delivery_digest: str) -> dict[str, Any]:
    ensure_session_tables(store)
    identifier(tenant)
    identifier(task)
    check_digest(delivery_digest)
    row = store.db.execute(
        "SELECT session_id,epoch,request_id,artifact_digest,receipt_digest,layer,"
        " delivery,fragments,provider,model_revision,system_prompt_digest,template_digest"
        " FROM deliveries WHERE tenant=? AND task=? AND delivery_digest=?",
        (tenant, task, delivery_digest)).fetchone()
    if row is None:
        raise RelayError("delivery unknown")
    record = {"schema_version": SCHEMA_VERSION, "provider": row["provider"],
              "model_revision": row["model_revision"],
              "revision_visibility": "unknown" if row["model_revision"] == "unknown" else "provider_reported",
              "session_id": row["session_id"], "epoch": row["epoch"],
              "request_id": row["request_id"], "artifact_digest": row["artifact_digest"],
              "fragments": decode(row["fragments"]), "delivery": row["delivery"],
              "layer": row["layer"], "system_prompt_digest": row["system_prompt_digest"],
              "template_digest": row["template_digest"]}
    if digest(record) != delivery_digest:
        raise RelayError("delivery integrity failure")
    if row["receipt_digest"] is not None:
        record["receipt_digest"] = row["receipt_digest"]
    return record


def session_deliveries(store: Store, tenant: str, task: str, session_id: str) -> list[dict[str, Any]]:
    ensure_session_tables(store)
    identifier(tenant)
    identifier(task)
    identifier(session_id)
    rows = store.db.execute(
        "SELECT delivery_digest FROM deliveries WHERE tenant=? AND task=? AND session_id=?",
        (tenant, task, session_id)).fetchall()
    return [delivery(store, tenant, task, row["delivery_digest"]) for row in rows]


def session_counts(store: Store) -> dict[str, int]:
    ensure_session_tables(store)
    out = {}
    for table in ("provider_sessions", "deliveries"):
        out[table] = store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    return out
