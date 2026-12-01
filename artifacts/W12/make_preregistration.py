"""Generate artifacts/W12/preregistration.json.

Freezes the W12 experiment design BEFORE the holdout run (04 §5):
task list hash, information permissions, versions, budget, scorers,
cluster split, non-inferiority bound, sample-size plan, exclusion
rules, seed. Nothing here is tuned after seeing results; a later
change is a new experiment version, not a silent edit.

Run once from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W12/make_preregistration.py
"""
from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from bench.tasks import TASKS  # noqa: E402
from relaypatch.canonical import digest  # noqa: E402

OUT = ROOT / "artifacts" / "W12" / "preregistration.json"


def main() -> int:
    task_list_sha = digest(TASKS)
    clusters = {}
    for task in TASKS:
        clusters.setdefault(task["cluster"], {"calibration": 0, "holdout": 0})
        clusters[task["cluster"]][task["split"]] += 1
    result = {
        "schema_version": "relaypatch.handoff/0.1",
        "experiment_id": "RP-W12-20261125",
        "generated_by": "artifacts/W12/make_preregistration.py",
        "checked_on": "2026-11-25",
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_sha": None,
        "git_note": ("no git repository covers this work; the frozen "
                     "reference is the task-list hash below, not a commit"),
        "task_list_sha256": task_list_sha,
        "tasks": len(TASKS),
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
            "relaypatch_bench": "W12 offline bench (no release version; "
                                "code frozen by task-list hash)",
            "scorer": "bench.compare.score_structured + "
                      "verification.StructuredVerifier (deterministic)",
            "model": None,
            "model_note": ("no live model in the offline run; model "
                           "version is frozen as 'none' and the live "
                           "arms are BLOCKED_EXTERNAL"),
        },
        "budget": {"live_provider_budget_usd": "0",
                   "max_single_request_usd": "0",
                   "note": "default live budget is 0; no spend authorized"},
        "seed": 20261125,
        "repeats_per_task": 3,
        "cache_strata": ["cold (repeat 1, empty cache)",
                         "hot (repeats 2-3, warmed cache)"],
        "non_inferiority_bound_pp": 2,
        "alpha_one_sided": "0.05",
        "power": "0.80",
        "formal_n_target": 1546,
        "formal_n_note": ("04 §6 planning figure for a 2pp non-inferiority "
                          "claim at paired disagreement ~0.10; the offline "
                          "exploration uses 28 tasks and cannot support "
                          "the formal claim"),
        "exclusion_rules": ("a run is excluded only if the harness itself "
                            "errors; excluded runs are listed with their "
                            "reason, never silently dropped"),
        "holdout_rule": ("no threshold, model, prompt, or selection is "
                         "tuned on the holdout split; a change after "
                         "seeing holdout results is a new experiment "
                         "version"),
        "primary_comparisons": ["B5_relaypatch vs B1_native_handoff",
                                "B2_native_cache vs B1_native_handoff",
                                "B3_rule_reference vs B1_native_handoff"],
        "verdict_rule": ("INCONCLUSIVE unless live quality and live cost "
                         "are both measured on the formal sample; "
                         "thresholds are never relaxed after the fact"),
        "model_calls_performed": 0,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
