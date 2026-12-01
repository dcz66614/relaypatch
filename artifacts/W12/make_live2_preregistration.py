"""Generate artifacts/W12/live2_preregistration.json.

Freezes the RP-W12-20261128-live2 experiment BEFORE any live2 run
(04 §5): task list hash, cluster split, frozen models and prices,
frozen prompt v2, seed, repeats, non-inferiority bound, formal N,
primary comparisons, and the cost-guard outcome. A later change to
any of these is a new experiment version, not a silent edit; the old
holdout is then void.

The cost guard FAILED: the inherited conservative estimator
(estimate_live2_cost.py, same method as the live1 estimator: 800
output tokens per call) prices 244,980 calls at $172.68, above the
$100 stop rule. The preregistration records that failure and marks
the live run BLOCKED until the cost question is resolved (see the
"cost_guard" section and the measured cross-check inside it). The
freeze itself spends nothing.

Run once from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W12/make_live2_preregistration.py
"""
from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))
sys.path.insert(0, str(ROOT / "artifacts" / "W12"))

from bench.live import PRICE_TABLES, SYSTEM_PROMPT, prompt_hash  # noqa: E402
from generate_live2_tasks import SEED, list_sha256  # noqa: E402

OUT = ROOT / "artifacts" / "W12" / "live2_preregistration.json"
TASKS_JSON = ROOT / "artifacts" / "W12" / "live2_tasks.json"
ESTIMATE_JSON = ROOT / "artifacts" / "W12" / "live2_estimate.json"


def main() -> int:
    tasks = json.loads(TASKS_JSON.read_text(encoding="utf-8"))
    estimate = json.loads(ESTIMATE_JSON.read_text(encoding="utf-8"))
    clusters: dict[str, dict[str, int]] = {}
    for task in tasks:
        clusters.setdefault(task["cluster"], {"calibration": 0, "holdout": 0})
        clusters[task["cluster"]][task["split"]] += 1
    jobs = len(tasks) * 6 * 3 * 2
    assert jobs == 244980, jobs
    assert estimate["jobs"] == jobs
    assert prompt_hash() == (
        "sha256:15f8712106715bcb7baf4c5d583caa36bbc02f60f8bb6876c0158fbfbf40dace"), \
        prompt_hash()
    result = {
        "schema_version": "relaypatch.handoff/0.1",
        "experiment_id": "RP-W12-20261128-live2",
        "generated_by": "artifacts/W12/make_live2_preregistration.py",
        "checked_on": "2026-11-28",
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_sha": None,
        "git_note": ("no git repository covers this work; the frozen "
                     "reference is the task-list hash below, not a commit"),
        "amends": ("artifacts/W12/preregistration.json (frozen; this is "
                   "a new experiment version, not an edit of it)"),
        "authorization": {
            "source": "Sam, RelayPatch side chat, 2026-11-28 13:01 GMT",
            "words": "继续跑测试 没问题了就提交",
            "prior_authorization": ("Sam, 2026-11-26: '没有预算 跑就完了' "
                                    "— no budget cap — still in force"),
            "interpretation": ("Continue running tests; if no problems, "
                               "proceed to submission. This segment "
                               "expands and freezes the formal sample "
                               "only and runs no live calls."),
        },
        "task_list_sha256": list_sha256(tasks),
        "task_list": "artifacts/W12/live2_tasks.json",
        "task_list_note": (
            "relaypatch.canonical.digest cannot hash this list "
            "(canonical() caps a single JSON value at 1,048,576 bytes / "
            "4,096 items; the list is ~4.17 MB / 6,805 items). The hash "
            "uses the same byte serialization via hashlib "
            "(generate_live2_tasks.list_sha256); on the frozen 28 it "
            "agrees with canonical.digest (sha256:08518282b2609...)."),
        "tasks": len(tasks),
        "clusters": clusters,
        "information_permissions": ("all conditions receive the same task "
                                    "object, history, contract and "
                                    "required_fields; no condition sees "
                                    "another condition's output or the "
                                    "holdout labels during calibration"),
        "conditions": ["B0_single_agent", "B1_native_handoff",
                       "B2_native_cache", "B3_rule_reference",
                       "B5_relaypatch", "naive_full_history"],
        "teaching_only": ["naive_full_history"],
        "unsupported_conditions": ["B6_native_token_kv",
                                   "B7_heterogeneous"],
        "not_run_conditions": ["B4_leanctx"],
        "versions": {
            "relaypatch_bench": "W12 offline bench, live2 sample (no "
                                "release version; code frozen by "
                                "task-list hash)",
            "scorer": ("bench.compare.score_structured (template "
                       "dispatch; frozen 28 resolved via _FROZEN_TEMPLATE, "
                       "branch bodies unchanged) + "
                       "verification.StructuredVerifier (deterministic)"),
            "model": None,
            "model_note": ("no live model in the offline expansion; the "
                           "live arms are frozen below and BLOCKED on the "
                           "cost guard until resolved"),
        },
        "frozen_models": {
            "openai": "gpt-6-luna",
            "deepseek": "deepseek-flash",
        },
        "seed": SEED,
        "repeats_per_task": 3,
        "jobs_planned": jobs,
        "cache_strata": ["cold (repeat 1, empty cache)",
                         "hot (repeats 2-3, warmed cache)"],
        "non_inferiority_bound_pp": 2,
        "alpha_one_sided": "0.05",
        "power": "0.80",
        "formal_n": 6805,
        "formal_n_note": ("04 §6 conservative recomputation from the "
                          "live1 run: Wilson upper bound on the observed "
                          "paired disagreement rate, B5 vs B1 "
                          "(8/28 tasks disagreed, Wilson upper 0.440, "
                          "N = 6,805). This experiment IS the formal "
                          "sample."),
        "exclusion_rules": ("a run is excluded only if the harness "
                            "itself errors; excluded runs are listed with "
                            "their reason, never silently dropped"),
        "holdout_rule": ("no threshold, model, prompt, or selection is "
                         "tuned on the holdout split; a change after "
                         "seeing holdout results is a new experiment "
                         "version"),
        "primary_comparisons": ["B5_relaypatch vs B1_native_handoff",
                                "B2_native_cache vs B1_native_handoff",
                                "B3_rule_reference vs B1_native_handoff"],
        "prompt": {
            "version": 2,
            "system_prompt": SYSTEM_PROMPT,
            "system_prompt_sha256": prompt_hash(),
            "user_evidence": ("canonical JSON of {\"objective\", "
                              "\"material\", \"answer_fields\"}; \"material\" "
                              "is exactly the payload "
                              "bench.baselines.strategies.build_payload "
                              "returns for that condition"),
            "response_format": {"type": "json_object"},
        },
        "prices": {
            "tables": PRICE_TABLES,
            "rates_unit": ("per_token (W06 price_usage convention). "
                           "Source prices quoted per 1M tokens, divided "
                           "by 1,000,000: openai $0.10/$0.01/$0.50, "
                           "deepseek peak $0.30/$0.006/$1.20, off-peak "
                           "$0.15/$0.003/$0.60."),
            "checked_on": "2026-11-26",
            "sources": {
                "openai": "https://platform.openai.com/docs/pricing",
                "deepseek": "https://api-docs.deepseek.com/quick_start/pricing",
            },
            "invoice": "unknown until the providers bill it; never 0",
            "unknown_costs": ["cache_storage", "cache_write", "cpu",
                              "gpu", "network", "invoice"],
        },
        "cost_guard": {
            "guard_usd": "100",
            "estimate": estimate["estimated_total_cost_usd"],
            "estimate_method": ("artifacts/W12/estimate_live2_cost.py: "
                                "same method as the live1 estimator, "
                                "244,980 jobs, chars/4 tokens, cold third "
                                "at full input / hot two-thirds cached, "
                                "800 output tokens assumed per call, peak "
                                "rates for deepseek"),
            "guard_passed": estimate["guard_passed"],
            "live_run_blocked": True,
            "block_reason": ("conservative estimate $172.68 exceeds the "
                             "$100 stop rule from the task brief; do not "
                             "start the live run until this is resolved"),
            "measured_cross_check": {
                "live1_actual_per_call_usd": "0.000179",
                "linear_scaling_244980_calls_usd": "43.92",
                "note": ("live1 actually spent $0.180724 for 1,008 calls "
                         "($0.000179/call). Linear scaling gives ~$44. "
                         "The estimator overshoots mainly on output "
                         "tokens: it assumes 800/call, but live1 measured "
                         "254,207 output tokens / 1,008 calls = 252/call "
                         "(229,921 of them reasoning). At 252 output "
                         "tokens/call the same method gives ~$58.57 at "
                         "peak rates (~$38 at off-peak deepseek). The "
                         "800-token assumption was NOT changed to fit the "
                         "guard — changing it post hoc would be relaxing "
                         "the rule. Resolution needs a decision: accept "
                         "the conservative $172.68, re-derive the "
                         "estimate from measured output tokens with "
                         "justification, or get Sam's explicit go-ahead."),
            },
        },
        "verdict_rule": ("INCONCLUSIVE unless live quality and live cost "
                         "are both measured on the formal sample; "
                         "thresholds are never relaxed after the fact; "
                         "repeats are not independent samples"),
        "model_calls_performed": 0,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({"output": str(OUT),
                      "experiment_id": result["experiment_id"],
                      "task_list_sha256": result["task_list_sha256"],
                      "tasks": result["tasks"],
                      "cost_guard_passed": result["cost_guard"]["guard_passed"],
                      "live_run_blocked": True},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
