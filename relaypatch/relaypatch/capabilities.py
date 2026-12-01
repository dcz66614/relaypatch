"""Compatibility checks are necessary conditions, never capability certificates."""
from __future__ import annotations

from typing import Any

from .canonical import RelayError, Unsupported, canonical, check_digest

TOKEN_MATCH = ("tokenizer_revision", "tokenizer_digest", "chat_template_digest", "special_tokens_digest")
KV_MATCH = TOKEN_MATCH + ("weights_revision", "weights_digest", "adapter_revision", "rope_digest",
    "positions_digest", "kv_format", "kv_dtype", "prefix_digest", "tenant", "task")


def negotiate(mode: str, source: dict[str, Any], target: dict[str, Any],
              evaluation: dict[str, Any] | None = None) -> dict[str, Any]:
    canonical(source)
    canonical(target)
    if mode == "portable_json":
        return {"mode": mode, "compatible": True, "implemented": True, "usable": True, "reason": "restricted JSON is implemented"}
    if mode not in ("token_ids", "kv_cache", "latent"):
        raise RelayError("unknown delivery mode")
    if mode == "latent":
        canonical(evaluation)
        return {"mode": mode, "compatible": None, "implemented": False, "usable": False,
            "reason": "route-specific evaluation and a real implementation are required; no latent backend is bundled"}
    flags = ("export_token_ids", "accept_token_ids") if mode == "token_ids" else ("export_kv", "import_kv")
    fields = TOKEN_MATCH if mode == "token_ids" else KV_MATCH
    missing = [field for field in fields if not isinstance(source.get(field), str) or not source[field]
        or not isinstance(target.get(field), str) or not target[field]]
    mismatches = [field for field in fields if source.get(field) != target.get(field)]
    for field in fields:
        if field.endswith("digest") and field not in missing:
            try:
                check_digest(source[field])
                check_digest(target[field])
            except RelayError:
                missing.append(field)
    flags_ok = source.get(flags[0]) is True and target.get(flags[1]) is True
    compatible = flags_ok and not missing and not mismatches
    return {"mode": mode, "compatible": compatible, "implemented": False, "usable": False,
        "missing_or_invalid": sorted(set(missing)), "mismatches": mismatches,
        "reason": "identity checks pass; backend remains unimplemented" if compatible else "endpoint support or exact identity checks failed"}


def invoke_native(*args: Any, **kwargs: Any) -> None:
    raise Unsupported("native token/KV/latent execution is not implemented; use portable JSON")
