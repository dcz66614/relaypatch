"""Generate artifacts/W12/results/live_status.json and verdict.json.

Reads the offline run and the preregistration, and records the live
arms as BLOCKED_EXTERNAL with the overall verdict INCONCLUSIVE. The
live comparison needs an authorized provider budget (default $0) and
the formal sample (~1546 tasks); neither exists, so no live claim is
made and no threshold is relaxed (04 §6, §9).

Run once from the handoff root after the offline comparison:
    PYTHONPATH=relaypatch python artifacts/W12/make_verdict.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "artifacts" / "W12" / "results"


def main() -> int:
    offline = json.loads((RESULTS / "offline_run.json").read_text(encoding="utf-8"))
    prereg = json.loads(
        (ROOT / "artifacts" / "W12" / "preregistration.json").read_text(
            encoding="utf-8"))
    live_status = {
        "schema_version": "relaypatch.handoff/0.1",
        "experiment_id": offline["experiment_id"],
        "status": "BLOCKED_EXTERNAL",
        "reason": ("live provider budget is $0 by default and no live "
                   "spend is authorized for this run; the W09 probe budget "
                   "($1.00) covered the probe only"),
        "live_budget_usd": "0",
        "blocked_arms": ["B0_single_agent", "B1_native_handoff",
                         "B2_native_cache", "B3_rule_reference",
                         "B5_relaypatch"],
        "unblocked_offline_arms": ["B0_single_agent", "B1_native_handoff",
                                   "B2_native_cache", "B3_rule_reference",
                                   "B5_relaypatch", "naive_full_history"],
        "what_would_unblock": ("an explicit authorized live provider "
                               "budget covering the formal sample, plus a "
                               "frozen live model version"),
        "model_calls_performed": 0,
    }
    verdict = {
        "schema_version": "relaypatch.handoff/0.1",
        "experiment_id": offline["experiment_id"],
        "verdict": "INCONCLUSIVE",
        "reasons": offline["verdict_reasons"],
        "offline": {
            "runs": len(offline["runs"]),
            "tasks": offline["tasks"],
            "repeats": offline["repeats"],
            "task_list_sha256": offline["task_list_sha256"],
            "preregistration_sha256": offline["preregistration_sha256"],
            "verdict": "INCONCLUSIVE",
            "cpao": offline["cpao"],
            "cost_known_usd": offline["cost"]["known_usd"],
            "cost_unknown": offline["cost"]["unknown"],
            "by_condition": {
                condition: {
                    "tasks_passed": agg["tasks_passed"],
                    "tasks_total": agg["tasks_total"],
                    "bytes_sent_total": agg["bytes_sent_total"],
                    "completeness_failures": agg["completeness_failures"],
                } for condition, agg
                in offline["aggregates"]["by_condition"].items()
            },
            "note": ("transmission-only comparison: bytes, calls, cache "
                     "and deterministic completeness. No quality or "
                     "savings claim is made from it."),
        },
        "formal": {
            "n_target": offline["formal_n_target"],
            "n_reached": offline["tasks"],
            "preregistration_tasks": prereg["tasks"],
            "non_inferiority_bound_pp": prereg["non_inferiority_bound_pp"],
        },
        "not_claimed": ["cost_saving", "quality_non_inferiority",
                        "cpao_improvement", "latency_improvement"],
    }
    (RESULTS / "live_status.json").write_text(
        json.dumps(live_status, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (RESULTS / "verdict.json").write_text(
        json.dumps(verdict, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(json.dumps({"live_status": live_status["status"],
                      "verdict": verdict["verdict"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
