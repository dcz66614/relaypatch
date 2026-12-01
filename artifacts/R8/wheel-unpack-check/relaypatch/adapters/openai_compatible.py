"""OpenAI-compatible provider adapter (W09).

One adapter serves both OpenAI and DeepSeek: DeepSeek publishes no own
Python SDK and its docs specify the OpenAI SDK with
``base_url=https://api.deepseek.com/v1``. The client is the official
``openai`` package (3.57.0 in the probe venv); no request field is
invented. The model name always comes from configuration. Usage counts
are translated from the provider's ``prompt_tokens`` /
``completion_tokens`` names into the canonical ``input_tokens`` /
``output_tokens`` names, while the provider's verbatim usage object is
kept alongside so the raw record is never lost. A provider that does
not report a weights revision resolves to ``unknown``; a model alias or
a date is never treated as a revision.
"""
from __future__ import annotations

import json
from typing import Any

from ..canonical import RelayError, Unsupported, canonical
from .base import BaseAdapter, map_error, validate_request

# The official ``openai`` package is an optional dependency: importing
# this module must not require it. It is imported lazily in
# ``OpenAICompatibleAdapter.__init__`` and raises Unsupported when it is
# absent, so the stdlib-only test suite keeps running without the SDK.

BASE_URLS = {"openai": None, "deepseek": "https://api.deepseek.com/v1"}


def parse_structured(text: str) -> dict[str, Any]:
    """Parse one structured (JSON) model result. A result that is not
    valid JSON fails closed with RelayError; the caller never guesses
    fields out of malformed text."""
    if not isinstance(text, str):
        raise RelayError("structured result must be text")
    try:
        parsed = json.loads(text)
    except (ValueError, TypeError) as exc:
        raise RelayError("structured result is not valid JSON: " + str(exc))
    if not isinstance(parsed, dict):
        raise RelayError("structured result must be a JSON object")
    return parsed


def _translate_usage(raw_usage: Any) -> dict[str, Any]:
    """Translate one provider usage object into canonical counts. The
    provider's own field names are kept verbatim in the returned
    ``provider_usage`` entry; the canonical counts are what the cost
    ledger prices."""
    if not isinstance(raw_usage, dict):
        raise RelayError("provider usage must be an object")
    prompt = raw_usage.get("prompt_tokens")
    completion = raw_usage.get("completion_tokens")
    if type(prompt) is not int or type(completion) is not int:
        raise RelayError("provider usage is missing token counts")
    prompt_details = raw_usage.get("prompt_tokens_details") or {}
    completion_details = raw_usage.get("completion_tokens_details") or {}
    cached = prompt_details.get("cached_tokens", raw_usage.get("prompt_cache_hit_tokens", 0))
    reasoning = completion_details.get("reasoning_tokens", 0)
    if type(cached) is not int or type(reasoning) is not int:
        raise RelayError("provider usage has non-integer detail counts")
    return {"input_tokens": prompt, "output_tokens": completion,
            "cached_tokens": cached, "reasoning_tokens": reasoning,
            "provider_usage": raw_usage}


class OpenAICompatibleAdapter(BaseAdapter):
    """A real adapter for OpenAI and DeepSeek chat completions. The API
    key is held only for the life of this object and never written to a
    log; only the ``api_key_version`` label from the configuration is
    recorded. Retries are off: a failed request is evidence, not
    something to silently repeat."""

    def __init__(self, config: dict[str, Any], *, api_key: str,
                 base_url: str | None = None,
                 http_client: Any | None = None) -> None:
        super().__init__(config)
        if not isinstance(api_key, str) or not api_key or any(c.isspace() for c in api_key):
            raise RelayError("adapter needs a non-empty API key without whitespace")
        if self.provider not in BASE_URLS:
            raise RelayError("unknown provider for the OpenAI-compatible adapter")
        try:
            import openai
        except ImportError:
            raise Unsupported("official openai SDK is not installed; "
                              "install it before probing")
        self._openai = openai
        resolved_base_url = base_url if base_url is not None else BASE_URLS[self.provider]
        # http_client is optional and backward-compatible (None keeps
        # the SDK's default client, which reads the proxy env vars).
        # live3 passes an explicit httpx client for the relay arm so
        # its requests go through the 3130 tunnel proxy instead of
        # the default 3128 egress proxy, which cannot reach the relay.
        client_kwargs: dict[str, Any] = {
            "api_key": api_key, "base_url": resolved_base_url,
            "timeout": self.config["timeout_seconds"], "max_retries": 0}
        if http_client is not None:
            client_kwargs["http_client"] = http_client
        self._client = openai.OpenAI(**client_kwargs)

    def complete(self, request: dict[str, Any], *,
                 response_format: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send one chat completion and return the canonical record. The
        text is taken as returned, never invented."""
        validate_request(request)
        if response_format is not None:
            canonical(response_format)
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": request["system_prompt"]},
                          {"role": "user", "content": request["user_evidence"]}],
                timeout=self.config["timeout_seconds"],
                response_format=response_format)  # type: ignore[arg-type]
        except self._openai.AuthenticationError as exc:
            raise RelayError(map_error(401, str(exc))["code"] + ": " + str(exc))
        except self._openai.APITimeoutError as exc:
            raise RelayError(map_error(None, "timed out: " + str(exc))["code"] + ": " + str(exc))
        except self._openai.RateLimitError as exc:
            raise RelayError(map_error(429, str(exc))["code"] + ": " + str(exc))
        except self._openai.APIStatusError as exc:
            status = getattr(exc, "status_code", None)
            raise RelayError(map_error(status, str(exc))["code"] + ": " + str(exc))
        except self._openai.APIError as exc:
            raise RelayError(map_error(None, str(exc))["code"] + ": " + str(exc))
        usage = _translate_usage(response.usage.model_dump())
        raw = {"text": (response.choices[0].message.content
                        if response.choices and response.choices[0].message.content is not None
                        else None),
               "usage": {"input_tokens": usage["input_tokens"],
                         "output_tokens": usage["output_tokens"],
                         "cached_tokens": usage["cached_tokens"],
                         "reasoning_tokens": usage["reasoning_tokens"]},
               "returned_model": response.model,
               "provider_request_id": response.id,
               "resolved_revision": None}
        record = self._normalize(raw)
        record["provider_usage_verbatim"] = usage["provider_usage"]
        return record

    def _normalize(self, raw: dict[str, Any]) -> dict[str, Any]:
        from .base import normalize_response
        return normalize_response(raw, provider=self.provider,
                                  configured_model=self.model,
                                  cache_included=True, reasoning_included=True)
