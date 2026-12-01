"""Provider capability registry (W08, offline preparation).

Two columns, kept apart: what the provider's official docs declare, and
what an actual probe measured. A capability is ``True`` only with
evidence behind it; unprobed is ``None``, never ``False`` dressed as a
measurement and never ``True`` from a doc claim alone. The three native
flags (``accepts_token_ids``, ``accepts_embeddings``, ``imports_kv``)
default to ``False`` until proven, per the execution plan.
"""
from __future__ import annotations

from typing import Any

from ..canonical import RelayError, canonical, identifier

PROVIDERS = ("openai", "anthropic", "gemini", "deepseek")
CAPABILITY_FIELDS = ("text", "tools", "usage", "timeout", "model_id", "session")
NATIVE_FLAGS = ("accepts_token_ids", "accepts_embeddings", "imports_kv")

_REGISTRY: dict[str, dict[str, Any]] = {}


def _check_capabilities(values: Any, *, name: str) -> dict[str, bool | None]:
    if not isinstance(values, dict):
        raise RelayError(name + " must be an object")
    unknown = sorted(set(values) - set(CAPABILITY_FIELDS))
    if unknown:
        raise RelayError(name + " has unknown capabilities: " + ", ".join(unknown))
    checked: dict[str, bool | None] = {}
    for field in CAPABILITY_FIELDS:
        value = values.get(field)
        if value is not None and type(value) is not bool:
            raise RelayError(name + "." + field + " must be true, false or null")
        checked[field] = value
    return checked


def _check_native_flags(values: Any) -> dict[str, bool]:
    if values is None:
        values = {}
    if not isinstance(values, dict):
        raise RelayError("native flags must be an object")
    unknown = sorted(set(values) - set(NATIVE_FLAGS))
    if unknown:
        raise RelayError("unknown native flags: " + ", ".join(unknown))
    checked: dict[str, bool] = {}
    for field in NATIVE_FLAGS:
        value = values.get(field, False)
        if type(value) is not bool:
            raise RelayError(field + " must be a boolean")
        checked[field] = value
    return checked


def capability_record(provider: str, *, sdk: str, sdk_version: str | None,
                      declared: dict[str, bool | None], probed: dict[str, bool | None],
                      checked_on: str, source: str | None,
                      native: dict[str, bool] | None = None,
                      probe_evidence: str | None = None) -> dict[str, Any]:
    """Build one provider's capability record. ``declared`` comes from
    official docs (``source`` must name the docs URL); ``probed`` comes
    from an actual probe run and must cite its evidence digest when any
    entry is ``True``. A probe claim without evidence is rejected."""
    if provider not in PROVIDERS:
        raise RelayError("unknown provider")
    identifier(sdk)
    if sdk_version is not None and not isinstance(sdk_version, str):
        raise RelayError("sdk_version must be a string or null")
    if not isinstance(checked_on, str) or not checked_on:
        raise RelayError("checked_on must be a non-empty date string")
    if source is not None and not isinstance(source, str):
        raise RelayError("source must be a string or null")
    declared_checked = _check_capabilities(declared, name="declared")
    probed_checked = _check_capabilities(probed, name="probed")
    if any(value is True for value in probed_checked.values()) and not probe_evidence:
        raise RelayError("a probed capability needs probe evidence")
    if probe_evidence is not None and not isinstance(probe_evidence, str):
        raise RelayError("probe_evidence must be a string")
    record = {"provider": provider, "sdk": sdk, "sdk_version": sdk_version,
              "checked_on": checked_on, "source": source,
              "declared": declared_checked, "probed": probed_checked,
              "native": _check_native_flags(native),
              "probe_evidence": probe_evidence}
    canonical(record)
    return record


def register(record: dict[str, Any]) -> dict[str, Any]:
    """Register a capability record. Re-registering the same provider
    with different values is a conflict; identical values are a no-op."""
    if not isinstance(record, dict) or "provider" not in record:
        raise RelayError("capability record must name a provider")
    provider = record["provider"]
    existing = _REGISTRY.get(provider)
    if existing is not None:
        if existing != record:
            raise RelayError("capability record for " + str(provider) + " conflicts")
        return existing
    _REGISTRY[provider] = record
    return record


def get(provider: str) -> dict[str, Any]:
    if provider not in _REGISTRY:
        raise RelayError("no capability record for " + provider)
    return _REGISTRY[provider]


def matrix() -> list[dict[str, Any]]:
    return [_REGISTRY[provider] for provider in sorted(_REGISTRY)]


def clear() -> None:
    _REGISTRY.clear()
