"""Restricted, deterministic JSON; deliberately not an RFC 8785 implementation."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

MAX_BYTES = 1_048_576
MAX_ITEMS = 4096
MAX_DEPTH = 32
MAX_INTEGER = 2**53 - 1


class RelayError(ValueError):
    """An explicit protocol rejection, never a request to invoke a model."""


class Unsupported(RelayError):
    pass


def identifier(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value):
        raise RelayError("invalid identifier")
    return value


def check_digest(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", value):
        raise RelayError("invalid digest")
    return value


def exact_keys(value: Any, expected: set[str]) -> None:
    if not isinstance(value, dict) or set(value) != expected:
        raise RelayError("missing or unknown fields")


def canonical(value: Any) -> bytes:
    """UTF-8, sorted keys, no floats, no surrogate strings, safe-range integers."""
    active: set[int] = set()

    def walk(item: Any, depth: int) -> None:
        if depth > MAX_DEPTH:
            raise RelayError("JSON nesting limit exceeded")
        if item is None or type(item) is bool:
            return
        if type(item) is int:
            if abs(item) > MAX_INTEGER:
                raise RelayError("integer exceeds interoperable safe range")
            return
        if type(item) is str:
            try:
                item.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise RelayError("surrogate strings are forbidden") from exc
            return
        if type(item) not in (list, dict):
            raise RelayError("only restricted JSON values are allowed; floats forbidden")
        if id(item) in active or len(item) > MAX_ITEMS:
            raise RelayError("cyclic or oversized JSON collection")
        active.add(id(item))
        if type(item) is dict:
            for key, child in item.items():
                if type(key) is not str:
                    raise RelayError("JSON object keys must be strings")
                walk(key, depth + 1)
                walk(child, depth + 1)
        else:
            for child in item:
                walk(child, depth + 1)
        active.remove(id(item))

    walk(value, 0)
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(data) > MAX_BYTES:
        raise RelayError("JSON byte limit exceeded")
    return data


def digest(value: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical(value)).hexdigest()


def decode(data: bytes | str) -> Any:
    if len(data) > MAX_BYTES:
        raise RelayError("JSON byte limit exceeded")

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, value in items:
            if key in out:
                raise RelayError("duplicate JSON key")
            out[key] = value
        return out

    try:
        value = json.loads(data, object_pairs_hook=pairs)
    except RelayError:
        # A rejection raised by the duplicate-key hook already names the
        # exact format error; do not flatten it into a generic "invalid JSON".
        raise
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise RelayError("invalid JSON") from exc
    canonical(value)
    return value


# --- W01: versioned records (relaypatch.handoff/0.1) -------------------------
# Strict validation for the five record types defined in contracts/*.json.
# These validators never change the relaypatch/0 runtime above; they sit
# beside it so the target schema can be adopted one record at a time.

SCHEMA_VERSION = "relaypatch.handoff/0.1"

ENVELOPE_KINDS = {
    "artifact.deliver", "artifact.need", "control.ack", "control.cancel",
    "control.progress", "task.failed", "task.offer", "task.ready",
    "task.result",
}
REQUESTED_MODES = {"kv_cache", "latent", "portable", "token_ids"}
CAPABILITY_MODES = {"kv_cache", "latent", "portable_json", "token_ids"}

ARTIFACT_REF_KEYS = {"digest", "logical_version", "media_type", "schema_version", "size_bytes"}
TASK_CONTRACT_KEYS = {"acceptance", "allowed_operations", "artifact_requirements", "budget",
                      "deadline", "invariants", "objective", "required_facts",
                      "schema_version", "task_kind"}
RECEIPT_KEYS = {"epoch", "fields", "materialized_digest", "meaning", "receiver",
                "request_id", "schema_version", "source_digest", "task", "tenant"}
CAPABILITY_KEYS = {"compatible", "implemented", "mismatches", "missing_or_invalid",
                   "mode", "reason", "schema_version", "usable"}
ENVELOPE_V01_KEYS = {"artifact_refs", "contract_ref", "event_id", "idempotency_key",
                     "kind", "lineage_id", "max_repairs", "parent_event_id",
                     "receiver_epoch", "receiver_id", "requested_mode",
                     "root_task_id", "schema_version", "sender_id", "task_id"}


def _require_version(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or value.get("schema_version") != SCHEMA_VERSION:
        raise RelayError("unsupported schema version")
    return value


def _non_empty_str(value: Any, max_len: int) -> str:
    if not isinstance(value, str) or not value or len(value) > max_len:
        raise RelayError("string field must be non-empty and within its length limit")
    return value


def _string_list(value: Any, max_len: int, max_items: int = 256) -> list[str]:
    if not isinstance(value, list) or len(value) > max_items:
        raise RelayError("field must be a list within its item limit")
    for item in value:
        _non_empty_str(item, max_len)
    return value


def _decimal_string(value: Any) -> str:
    """Contract-side money check; mirrors costs.decimal_text without importing
    costs (costs imports this module)."""
    from decimal import Decimal, InvalidOperation

    if not isinstance(value, str):
        raise RelayError("money must be a decimal string, never a float")
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise RelayError("invalid decimal string") from exc
    if not amount.is_finite() or amount < 0:
        raise RelayError("money must be finite and non-negative")
    digits = amount.as_tuple().digits
    if len(digits) > 30 or not -30 <= amount.as_tuple().exponent <= 30:
        raise RelayError("money exceeds the decimal precision limit")
    if amount == 0:
        return "0"
    text = format(amount, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _deadline(value: Any) -> str:
    from datetime import datetime

    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        raise RelayError("deadline must be a UTC timestamp YYYY-MM-DDTHH:MM:SSZ")
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as exc:
        raise RelayError("deadline is not a real calendar timestamp") from exc
    return value


def validate_artifact_ref(value: Any) -> dict[str, Any]:
    _require_version(value)
    exact_keys(value, ARTIFACT_REF_KEYS)
    check_digest(value["digest"])
    if type(value["logical_version"]) is not int or value["logical_version"] < 0:
        raise RelayError("logical_version must be a non-negative integer")
    _non_empty_str(value["media_type"], 128)
    if type(value["size_bytes"]) is not int or not 0 <= value["size_bytes"] <= MAX_BYTES:
        raise RelayError("size_bytes must be within the byte limit")
    canonical(value)
    return value


def validate_artifact_ref_content(ref: Any, content: Any) -> dict[str, Any]:
    """A digest is the identity of the content: a ref whose digest does not
    match the content is data tampering, not a format error."""
    validate_artifact_ref(ref)
    if digest(content) != ref["digest"]:
        raise RelayError("artifact digest does not match content")
    return ref


def validate_task_contract(value: Any) -> dict[str, Any]:
    _require_version(value)
    exact_keys(value, TASK_CONTRACT_KEYS)
    identifier(value["task_kind"])
    _non_empty_str(value["objective"], 4096)
    _string_list(value["required_facts"], 256)
    _string_list(value["invariants"], 1024)
    _string_list(value["allowed_operations"], 256)
    for ref in value["artifact_requirements"]:
        validate_artifact_ref(ref)
    if not isinstance(value["acceptance"], dict) or set(value["acceptance"]) != {"scope", "validator"}:
        raise RelayError("acceptance must carry validator and scope")
    # Validator names are namespaced with '/', e.g. exact_projection/v1, so
    # they do not fit the plain identifier pattern.
    if not isinstance(value["acceptance"]["validator"], str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}", value["acceptance"]["validator"]):
        raise RelayError("invalid validator name")
    _non_empty_str(value["acceptance"]["scope"], 1024)
    _deadline(value["deadline"])
    if not isinstance(value["budget"], dict) or set(value["budget"]) != {"amount", "currency"}:
        raise RelayError("budget must carry amount and currency")
    _decimal_string(value["budget"]["amount"])
    currency = value["budget"]["currency"]
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise RelayError("currency must be a 3-letter uppercase code")
    canonical(value)
    return value


def validate_receipt(value: Any) -> dict[str, Any]:
    _require_version(value)
    exact_keys(value, RECEIPT_KEYS)
    for key in ("tenant", "task", "receiver", "epoch", "request_id"):
        identifier(value[key])
    check_digest(value["source_digest"])
    check_digest(value["materialized_digest"])
    fields = value["fields"]
    if fields is not None:
        _string_list(fields, 256)
        if len(set(fields)) != len(fields):
            raise RelayError("receipt fields must not repeat")
    if value["meaning"] != "available_not_understood":
        raise RelayError("receipt meaning must be available_not_understood")
    canonical(value)
    return value


def validate_capability(value: Any) -> dict[str, Any]:
    _require_version(value)
    exact_keys(value, CAPABILITY_KEYS)
    if value["mode"] not in CAPABILITY_MODES:
        raise RelayError("unknown capability mode")
    if value["compatible"] is not None and type(value["compatible"]) is not bool:
        raise RelayError("compatible must be a boolean or null")
    if type(value["implemented"]) is not bool or type(value["usable"]) is not bool:
        raise RelayError("implemented and usable must be booleans")
    if value["usable"] and not (value["compatible"] is True and value["implemented"] is True):
        raise RelayError("usable requires compatible and implemented")
    _non_empty_str(value["reason"], 1024)
    _string_list(value["missing_or_invalid"], 256)
    _string_list(value["mismatches"], 256)
    canonical(value)
    return value


def validate_envelope_v01(value: Any) -> dict[str, Any]:
    _require_version(value)
    exact_keys(value, ENVELOPE_V01_KEYS)
    for key in ("event_id", "task_id", "root_task_id", "lineage_id", "sender_id",
                "receiver_id", "idempotency_key"):
        identifier(value[key])
    if value["parent_event_id"] is not None:
        identifier(value["parent_event_id"])
    if value["kind"] not in ENVELOPE_KINDS:
        raise RelayError("unknown envelope kind")
    if value["requested_mode"] not in REQUESTED_MODES:
        raise RelayError("unknown requested mode")
    if type(value["receiver_epoch"]) is not int or value["receiver_epoch"] < 0:
        raise RelayError("receiver_epoch must be a non-negative integer")
    if type(value["max_repairs"]) is not int or not 0 <= value["max_repairs"] <= 1_000_000:
        raise RelayError("max_repairs must be a non-negative integer")
    check_digest(value["contract_ref"])
    if not isinstance(value["artifact_refs"], list):
        raise RelayError("artifact_refs must be a list")
    for ref in value["artifact_refs"]:
        validate_artifact_ref(ref)
    canonical(value)
    return value


def receipt_to_v01(receipt: Any) -> dict[str, Any]:
    """Promote a store receipt to a v0.1 Receipt. The store shape is re-validated
    first; only schema_version is added, nothing is dropped or reinterpreted."""
    if not isinstance(receipt, dict) or set(receipt) != RECEIPT_KEYS - {"schema_version"}:
        raise RelayError("store receipt has unexpected fields")
    upgraded = dict(receipt)
    upgraded["schema_version"] = SCHEMA_VERSION
    return validate_receipt(upgraded)


def exact_projection_contract(task_kind: str, objective: str, required_fields: list[str],
                              budget_amount: str = "0", currency: str = "USD",
                              deadline: str = "2099-01-01T00:00:00Z") -> dict[str, Any]:
    """Build the v0.1 TaskContract that corresponds to the current
    exact_projection/v1 validator. Deadline and budget are explicit inputs;
    the defaults mean 'no real deadline, no real spend', never a hidden one."""
    contract = {
        "schema_version": SCHEMA_VERSION,
        "task_kind": identifier(task_kind),
        "objective": _non_empty_str(objective, 4096),
        "required_facts": _string_list(list(required_fields), 256),
        "artifact_requirements": [],
        "invariants": ["exact fields only; no semantic claim"],
        "allowed_operations": ["materialize_exact_fields"],
        "acceptance": {"validator": "exact_projection/v1",
                       "scope": "exact selected JSON fields; not general semantic correctness"},
        "deadline": _deadline(deadline),
        "budget": {"amount": _decimal_string(budget_amount), "currency": currency},
    }
    return validate_task_contract(contract)


def envelope_v0_to_v01(envelope: Any, *, contract_ref: str, root_task_id: str,
                       lineage_id: str, receiver_epoch: int, kind: str,
                       size_bytes: int = 0, logical_version: int = 0) -> dict[str, Any]:
    """Map a relaypatch/0 envelope to a v0.1 Envelope. Only the shared subset
    is copied; every field with no v0 source must be supplied by the trusted
    host, and the v0 string epoch cannot be converted to the v0.1 integer
    receiver_epoch. Raises RelayError when anything is missing or invalid."""
    if not isinstance(envelope, dict):
        raise RelayError("envelope must be an object")
    for key in ("protocol", "contract", "task", "handoff_id", "idempotency_key",
                "source", "receiver", "artifact_digest"):
        if key not in envelope:
            raise RelayError("relaypatch/0 envelope is missing a field")
    if envelope["protocol"] != "relaypatch/0" or envelope["contract"] != "exact_projection/v1":
        raise RelayError("unsupported envelope protocol or task contract")
    artifact_ref = {
        "schema_version": SCHEMA_VERSION,
        "digest": check_digest(envelope["artifact_digest"]),
        "media_type": "application/json",
        "size_bytes": size_bytes,
        "logical_version": logical_version,
    }
    upgraded = {
        "schema_version": SCHEMA_VERSION,
        "event_id": identifier(envelope["handoff_id"]),
        "parent_event_id": None,
        "task_id": identifier(envelope["task"]),
        "root_task_id": identifier(root_task_id),
        "lineage_id": identifier(lineage_id),
        "kind": kind,
        "sender_id": identifier(envelope["source"]),
        "receiver_id": identifier(envelope["receiver"]),
        "receiver_epoch": receiver_epoch,
        "idempotency_key": identifier(envelope["idempotency_key"]),
        "contract_ref": check_digest(contract_ref),
        "artifact_refs": [validate_artifact_ref(artifact_ref)],
        "requested_mode": "portable",
        "max_repairs": 2,
    }
    return validate_envelope_v01(upgraded)
