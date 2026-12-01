"""Scoped SQLite artifacts, compare-and-swap states, and request-bound receipts.

W02: every artifact carries its scope, digest, media type, byte count and
expiry. Authorization comes from the trusted host that supplies the scope;
the store never trusts a tenant/task value carried inside model content, and
every read re-verifies digest, stored metadata and expiry. Stored content is
data: nothing is fetched from a URL and nothing is executed.
"""
from __future__ import annotations

import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .canonical import (
    SCHEMA_VERSION,
    RelayError,
    canonical,
    check_digest,
    decode,
    digest,
    identifier,
    validate_artifact_ref,
)

# Engineering defaults, not spec values: a single local scope is bounded so
# one runaway task cannot fill the disk. The constructor lets a caller (and
# tests) tighten them; loosening them needs an explicit decision.
DEFAULT_MAX_ARTIFACTS_PER_SCOPE = 4096
DEFAULT_MAX_SCOPE_BYTES = 64 * 1024 * 1024
_MEDIA_TYPE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+-]*/[A-Za-z0-9][A-Za-z0-9.+-]*")

SCHEMA = """
CREATE TABLE IF NOT EXISTS artifacts (
 tenant TEXT, task TEXT, digest TEXT, payload BLOB NOT NULL,
 media_type TEXT NOT NULL DEFAULT 'application/json',
 size_bytes INTEGER NOT NULL DEFAULT 0,
 expires_at INTEGER,
 logical_version INTEGER NOT NULL DEFAULT 0,
 PRIMARY KEY (tenant, task, digest));
CREATE TABLE IF NOT EXISTS states (
 tenant TEXT, task TEXT, name TEXT, version INTEGER NOT NULL, digest TEXT NOT NULL,
 PRIMARY KEY (tenant, task, name));
CREATE TABLE IF NOT EXISTS sessions (
 tenant TEXT, task TEXT, receiver TEXT, epoch TEXT NOT NULL,
 PRIMARY KEY (tenant, task, receiver));
CREATE TABLE IF NOT EXISTS receipts (
 tenant TEXT, task TEXT, digest TEXT, payload BLOB NOT NULL,
 PRIMARY KEY (tenant, task, digest));
CREATE TABLE IF NOT EXISTS handoffs (
 tenant TEXT, task TEXT, handoff TEXT, idem TEXT, envelope_digest TEXT,
 envelope BLOB NOT NULL, state TEXT NOT NULL, epoch TEXT, request_id TEXT,
 repairs INTEGER DEFAULT 0, fallbacks INTEGER DEFAULT 0,
 ticket TEXT, completion BLOB, result_digest TEXT, error_code TEXT,
 PRIMARY KEY (tenant, task, handoff), UNIQUE (tenant, task, idem));
CREATE TABLE IF NOT EXISTS request_uses (
 tenant TEXT, task TEXT, receiver TEXT, epoch TEXT, request_id TEXT, handoff TEXT,
 PRIMARY KEY (tenant, task, receiver, epoch, request_id));
CREATE TABLE IF NOT EXISTS events (
 tenant TEXT, task TEXT, handoff TEXT, seq INTEGER, event_key TEXT,
 digest TEXT, payload BLOB NOT NULL,
 PRIMARY KEY (tenant, task, handoff, seq), UNIQUE (tenant, task, handoff, event_key));
CREATE TABLE IF NOT EXISTS costs (
 tenant TEXT, task TEXT, entry_id TEXT, digest TEXT, payload BLOB NOT NULL,
 PRIMARY KEY (tenant, task, entry_id));
CREATE TABLE IF NOT EXISTS task_budgets (
 tenant TEXT, task TEXT, intent_limit INTEGER NOT NULL, used INTEGER NOT NULL DEFAULT 0,
 PRIMARY KEY (tenant, task));
CREATE TABLE IF NOT EXISTS execution_intents (
 tenant TEXT, task TEXT, ticket TEXT, handoff TEXT, epoch TEXT, request_id TEXT,
 PRIMARY KEY (tenant, task, ticket));
"""


def fields_checked(fields: list[str]) -> list[str]:
    if type(fields) is not list or not fields or len(fields) > 256:
        raise RelayError("fields must be a nonempty list of at most 256 names")
    if any(type(f) is not str or not f or len(f) > 256 for f in fields):
        raise RelayError("invalid field name")
    if len(set(fields)) != len(fields):
        raise RelayError("duplicate field")
    canonical(fields)
    return sorted(fields)


class Scope:
    """A trusted-host scope, validated once. Model content never creates one:
    the host that owns the workflow supplies tenant and task, and the store
    binds every later call to exactly this scope."""

    def __init__(self, tenant: str, task: str) -> None:
        self.tenant, self.task = identifier(tenant), identifier(task)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Scope({self.tenant!r}, {self.task!r})"


class Store:
    def __init__(self, path: str | Path = ":memory:", read_only: bool = False,
                 max_artifacts_per_scope: int = DEFAULT_MAX_ARTIFACTS_PER_SCOPE,
                 max_scope_bytes: int = DEFAULT_MAX_SCOPE_BYTES) -> None:
        if type(max_artifacts_per_scope) is not int or max_artifacts_per_scope < 1:
            raise RelayError("invalid per-scope artifact limit")
        if type(max_scope_bytes) is not int or max_scope_bytes < 1:
            raise RelayError("invalid per-scope byte limit")
        self.max_artifacts_per_scope = max_artifacts_per_scope
        self.max_scope_bytes = max_scope_bytes
        if read_only:
            self.db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, isolation_level=None, timeout=10)
        else:
            self.db = sqlite3.connect(str(path), isolation_level=None, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        if not read_only:
            self.db.executescript(SCHEMA)
            self._migrate_artifacts()

    def _migrate_artifacts(self) -> None:
        """Add the W02 columns to a pre-W02 database and backfill them.
        Canonical bytes are never empty, so size_bytes=0 safely marks a row
        that still needs its stored size computed from its payload."""
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(artifacts)")}
        for column, definition in (
                ("media_type", "TEXT NOT NULL DEFAULT 'application/json'"),
                ("size_bytes", "INTEGER NOT NULL DEFAULT 0"),
                ("expires_at", "INTEGER"),
                ("logical_version", "INTEGER NOT NULL DEFAULT 0")):
            if column not in columns:
                self.db.execute(f"ALTER TABLE artifacts ADD COLUMN {column} {definition}")
        self.db.execute("UPDATE artifacts SET size_bytes=length(payload) WHERE size_bytes=0")

    def bind(self, scope: Scope) -> "ScopedStore":
        if not isinstance(scope, Scope):
            raise RelayError("scope must come from the trusted host")
        return ScopedStore(self, scope)

    def close(self) -> None:
        self.db.close()

    @contextmanager
    def transaction(self) -> Iterator[None]:
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.db.rollback()
            raise
        else:
            self.db.commit()

    @staticmethod
    def scope(tenant: str, task: str) -> tuple[str, str]:
        return identifier(tenant), identifier(task)

    @staticmethod
    def _media_type(value: Any) -> str:
        if not isinstance(value, str) or len(value) > 128 or not _MEDIA_TYPE.fullmatch(value):
            raise RelayError("invalid media type")
        return value

    @staticmethod
    def _expires_at(value: Any) -> int | None:
        if value is None:
            return None
        if type(value) is not int or value < 0:
            raise RelayError("expiry must be a non-negative unix timestamp or null")
        return value

    def _artifact_ref(self, tenant: str, task: str, ref: str) -> dict[str, Any]:
        row = self.db.execute(
            "SELECT media_type, size_bytes, expires_at, logical_version FROM artifacts"
            " WHERE tenant=? AND task=? AND digest=?", (tenant, task, ref)).fetchone()
        if row is None:
            raise RelayError("artifact unavailable in this scope")
        return validate_artifact_ref({
            "schema_version": SCHEMA_VERSION, "digest": ref,
            "media_type": row["media_type"], "size_bytes": row["size_bytes"],
            "logical_version": row["logical_version"]})

    def _put(self, tenant: str, task: str, value: Any, *,
             media_type: str = "application/json", expires_at: int | None = None) -> str:
        self.scope(tenant, task)
        media_type = self._media_type(media_type)
        expires_at = self._expires_at(expires_at)
        data, ref = canonical(value), digest(value)
        existing = self.db.execute(
            "SELECT 1 FROM artifacts WHERE tenant=? AND task=? AND digest=?",
            (tenant, task, ref)).fetchone()
        if existing is None:
            count = self.db.execute(
                "SELECT COUNT(*), COALESCE(SUM(size_bytes), 0) FROM artifacts"
                " WHERE tenant=? AND task=?", (tenant, task)).fetchone()
            if count[0] >= self.max_artifacts_per_scope:
                raise RelayError("scope artifact limit exceeded")
            if count[1] + len(data) > self.max_scope_bytes:
                raise RelayError("scope byte limit exceeded")
            self.db.execute(
                "INSERT INTO artifacts VALUES (?, ?, ?, ?, ?, ?, ?, 0)",
                (tenant, task, ref, data, media_type, len(data), expires_at))
        # Verify integrity from the stored row directly, not via get(): an
        # object whose expiry is already past must still be storable, and
        # expiry is a read-time gate, not a write-time one.
        stored = self.db.execute(
            "SELECT payload FROM artifacts WHERE tenant=? AND task=? AND digest=?",
            (tenant, task, ref)).fetchone()
        if stored is None or canonical(decode(stored["payload"])) != data:
            raise RelayError("immutable artifact collision")
        return ref

    def put(self, tenant: str, task: str, value: Any) -> str:
        with self.transaction():
            return self._put(tenant, task, value)

    def put_with_meta(self, tenant: str, task: str, value: Any, *,
                      media_type: str = "application/json",
                      expires_at: int | None = None,
                      ttl_seconds: int | None = None) -> dict[str, Any]:
        """Store an immutable object and return its v0.1 ArtifactRef. The
        caller is the trusted host; the record is validated before it is
        returned, so a stored object always round-trips through the W01
        contract."""
        if expires_at is not None and ttl_seconds is not None:
            raise RelayError("give either expires_at or ttl_seconds, not both")
        if ttl_seconds is not None:
            if type(ttl_seconds) is not int or ttl_seconds < 0:
                raise RelayError("ttl_seconds must be a non-negative integer")
            expires_at = int(time.time()) + ttl_seconds
        with self.transaction():
            ref = self._put(tenant, task, value, media_type=media_type, expires_at=expires_at)
            return self._artifact_ref(tenant, task, ref)

    def get(self, tenant: str, task: str, ref: str) -> Any:
        self.scope(tenant, task)
        check_digest(ref)
        row = self.db.execute(
            "SELECT payload, media_type, size_bytes, expires_at FROM artifacts"
            " WHERE tenant=? AND task=? AND digest=?", (tenant, task, ref)).fetchone()
        if row is None:
            raise RelayError("artifact unavailable in this scope")
        if row["expires_at"] is not None and int(time.time()) >= row["expires_at"]:
            raise RelayError("artifact expired")
        value = decode(row["payload"])
        if digest(value) != ref or canonical(value) != row["payload"]:
            raise RelayError("artifact integrity failure")
        if not _MEDIA_TYPE.fullmatch(row["media_type"]):
            raise RelayError("artifact metadata mismatch")
        if row["size_bytes"] != len(row["payload"]):
            raise RelayError("artifact metadata mismatch")
        return value

    def get_with_meta(self, tenant: str, task: str, ref: str) -> dict[str, Any]:
        value = self.get(tenant, task, ref)
        return {"value": value, "ref": self._artifact_ref(tenant, task, ref)}

    def scope_info(self, tenant: str, task: str) -> dict[str, int]:
        self.scope(tenant, task)
        row = self.db.execute(
            "SELECT COUNT(*), COALESCE(SUM(size_bytes), 0) FROM artifacts"
            " WHERE tenant=? AND task=?", (tenant, task)).fetchone()
        return {"artifact_count": row[0], "total_bytes": row[1]}

    def purge_expired(self, tenant: str, task: str, now: int | None = None) -> int:
        """Delete expired artifacts in this scope only. An expiry never
        purges another scope, and never removes an object a state or a
        receipt in this scope still references, so audit stays intact."""
        self.scope(tenant, task)
        if now is None:
            now = int(time.time())
        if type(now) is not int or now < 0:
            raise RelayError("purge time must be a non-negative unix timestamp")
        with self.transaction():
            rows = self.db.execute(
                "SELECT digest FROM artifacts WHERE tenant=? AND task=?"
                " AND expires_at IS NOT NULL AND expires_at <= ?",
                (tenant, task, now)).fetchall()
            deleted = 0
            for (ref,) in rows:
                # A state row references the artifact by its digest; a receipt
                # references it inside its payload (source/materialized digest).
                referenced = self.db.execute(
                    "SELECT 1 FROM states WHERE tenant=? AND task=? AND digest=?",
                    (tenant, task, ref)).fetchone()
                if referenced is not None:
                    continue
                payloads = self.db.execute(
                    "SELECT payload FROM receipts WHERE tenant=? AND task=?",
                    (tenant, task)).fetchall()
                if any(ref.encode() in payload["payload"] for payload in payloads):
                    continue
                self.db.execute(
                    "DELETE FROM artifacts WHERE tenant=? AND task=? AND digest=?",
                    (tenant, task, ref))
                deleted += 1
        return deleted

    def create_state(self, tenant: str, task: str, name: str, value: dict[str, Any]) -> dict[str, Any]:
        identifier(name)
        if type(value) is not dict:
            raise RelayError("state must be an object")
        with self.transaction():
            if self.db.execute("SELECT 1 FROM states WHERE tenant=? AND task=? AND name=?", (tenant, task, name)).fetchone():
                raise RelayError("state already exists")
            ref = self._put(tenant, task, value)
            self.db.execute("INSERT INTO states VALUES (?, ?, ?, 0, ?)", (tenant, task, name, ref))
        return {"version": 0, "digest": ref}

    def state(self, tenant: str, task: str, name: str) -> dict[str, Any]:
        self.scope(tenant, task)
        identifier(name)
        row = self.db.execute("SELECT version, digest FROM states WHERE tenant=? AND task=? AND name=?", (tenant, task, name)).fetchone()
        if row is None:
            raise RelayError("state unavailable")
        if type(row["version"]) is not int or row["version"] < 0 or type(self.get(tenant, task, row["digest"])) is not dict:
            raise RelayError("invalid state record")
        return dict(row)

    def apply_delta(self, tenant: str, task: str, name: str, base_version: int,
                    base_digest: str, set_fields: dict[str, Any], remove: list[str]) -> dict[str, Any]:
        if type(base_version) is not int or base_version < 0 or type(set_fields) is not dict or type(remove) is not list:
            raise RelayError("invalid delta")
        if not set_fields and not remove:
            raise RelayError("empty delta")
        canonical(set_fields)
        keys = fields_checked(list(set_fields)) if set_fields else []
        removed = fields_checked(remove) if remove else []
        if set(keys) & set(removed):
            raise RelayError("set and remove overlap")
        check_digest(base_digest)
        with self.transaction():
            old = self.state(tenant, task, name)
            if old != {"version": base_version, "digest": base_digest}:
                raise RelayError("stale delta base; fetch current state")
            value = self.get(tenant, task, base_digest)
            if type(value) is not dict or any(k not in value for k in removed):
                raise RelayError("delta removal is not applicable")
            for key in removed:
                del value[key]
            value.update(set_fields)
            ref = self._put(tenant, task, value)
            if ref == base_digest:
                raise RelayError("delta has no effect")
            count = self.db.execute("UPDATE states SET version=?,digest=? WHERE tenant=? AND task=? AND name=? AND version=? AND digest=?",
                (base_version + 1, ref, tenant, task, name, base_version, base_digest)).rowcount
            if count != 1:
                raise RelayError("compare-and-swap failed")
        return {"version": base_version + 1, "digest": ref}

    def new_epoch(self, tenant: str, task: str, receiver: str) -> str:
        self.scope(tenant, task)
        identifier(receiver)
        epoch = uuid.uuid4().hex
        with self.transaction():
            self.db.execute("INSERT INTO sessions VALUES (?, ?, ?, ?) ON CONFLICT(tenant, task, receiver) DO UPDATE SET epoch=excluded.epoch", (tenant, task, receiver, epoch))
        return epoch

    def require_epoch(self, tenant: str, task: str, receiver: str, epoch: str) -> None:
        self.scope(tenant, task)
        identifier(receiver)
        identifier(epoch)
        row = self.db.execute("SELECT epoch FROM sessions WHERE tenant=? AND task=? AND receiver=?", (tenant, task, receiver)).fetchone()
        if row is None or row["epoch"] != epoch:
            raise RelayError("receiver epoch is absent or stale; materialize again")

    def materialize(self, tenant: str, task: str, receiver: str, epoch: str,
                    request_id: str, ref: str, fields: list[str] | None) -> dict[str, Any]:
        identifier(request_id)
        with self.transaction():
            self.require_epoch(tenant, task, receiver, epoch)
            value = self.get(tenant, task, ref)
            if type(value) is not dict:
                raise RelayError("projection source must be an object")
            selected = None if fields is None else fields_checked(fields)
            if selected is not None and any(key not in value for key in selected):
                raise RelayError("required exact field missing")
            projection = dict(value) if selected is None else {key: value[key] for key in selected}
            materialized_ref = self._put(tenant, task, projection)
            receipt = {"tenant": tenant, "task": task, "receiver": receiver, "epoch": epoch,
                "request_id": request_id, "source_digest": ref, "fields": selected,
                "materialized_digest": materialized_ref, "meaning": "available_not_understood"}
            receipt_ref = digest(receipt)
            self.db.execute("INSERT OR IGNORE INTO receipts VALUES (?, ?, ?, ?)", (tenant, task, receipt_ref, canonical(receipt)))
        return {"content": projection, "receipt": receipt, "receipt_digest": receipt_ref}

    def _receipt_data(self, tenant: str, task: str, receipt_ref: str) -> dict[str, Any]:
        self.scope(tenant, task)
        check_digest(receipt_ref)
        row = self.db.execute("SELECT payload FROM receipts WHERE tenant=? AND task=? AND digest=?", (tenant, task, receipt_ref)).fetchone()
        if row is None:
            raise RelayError("receipt unavailable")
        value = decode(row["payload"])
        if digest(value) != receipt_ref or canonical(value) != row["payload"]:
            raise RelayError("receipt integrity failure")
        if value["tenant"] != tenant or value["task"] != task or value["meaning"] != "available_not_understood":
            raise RelayError("receipt scope or meaning mismatch")
        materialized = self.get(tenant, task, value["materialized_digest"])
        original = self.get(tenant, task, value["source_digest"])
        selected = value["fields"]
        if selected is not None:
            fields_checked(selected)
        if type(original) is not dict or (selected is not None and any(key not in original for key in selected)):
            raise RelayError("receipt references invalid source fields")
        expected = original if selected is None else {key: original[key] for key in selected}
        if canonical(materialized) != canonical(expected):
            raise RelayError("materialization integrity failure")
        return value

    def receipt(self, tenant: str, task: str, receipt_ref: str) -> dict[str, Any]:
        value = self._receipt_data(tenant, task, receipt_ref)
        self.require_epoch(tenant, task, value["receiver"], value["epoch"])
        return value

    def audit_artifacts(self) -> dict[str, int]:
        counts = {"artifacts": 0, "states": 0, "receipts": 0}
        for row in self.db.execute("SELECT tenant,task,digest FROM artifacts").fetchall():
            self.get(*row)
            counts["artifacts"] += 1
        for row in self.db.execute("SELECT tenant,task,name FROM states").fetchall():
            self.state(*row)
            counts["states"] += 1
        for row in self.db.execute("SELECT tenant,task,digest FROM receipts").fetchall():
            self._receipt_data(*row)  # Historical receipts remain auditable after epoch rotation.
            counts["receipts"] += 1
        return counts


class ScopedStore:
    """A store bound to one trusted-host scope. Callers supply tenant/task
    once, when the host creates the Scope; they cannot pass a different
    tenant or task per call, so a model-supplied scope value has nowhere
    to go. The underlying Store still enforces scoping on every read."""

    def __init__(self, store: Store, scope: Scope) -> None:
        self._store = store
        self.scope = scope

    def put(self, value: Any) -> str:
        return self._store.put(self.scope.tenant, self.scope.task, value)

    def put_with_meta(self, value: Any, **kwargs: Any) -> dict[str, Any]:
        return self._store.put_with_meta(self.scope.tenant, self.scope.task, value, **kwargs)

    def get(self, ref: str) -> Any:
        return self._store.get(self.scope.tenant, self.scope.task, ref)

    def get_with_meta(self, ref: str) -> dict[str, Any]:
        return self._store.get_with_meta(self.scope.tenant, self.scope.task, ref)

    def scope_info(self) -> dict[str, int]:
        return self._store.scope_info(self.scope.tenant, self.scope.task)

    def purge_expired(self, now: int | None = None) -> int:
        return self._store.purge_expired(self.scope.tenant, self.scope.task, now)
