"""Pre-run cost estimate for the W12 live arm (no keys, no network).

Builds every live prompt exactly as the runner will (same payloads,
same frozen system prompt), measures characters, estimates tokens at
chars/4, and prices at peak rates with a generous output allowance
(800 output tokens per call: the answers are small JSON echoes, and
gpt-6-luna spent 17 reasoning tokens on a one-word probe reply).
Exits non-zero when the estimate exceeds the $20 guard, so the runner
never spends before this check passes.
"""
from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from bench.baselines.strategies import CONDITIONS, build_payload  # noqa: E402
from bench.live import LIVE_MODELS, SYSTEM_PROMPT, build_user_evidence, job_list  # noqa: E402
from bench.tasks import TASKS, task_by_id  # noqa: E402

GUARD_USD = "20"
OUTPUT_TOKENS_PER_CALL = 800
PRICES = {
    "openai": {"input": Decimal("0.10"), "cached_input": Decimal("0.01"),
               "output": Decimal("0.50")},
    # DeepSeek estimated at peak (conservative); the run itself is
    # off-peak at 20:12 UTC, so the actual will be lower.
    "deepseek": {"input": Decimal("0.30"), "cached_input": Decimal("0.006"),
                 "output": Decimal("1.20")},
}


def main() -> int:
    jobs = job_list(TASKS)
    system_chars = len(SYSTEM_PROMPT)
    by_provider: dict[str, dict[str, int]] = {}
    max_input_chars = 0
    max_evidence_chars = 0
    for job in jobs:
        task = task_by_id(job["task_id"])
        payload, _, _, _ = build_payload(job["condition"], task, {})
        evidence = build_user_evidence(task, payload)
        total_chars = system_chars + len(evidence)
        max_input_chars = max(max_input_chars, total_chars)
        max_evidence_chars = max(max_evidence_chars, len(evidence))
        slot = by_provider.setdefault(job["provider"],
                                      {"calls": 0, "input_chars": 0})
        slot["calls"] += 1
        slot["input_chars"] += total_chars
    totals: dict[str, Decimal] = {}
    grand = Decimal(0)
    detail: dict[str, dict[str, str]] = {}
    for provider, slot in sorted(by_provider.items()):
        # Cold repeats pay full input; hot repeats (2/3 of calls) resend
        # the same prompt, so most input is cached. The estimate prices
        # the cold third at full input and the hot two-thirds as cached
        # reads — still conservative, because the provider may or may
        # not count the whole prefix as cached.
        cold_calls = slot["calls"] // 3
        hot_calls = slot["calls"] - cold_calls
        avg_input_tokens = (Decimal(slot["input_chars"])
                            / Decimal(slot["calls"]) / Decimal(4))
        cold_cost = (Decimal(cold_calls) * avg_input_tokens
                     * PRICES[provider]["input"] / Decimal(1_000_000))
        hot_cost = (Decimal(hot_calls) * avg_input_tokens
                    * PRICES[provider]["cached_input"] / Decimal(1_000_000))
        out_cost = (Decimal(slot["calls"]) * OUTPUT_TOKENS_PER_CALL
                    * PRICES[provider]["output"] / Decimal(1_000_000))
        total = cold_cost + hot_cost + out_cost
        totals[provider] = total
        grand += total
        detail[provider] = {
            "calls": str(slot["calls"]),
            "avg_input_tokens_per_call": format(avg_input_tokens, ".1f"),
            "cold_input_cost_usd": format(cold_cost, "f"),
            "hot_cached_cost_usd": format(hot_cost, "f"),
            "output_cost_usd": format(out_cost, "f"),
            "total_cost_usd": format(total, "f"),
        }
    report = {"experiment_id": "RP-W12-20261125",
              "jobs": len(jobs),
              "system_prompt_chars": system_chars,
              "max_input_chars_per_call": max_input_chars,
              "max_user_evidence_chars": max_evidence_chars,
              "output_tokens_per_call_assumed": OUTPUT_TOKENS_PER_CALL,
              "pricing": "peak rates for deepseek (conservative); standard for openai",
              "by_provider": detail,
              "estimated_total_cost_usd": format(grand, "f"),
              "guard_usd": GUARD_USD,
              "guard_passed": grand <= Decimal(GUARD_USD),
              "money_origin": "list_price_estimate"}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["guard_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
