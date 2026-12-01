"""Provider adapter base contract (W08, offline preparation).

No provider SDK is imported here and no network call is made. A real
adapter (W09) subclasses :class:`BaseAdapter` and implements
: meth:`BaseAdapter.complete` with the provider's official SDK. Until
then every capability is explicitly unsupported: an unprobed capability
is never reported as working, and a missing credential is never
retried with the same key.
"""
from __future__ import annotations

from typing import Any

from ..canonical import RelayError, Unsupported, canonical, check_digest, identifier
from ..usage import normalize_usage

# deepseek was added 2026-11-24: Sam chose OpenAI + DeepSeek for the live
# probe instead of the plan's Anthropic/Gemini alternates. DeepSeek has no
# own Python SDK; its docs specify the OpenAI SDK with
# base_url https://api.deepseek.com/v1, so it shares the OpenAI-compatible
# adapter. The plan deviation is recorded in artifacts/W09/live_probe.md.
PROVIDERS = ("openai", "anthropic", "gemini", "deepseek")
ERROR_CODES = ("authentication_error", "timeout", "rate_limited",
               "invalid_request", "server_error", "unknown")
MINIMAL_REQUEST_KEYS = ("system_prompt", "user_evidence", "model")


def adapter_config(provider: str, model: str, *, timeout_seconds: float = 60,
                   api_key_version: str = "unregistered") -> dict[str, Any]:
    """Validate the adapter configuration. The model name comes from
    configuration, never from a guess; the key itself is never stored
    here, only a version label for the credential that was used."""
    if provider not in PROVIDERS:
        raise RelayError("unknown provider")
    identifier(model)
    identifier(api_key_version)
    if type(timeout_seconds) not in (int, float) or timeout_seconds <= 0:
        raise RelayError("timeout must be a positive number of seconds")
    return {"provider": provider, "model": model,
            "timeout_seconds": timeout_seconds,
            "api_key_version": api_key_version, "max_retries": 0}


def validate_request(request: Any) -> dict[str, Any]:
    """The minimal request every adapter accepts: system prompt, user
    evidence, and the configured model. Tool calls are optional."""
    if not isinstance(request, dict):
        raise RelayError("adapter request must be an object")
    missing = [key for key in MINIMAL_REQUEST_KEYS if key not in request]
    if missing:
        raise RelayError("adapter request is missing: " + ", ".join(sorted(missing)))
    if not isinstance(request["system_prompt"], str) or not request["system_prompt"]:
        raise RelayError("system_prompt must be a non-empty string")
    canonical(request)
    return request


def normalize_response(raw: Any, *, provider: str, configured_model: str,
                       cache_included: bool = False,
                       reasoning_included: bool = False) -> dict[str, Any]:
    """Turn one raw provider response into the canonical record. The
    text is taken as returned, never invented; the raw usage is kept
    verbatim and normalized separately by :mod:`relaypatch.usage`. The
    resolved revision is ``unknown`` unless the provider reports one;
    a model alias or a date is never treated as a weights revision.
    ``cache_included`` / ``reasoning_included`` describe the vendor's
    own counting: True when the vendor's input total already contains
    the cached tokens, or its output total already contains the
    reasoning tokens. The defaults keep the W08 offline behaviour;
    the OpenAI-compatible adapter passes True for both, because
    OpenAI and DeepSeek both count cached input inside the input
    total and reasoning tokens inside the output total."""
    if provider not in PROVIDERS:
        raise RelayError("unknown provider")
    if not isinstance(raw, dict):
        raise RelayError("provider response must be an object")
    text = raw.get("text")
    if not isinstance(text, str):
        raise RelayError("provider response has no text output")
    if "usage" not in raw:
        raise RelayError("provider response has no usage")
    normalized = normalize_usage(raw["usage"], cache_included=cache_included,
                                 reasoning_included=reasoning_included,
                                 quantity_origin="provider_reported")
    revision = raw.get("resolved_revision")
    if revision is None:
        revision, visibility = "unknown", "unknown"
    else:
        if not isinstance(revision, str) or not revision:
            raise RelayError("resolved_revision must be a non-empty string")
        visibility = "provider_reported"
    request_id = raw.get("provider_request_id")
    if request_id is not None and not isinstance(request_id, str):
        raise RelayError("provider_request_id must be a string")
    return {"provider": provider, "configured_model": configured_model,
            "returned_model": raw.get("returned_model"),
            "provider_request_id": request_id,
            "resolved_revision": revision, "revision_visibility": visibility,
            "text": text, "raw_usage": raw["usage"],
            "normalized_usage": normalized}


def map_error(status: int | None, message: str) -> dict[str, Any]:
    """Map a provider failure to the canonical error code. A 401 means
    the credential version is invalid: the related path is blocked and
    the same credential is never retried automatically."""
    if not isinstance(message, str) or not message:
        raise RelayError("error message must be a non-empty string")
    if status == 401:
        return {"code": "authentication_error",
                "credential_status": "invalid", "retry_allowed": False,
                "message": message}
    if status == 408 or (status is None and "timed out" in message.lower()):
        return {"code": "timeout", "credential_status": "unchanged",
                "retry_allowed": True, "message": message}
    if status == 429:
        return {"code": "rate_limited", "credential_status": "unchanged",
                "retry_allowed": True, "message": message}
    if status is not None and 400 <= status < 500:
        return {"code": "invalid_request", "credential_status": "unchanged",
                "retry_allowed": False, "message": message}
    if status is not None and status >= 500:
        return {"code": "server_error", "credential_status": "unchanged",
                "retry_allowed": True, "message": message}
    return {"code": "unknown", "credential_status": "unchanged",
            "retry_allowed": False, "message": message}


class BaseAdapter:
    """The minimal adapter every provider must implement. All methods
    raise :class:`Unsupported` until a real W09 adapter overrides them,
    so an unimplemented provider can never be mistaken for a working one."""

    def __init__(self, config: dict[str, Any]) -> None:
        if not isinstance(config, dict):
            raise RelayError("adapter config must be an object")
        self.config = adapter_config(config["provider"], config["model"],
                                     timeout_seconds=config.get("timeout_seconds", 60),
                                     api_key_version=config.get("api_key_version", "unregistered"))

    @property
    def provider(self) -> str:
        return str(self.config["provider"])

    @property
    def model(self) -> str:
        return str(self.config["model"])

    def complete(self, request: dict[str, Any]) -> dict[str, Any]:
        raise Unsupported("no provider adapter is implemented; use portable JSON")

    def capabilities(self) -> dict[str, Any]:
        from .capabilities import capability_record
        return capability_record(self.provider, sdk="uninstalled", sdk_version=None,
                                 declared={}, probed={}, checked_on="2026-11-23",
                                 source=None)
