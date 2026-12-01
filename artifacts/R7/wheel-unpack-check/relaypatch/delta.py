"""Versioned top-level deltas with compare-and-swap application (W03).

A Delta envelope carries its own base (``base_digest`` / ``base_version``),
the version it produces (``result_version`` = ``base_version`` + 1), the
fields it must not touch (``protected_fields``), and the digest the result
must have (``expected_result_digest``). Applying a delta never trusts the
sender's expected digest: the receiver recomputes the result from the exact
current object and compares, inside one transaction. A stale, out-of-order,
replayed or concurrently beaten delta fails closed with no partial effect.

Only top-level ``set`` / ``delete`` operations exist. A field name is one
top-level key, never a path: names containing ``.`` ``[`` ``]`` or ``/`` are
rejected, and a ``set`` replaces the whole field value instead of merging
into an existing array or object, so there is no implicit array edit.
"""
from __future__ import annotations

import re
from typing import Any

from .canonical import (
    SCHEMA_VERSION,
    RelayError,
    canonical,
    check_digest,
    digest,
    exact_keys,
)
from .store import Store

DELTA_KEYS = {
    "schema_version",
    "base_digest",
    "base_version",
    "result_version",
    "operations",
    "protected_fields",
    "expected_result_digest",
}
_FIELD = re.compile(r"[A-Za-z0-9_-]+")
_MAX_OPERATIONS = 256


def _field_name(value: Any) -> str:
    if not isinstance(value, str) or not value or len(value) > 256 or not _FIELD.fullmatch(value):
        raise RelayError("delta field must be a single top-level key name")
    return value


def _protected_fields(value: Any) -> list[str]:
    if not isinstance(value, list) or len(value) > _MAX_OPERATIONS:
        raise RelayError("protected_fields must be a list of at most 256 names")
    names = [_field_name(item) for item in value]
    if len(set(names)) != len(names):
        raise RelayError("duplicate protected field")
    return names


def _operations(value: Any, protected: list[str]) -> list[dict[str, Any]]:
    if not isinstance(value, list) or not value or len(value) > _MAX_OPERATIONS:
        raise RelayError("operations must be a nonempty list of at most 256 operations")
    seen: set[str] = set()
    checked: list[dict[str, Any]] = []
    for operation in value:
        if not isinstance(operation, dict):
            raise RelayError("delta operation must be an object")
        kind = operation.get("op")
        if kind == "set":
            exact_keys(operation, {"op", "field", "value"})
            canonical(operation["value"])
        elif kind == "delete":
            exact_keys(operation, {"op", "field"})
        else:
            raise RelayError("delta operation must be set or delete")
        field = _field_name(operation["field"])
        if field in protected:
            raise RelayError("delta touches a protected field")
        if field in seen:
            raise RelayError("duplicate delta operation for field")
        seen.add(field)
        checked.append(operation)
    return checked


def validate_delta(value: Any) -> dict[str, Any]:
    """Strictly validate a Delta envelope. Raises RelayError on any format
    problem; a format error is distinct from a stale base or a digest
    mismatch, which only ``apply_delta`` can report."""
    if not isinstance(value, dict):
        raise RelayError("delta must be an object")
    exact_keys(value, DELTA_KEYS)
    if value["schema_version"] != SCHEMA_VERSION:
        raise RelayError("unsupported schema version")
    check_digest(value["base_digest"])
    check_digest(value["expected_result_digest"])
    if type(value["base_version"]) is not int or value["base_version"] < 0:
        raise RelayError("base_version must be a non-negative integer")
    if type(value["result_version"]) is not int or value["result_version"] != value["base_version"] + 1:
        raise RelayError("result_version must be base_version + 1")
    protected = _protected_fields(value["protected_fields"])
    _operations(value["operations"], protected)
    canonical(value)
    return value


def _apply_operations(base: dict[str, Any], operations: list[dict[str, Any]],
                      protected: list[str]) -> dict[str, Any]:
    result = dict(base)
    for operation in operations:
        field = operation["field"]
        if field in protected:
            raise RelayError("delta touches a protected field")
        if operation["op"] == "set":
            result[field] = operation["value"]
        else:
            if field not in result:
                raise RelayError("delta deletes a missing field")
            del result[field]
    return result


def build_delta(base_value: Any, operations: list[dict[str, Any]],
                protected_fields: list[str], *, base_digest: str,
                base_version: int) -> dict[str, Any]:
    """Build a Delta envelope from the exact base object. The expected
    result digest is computed from that base, never guessed: a caller that
    does not have the base must fetch it with ``current_base`` first."""
    if type(base_value) is not dict:
        raise RelayError("delta base must be an object")
    if digest(base_value) != check_digest(base_digest):
        raise RelayError("base_digest does not match the base object")
    protected = _protected_fields(protected_fields)
    checked = _operations(operations, protected)
    result = _apply_operations(base_value, checked, protected)
    return validate_delta({
        "schema_version": SCHEMA_VERSION,
        "base_digest": base_digest,
        "base_version": base_version,
        "result_version": base_version + 1,
        "operations": checked,
        "protected_fields": protected,
        "expected_result_digest": digest(result),
    })


def current_base(store: Store, tenant: str, task: str, name: str) -> dict[str, Any]:
    """Return the exact current object for a state name: version, digest,
    value and measured canonical bytes. This is the only honest source for
    a delta base; nothing here is guessed or merged."""
    current = store.state(tenant, task, name)
    value = store.get(tenant, task, current["digest"])
    if type(value) is not dict:
        raise RelayError("delta base must be an object")
    return {"version": current["version"], "digest": current["digest"],
            "value": value, "size_bytes": len(canonical(value))}


def apply_delta(store: Store, tenant: str, task: str, name: str,
                delta: Any) -> dict[str, Any]:
    """Apply a validated Delta envelope with compare-and-swap, in one
    transaction. Every failure leaves the state untouched: the base is
    re-checked, the result is recomputed and compared to the declared
    expected digest, and the state row is updated only when its version
    and digest still match the base. Returns measured byte counts only;
    no token or cost conversion is ever derived from them."""
    validate_delta(delta)
    with store.transaction():
        current = store.state(tenant, task, name)
        if current != {"version": delta["base_version"], "digest": delta["base_digest"]}:
            raise RelayError("stale delta base; fetch current state")
        value = store.get(tenant, task, delta["base_digest"])
        if type(value) is not dict:
            raise RelayError("delta base must be an object")
        result = _apply_operations(value, delta["operations"], delta["protected_fields"])
        result_digest = digest(result)
        if result_digest != delta["expected_result_digest"]:
            raise RelayError("delta result digest mismatch")
        if result_digest == delta["base_digest"]:
            raise RelayError("delta has no effect")
        ref = store._put(tenant, task, result)
        updated = store.db.execute(
            "UPDATE states SET version=?,digest=? WHERE tenant=? AND task=? AND name=? AND version=? AND digest=?",
            (delta["result_version"], ref, tenant, task, name,
             delta["base_version"], delta["base_digest"])).rowcount
        if updated != 1:
            raise RelayError("compare-and-swap failed")
    return {"version": delta["result_version"], "digest": ref,
            "previous_digest": delta["base_digest"],
            "previous_version": delta["base_version"],
            "size_bytes": len(canonical(result)),
            "previous_size_bytes": len(canonical(value))}
