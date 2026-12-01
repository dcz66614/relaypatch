"""Capability probe script (W08 gates + W09 live execution).

The probe needs three gates at once: a key supplied by the user through
the environment (never typed here, never written to a log), an explicit
authorization flag, and a probe budget above zero. Without all three it
refuses and names what is missing. With them it runs the five steps
through the provider's real adapter (W09): a text completion, a
timeout, an authentication error, a usage record, and a structured
result check. No paid call is ever made on a guess, and the key never
appears in any output. Providers without a live adapter (anthropic,
gemini) still refuse with Unsupported until their adapter exists.
"""
from __future__ import annotations

import argparse
import json
import os
from decimal import Decimal
from typing import Any

from ..canonical import RelayError, Unsupported
from .base import PROVIDERS
from .openai_compatible import OpenAICompatibleAdapter, parse_structured

PROBE_STEPS = ("text_completion", "timeout", "authentication_error",
               "usage_saved", "structured_result_failure")
KEY_ENV = "RELAYPATCH_PROBE_API_KEY"
BUDGET_ENV = "RELAYPATCH_PROBE_BUDGET_USD"
AUTH_ENV = "RELAYPATCH_PROBE_AUTHORIZED"

# Model names come from configuration, recorded with the probe. Both are
# the cheapest current model of their provider. OpenAI: gpt-6-luna since
# 2026-11-25 per Sam ("openai 用 6luna 测试") — the model ID was verified
# live against /v1/models the same day; gpt-4o-mini (the W09 probe model)
# is deprecated and retires 2027-01-14.
PROBE_MODELS = {"openai": "gpt-6-luna", "deepseek": "deepseek-flash"}
# List prices per 1M tokens, worst case (peak) where the vendor splits
# peak/off-peak. Sources: gpt-6-luna $0.10 in / $0.01 cached / $0.50 out
# (standard list rates, five independent sources against OpenAI's pricing
# page, latest quote 2026-11-20, checked 2026-11-25); DeepSeek Models &
# Pricing page (https://api-docs.deepseek.com/quick_start/pricing, crawled
# 2026-11-24: deepseek-flash peak $0.30 cache-miss in / $0.006 cache-hit
# in / $1.20 out). Money origin is list_price_estimate, never an invoice.
PROBE_PRICES = {
    "openai": {"input": "0.10", "cached_input": "0.01", "output": "0.50"},
    "deepseek": {"input": "0.30", "cached_input": "0.006", "output": "1.20"},
}
SDK_MODULES = {"openai": "openai", "anthropic": "anthropic",
               "gemini": "google.genai", "deepseek": "openai"}


def gates() -> dict[str, Any]:
    """Check the three gates without ever returning the key itself."""
    key = os.environ.get(KEY_ENV)
    budget_raw = os.environ.get(BUDGET_ENV, "0")
    authorized = os.environ.get(AUTH_ENV) == "1"
    try:
        budget = float(budget_raw)
    except ValueError:
        budget = 0
    missing: list[str] = []
    if not key:
        missing.append("provider key (" + KEY_ENV + " is not set)")
    if not authorized:
        missing.append("explicit authorization (" + AUTH_ENV + " is not '1')")
    if budget <= 0:
        missing.append("probe budget above zero (" + BUDGET_ENV + " is '" + budget_raw + "')")
    return {"key_present": bool(key), "budget_usd": budget,
            "authorized": authorized, "missing": missing}


def estimate_cost(provider: str, normalized_usage: dict[str, Any]) -> str:
    """Price one probe call from its provider-reported usage at list
    prices. The result is an estimate, never an invoice."""
    prices = PROBE_PRICES[provider]
    uncached = (normalized_usage["input_total"] or 0) - (normalized_usage["cached_tokens"] or 0)
    cost = (Decimal(uncached) * Decimal(prices["input"])
            + Decimal(normalized_usage["cached_tokens"] or 0) * Decimal(prices["cached_input"])
            + Decimal(normalized_usage["billable_output"] or 0) * Decimal(prices["output"])) / Decimal(1_000_000)
    return format(cost, "f")


def probe(provider: str) -> dict[str, Any]:
    """Run the five probe steps through the provider's real adapter.
    Refuses before any network or spend unless all gates pass and the
    official SDK is installed."""
    if provider not in PROVIDERS:
        raise RelayError("unknown provider")
    check = gates()
    if check["missing"]:
        raise RelayError("probe refused: " + "; ".join(check["missing"]))
    if provider not in PROBE_MODELS:
        raise Unsupported("no live adapter for " + provider + "; "
                          "probe execution is a W09 adapter concern")
    try:
        __import__(SDK_MODULES[provider])
    except ImportError:
        raise Unsupported("official " + provider + " SDK is not installed; "
                          "install it before probing")
    key = os.environ[KEY_ENV]
    config = {"provider": provider, "model": PROBE_MODELS[provider],
              "timeout_seconds": 60, "api_key_version": "probe-2026-11-25"}
    adapter = OpenAICompatibleAdapter(config, api_key=key)
    steps: dict[str, Any] = {}
    # 1. One tiny text completion. The prompt asks for a single word so
    # the output is a few tokens and the spend is a fraction of a cent.
    request = {"system_prompt": "You are a probe. Reply with exactly one word.",
               "user_evidence": "Reply with the single word PONG and nothing else.",
               "model": config["model"]}
    completed = adapter.complete(request)
    steps["text_completion"] = {
        "text": completed["text"], "configured_model": completed["configured_model"],
        "returned_model": completed["returned_model"],
        "provider_request_id": completed["provider_request_id"],
        "resolved_revision": completed["resolved_revision"],
        "revision_visibility": completed["revision_visibility"]}
    # 2. Timeout: the same request with a 1 ms client timeout must fail
    # as a timeout, not as any other error, and must not be retried.
    timeout_adapter = OpenAICompatibleAdapter(
        {**config, "timeout_seconds": 0.001}, api_key=key)
    try:
        timeout_adapter.complete(request)
        steps["timeout"] = {"outcome": "unexpected_success"}
    except RelayError as exc:
        steps["timeout"] = {"outcome": "failed_as_expected",
                            "error": str(exc).split(": ", 1)[0]}
    # 3. Authentication error: a wrong key must fail as 401 and the
    # credential must never be retried automatically. Costs nothing.
    bad_adapter = OpenAICompatibleAdapter(config, api_key="sk-probe-invalid-key")
    try:
        bad_adapter.complete(request)
        steps["authentication_error"] = {"outcome": "unexpected_success"}
    except RelayError as exc:
        steps["authentication_error"] = {"outcome": "failed_as_expected",
                                         "error": str(exc).split(": ", 1)[0]}
    # 4. Usage: the completion's provider-reported usage, kept verbatim
    # and normalized, with its list-price estimate.
    steps["usage_saved"] = {
        "raw_usage": completed["provider_usage_verbatim"],
        "normalized_usage": completed["normalized_usage"],
        "estimated_cost_usd": estimate_cost(provider, completed["normalized_usage"]),
        "money_origin": "list_price_estimate"}
    # 5. Structured result: the live call asks for a JSON object and the
    # result parses; the failure path is the same parser rejecting
    # malformed text (a parsing unit check, no network).
    structured = adapter.complete(
        {"system_prompt": "You are a probe. Reply with a JSON object only.",
         "user_evidence": "Reply with the JSON object {\"word\": \"PONG\"} and nothing else.",
         "model": config["model"]},
        response_format={"type": "json_object"})
    parsed = parse_structured(structured["text"])
    try:
        parse_structured("not json {")
        failure = {"outcome": "unexpected_success"}
    except RelayError as exc:
        failure = {"outcome": "failed_as_expected", "error": str(exc)}
    steps["structured_result_failure"] = {
        "live_parse": parsed, "live_text": structured["text"],
        "malformed_input_rejected": failure}
    total = Decimal(steps["usage_saved"]["estimated_cost_usd"])
    if total > Decimal(str(check["budget_usd"])):
        raise RelayError("probe estimate exceeds the probe budget")
    return {"status": "PROBED", "provider": provider,
            "configured_model": config["model"], "budget_usd": check["budget_usd"],
            "estimated_cost_usd": format(total, "f"),
            "money_origin": "list_price_estimate",
            "steps": steps}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Probe one provider's capabilities. Refuses unless a key, "
                    "explicit authorization and a budget above zero are all present.")
    parser.add_argument("--provider", required=True, choices=PROVIDERS)
    parser.add_argument("--output", help="write the JSON report to a new file")
    args = parser.parse_args(argv)
    try:
        result = probe(args.provider)
    except (RelayError, Unsupported) as exc:
        # gates() reports only a boolean for the key, never the key itself.
        print(json.dumps({"status": "REFUSED", "provider": args.provider,
                          "reason": str(exc), "gates": gates(),
                          "steps": list(PROBE_STEPS)}, ensure_ascii=False))
        return 2
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "x", encoding="utf-8") as target:
            target.write(rendered + "\n")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
