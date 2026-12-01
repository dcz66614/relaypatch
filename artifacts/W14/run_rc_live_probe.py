"""W14: live two-provider end-to-end probe from the installed wheel.

Runs under the release-candidate venv python (installed relaypatch wheel
+ openai SDK), with its working directory outside the source tree, so the
probe exercises the shipped package, not the checkout.

Gates (same shape as the W09 probe): the environment must carry
RELAYPATCH_RC_AUTHORIZED == "1" and RELAYPATCH_RC_BUDGET_USD > 0 (the
budget is the hard cap for this probe, at most $0.01); the key files are
read into memory only, asserted to start with "sk-", and never written
to any log or evidence file. The probe refuses to run if the evidence
file already exists.

For each provider (openai gpt-6-luna, deepseek deepseek-flash) it runs
the README API flow end to end (put, offer, accept, materialize, ready),
calls the provider once with the delivered material, parses the
structured answer, and completes the ticket with the model's answer.
It also probes authentication failure with a bad key (expecting
authentication_error, no retry, no charge).

Writes artifacts/W14/release_candidate/live_probe_evidence.json.
"""

from __future__ import annotations

import json
import os
import sys
from decimal import Decimal
from pathlib import Path

# The evidence path is fixed: refusing to overwrite is part of the probe.
ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "artifacts" / "W14" / "release_candidate" / "live_probe_evidence.json"
BUDGET_CAP_USD = Decimal("0.01")
SYSTEM_PROMPT = (
    "Reply with exactly one flat JSON object whose keys are exactly "
    "limit_cents and status. Copy each delivered field exactly with the "
    "same value. Do not add explanations, do not nest the material, and "
    "do not add any text outside the JSON object."
)


def _read_key(path: str) -> str:
    text = Path(path).read_text(encoding="utf-8").strip()
    if not text.startswith("sk-") or any(c.isspace() for c in text):
        raise SystemExit("key file fails the fail-closed sk- check")
    return text


def main() -> int:
    if EVIDENCE.exists():
        raise SystemExit(f"refusing to overwrite existing evidence: {EVIDENCE}")
    if os.environ.get("RELAYPATCH_RC_AUTHORIZED") != "1":
        raise SystemExit("live probe not authorized: set RELAYPATCH_RC_AUTHORIZED=1")
    try:
        budget = Decimal(os.environ.get("RELAYPATCH_RC_BUDGET_USD", "0"))
    except Exception as exc:  # noqa: BLE001 - a bad budget is a refusal
        raise SystemExit(f"bad RELAYPATCH_RC_BUDGET_USD: {exc}") from exc
    if budget <= 0 or budget > BUDGET_CAP_USD:
        raise SystemExit("budget must be > 0 and at most $0.01 for this probe")

    from relaypatch import RelayError, Runtime, Store
    from relaypatch.adapters.base import adapter_config
    from relaypatch.adapters.openai_compatible import (
        OpenAICompatibleAdapter, parse_structured,
    )
    from relaypatch.demo import envelope
    from relaypatch.usage import price_usage
    from relaypatch.verification.verifiers import StructuredVerifier

    providers = [
        ("openai", "gpt-6-luna", os.environ["RELAYPATCH_RC_OPENAI_KEY_FILE"]),
        ("deepseek", "deepseek-flash", os.environ["RELAYPATCH_RC_DEEPSEEK_KEY_FILE"]),
    ]
    price_tables = {
        "openai": {"provider": "openai", "model": "gpt-6-luna", "currency": "USD",
                   "effective_from": "2026-11-26",
                   "source": "https://platform.openai.com/docs/pricing",
                   "unit": "per_token",
                   "rates": {"input": "0.0000001", "cached_input": "0.00000001",
                             "output": "0.0000005"}},
        "deepseek": {"provider": "deepseek", "model": "deepseek-flash",
                     "currency": "USD", "effective_from": "2026-11-26",
                     "source": "https://api-docs.deepseek.com/quick_start/pricing",
                     "unit": "per_token",
                     "rates": {"input": "0.0000003", "cached_input": "0.000000006",
                               "output": "0.0000012"}},
    }
    results: list[dict] = []
    total_priced = Decimal("0")
    for provider, model, key_file in providers:
        key = _read_key(key_file)
        config = adapter_config(provider, model, api_key_version="rc-probe")
        adapter = OpenAICompatibleAdapter(config, api_key=key)
        store = Store()
        try:
            ref = store.put("rc", "release-check", {
                "limit_cents": 30000, "status": "approved",
                "background": "omitted"})
            epoch = store.new_epoch("rc", "release-check", "reviewer")
            env = envelope(ref, epoch, "rc-handoff-1", "rc-request-1")
            env["tenant"], env["task"] = "rc", "release-check"
            runtime = Runtime(store)
            runtime.offer(env)
            runtime.accept("rc", "release-check", "rc-handoff-1")
            delivery = store.materialize(
                "rc", "release-check", "reviewer", epoch, "rc-request-1",
                ref, ["limit_cents", "status"])
            ticket = runtime.ready(
                "rc", "release-check", "rc-handoff-1", delivery["receipt_digest"])
            import time as _time
            _start = _time.perf_counter()
            record = adapter.complete({
                "system_prompt": SYSTEM_PROMPT,
                "user_evidence": json.dumps(delivery["content"], sort_keys=True),
                "model": model,
            }, response_format={"type": "json_object"})
            latency = _time.perf_counter() - _start
            answer = parse_structured(record["text"])
            expected = {"limit_cents": 30000, "status": "approved"}
            check = StructuredVerifier.verify(expected, answer)
            verdict = runtime.complete(
                "rc", "release-check", "rc-handoff-1", ticket["ticket"], answer)
            usage = record["normalized_usage"]
            priced = price_usage(price_tables[provider], usage,
                                 money_origin="list_price_estimate")
            if priced["amount"] is None:
                raise SystemExit(f"probe pricing came back unknown for {provider}")
            priced_usd = Decimal(str(priced["amount"]))
            total_priced += priced_usd
            results.append({
                "provider": provider,
                "configured_model": model,
                "returned_model": record["returned_model"],
                "provider_request_id": record["provider_request_id"],
                "resolved_revision": record["resolved_revision"],
                "answer": answer,
                "verifier_passed": check["passed"],
                "ticket_passed": verdict["passed"],
                "usage": {"input_tokens": usage["input_total"],
                          "output_tokens": usage["output_total"],
                          "cached_tokens": usage["cached_tokens"],
                          "reasoning_tokens": usage["reasoning_tokens"]},
                "priced_usd_list_price_estimate": str(priced_usd),
                "latency_seconds": round(latency, 3),
            })
        finally:
            store.close()
        # Authentication failure with a bad key: no retry, no charge. Only
        # the outcome code is recorded, never the error text: the provider's
        # message quotes the (fake) key back, and no key material belongs
        # in an evidence file.
        bad = OpenAICompatibleAdapter(config, api_key="sk-invalid-rc-probe-key")
        try:
            bad.complete({
                "system_prompt": SYSTEM_PROMPT,
                "user_evidence": '{"limit_cents": 30000, "status": "approved"}',
                "model": model,
            })
            auth_ok = False
        except RelayError as exc:
            auth_ok = str(exc).startswith("authentication_error")
        results[-1]["authentication_error_probe"] = {
            "passed": auth_ok,
            "code": "authentication_error" if auth_ok else "unexpected"}
    if total_priced > budget:
        raise SystemExit(f"probe spend ${total_priced} exceeded budget ${budget}")
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps({
        "experiment": "W14 release-candidate live probe",
        "providers": ["openai gpt-6-luna (direct)", "deepseek deepseek-flash (official API)"],
        "budget_usd_cap": str(budget),
        "total_priced_usd_list_price_estimate": str(total_priced),
        "invoice_usd": "unknown",
        "results": results,
    }, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "providers": [r["provider"] for r in results],
        "all_tickets_passed": all(r["ticket_passed"] for r in results),
        "all_auth_probes_passed": all(
            r["authentication_error_probe"]["passed"] for r in results),
        "total_priced_usd": str(total_priced),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
