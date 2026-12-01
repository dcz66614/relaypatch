"""Validate the live2 task list (RP-W12-20261128-live2), pure offline.

Loads artifacts/W12/live2_tasks.json and checks, in order:

1. Structure: 6,805 tasks; ids unique; the first 28 are byte-identical
   to the frozen TASKS (task-list hash sha256:08518282b2609... still
   intact); clusters 3,889 protocol / 2,916 structured; splits
   protocol holdout 972 / calibration 2,917, structured holdout 972 /
   calibration 1,944 (totals holdout 1,944 / calibration 4,861);
   every task canonical()-clean; every new task carries "template".
2. Extra-material mix: protocol new 484/3,873 (12.50%), structured
   new 1,936/2,904 (66.67%), overall 2,430/6,805 (35.71%); every
   extra field is present in the task object.
3. Dedup: canonical digest of (cluster, template, object,
   required_fields, required_material, expected) unique over all
   6,805 tasks.
4. Offline harness: run_baseline over all six conditions for every
   task (40,830 runs, in memory; only aggregates + failure lists are
   kept). task_passed is computed exactly as bench.compare
   .run_comparison does: protocol = shared control op (each of the
   16 ops run once and cached — ops take no parameters, so the
   outcome is the same for every task using that op) AND
   completeness; structured = score_structured on the transmitted
   material. Required: B0 and naive pass all 6,805 tasks (generator
   truth agrees with the scorer); B1 deterministic failures are
   2,430 tasks (35.71%), exactly the extra-material tasks.

No model calls, no network, no spend. Writes
artifacts/W12/live2_validation.json (aggregates + failure lists) and
is the evidence behind artifacts/W12/live2_tasks_validation.md.

Run from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W12/validate_live2_tasks.py
"""
from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from bench.baselines.strategies import CONDITIONS, run_baseline  # noqa: E402
from bench.compare import _FROZEN_TEMPLATE, _transmitted, score_structured  # noqa: E402
from bench.control_ops import OPS, run_control_op  # noqa: E402
from bench.tasks import TASKS  # noqa: E402
from relaypatch.canonical import canonical, digest  # noqa: E402

LIVE2 = ROOT / "artifacts" / "W12" / "live2_tasks.json"
OUT_JSON = ROOT / "artifacts" / "W12" / "live2_validation.json"


def _effective_template(task: dict) -> str | None:
    """See generate_live2_tasks._effective_template: the frozen
    protocol tasks differ only in their control op, so the op name
    is their template for dedup purposes."""
    if task.get("template"):
        return task["template"]
    if task.get("control_op"):
        return task["control_op"]["op"]
    return _FROZEN_TEMPLATE.get(task["task_id"])


def _digest_key(task: dict) -> str:
    return digest({
        "cluster": task["cluster"],
        "template": _effective_template(task),
        "object": task["object"],
        "required_fields": task["required_fields"],
        "required_material": task["required_material"],
        "expected": task["expected"],
    })


def main() -> int:
    t0 = time.time()
    tasks = json.loads(LIVE2.read_text(encoding="utf-8"))
    checks: dict[str, object] = {}
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks[name] = {"passed": ok, "detail": detail}
        if not ok:
            failures.append(name + ": " + detail)

    # 1. Structure ------------------------------------------------------
    check("total_6805", len(tasks) == 6805, f"got {len(tasks)}")
    check("ids_unique", len({t["task_id"] for t in tasks}) == len(tasks))
    frozen = json.loads(json.dumps(TASKS, ensure_ascii=False))
    check("frozen_28_verbatim", tasks[:28] == frozen,
          "first 28 tasks differ from bench.tasks.TASKS")
    check("frozen_hash_intact",
          digest(TASKS) == "sha256:08518282b2609645a61a92c3e77c7524835bad70be050ee5978f49b426ff6bb6",
          digest(TASKS))
    clusters = Counter(t["cluster"] for t in tasks)
    check("clusters", clusters == {"protocol": 3889, "structured": 2916},
          str(dict(clusters)))
    splits = Counter((t["cluster"], t["split"]) for t in tasks)
    check("splits", splits == {("protocol", "calibration"): 2917,
                               ("protocol", "holdout"): 972,
                               ("structured", "calibration"): 1944,
                               ("structured", "holdout"): 972},
          str(dict(splits)))
    check("new_tasks_have_template",
          all("template" in t for t in tasks[28:]))
    check("frozen_tasks_have_no_template",
          all("template" not in t for t in tasks[:28]))
    for task in tasks:
        canonical(task)
    check("all_tasks_canonical", True, "canonical() accepted every task")

    # 2. Extra-material mix ----------------------------------------------
    def extra(task: dict) -> bool:
        return len(task["required_material"]) > len(task["required_fields"])

    new_proto = tasks[28:28 + 3873]
    new_struct = tasks[28 + 3873:]
    extra_proto = sum(extra(t) for t in new_proto)
    extra_struct = sum(extra(t) for t in new_struct)
    extra_all = sum(extra(t) for t in tasks)
    check("extra_protocol_new", extra_proto == 484,
          f"{extra_proto}/3873 = {extra_proto / 3873:.2%}")
    check("extra_structured_new", extra_struct == 1936,
          f"{extra_struct}/2904 = {extra_struct / 2904:.2%}")
    check("extra_overall", extra_all == 2430,
          f"{extra_all}/6805 = {extra_all / 6805:.2%}")
    missing_extra = [t["task_id"] for t in tasks
                     if any(f not in t["object"]
                            for f in t["required_material"]
                            if f not in t["required_fields"])]
    check("extra_fields_exist_in_object", not missing_extra,
          str(missing_extra[:5]))

    # 3. Dedup ------------------------------------------------------------
    keys = [_digest_key(t) for t in tasks]
    check("canonical_digests_unique", len(set(keys)) == len(keys),
          f"{len(keys) - len(set(keys))} duplicates")

    # 4. Control ops (each run once; ops take no parameters) -------------
    control: dict[str, dict] = {}
    for name in sorted(OPS):
        control[name] = run_control_op(name)
    check("all_16_control_ops_pass",
          len(OPS) == 16 and all(c["passed"] for c in control.values()),
          str({k: v["passed"] for k, v in control.items()
               if not v["passed"]}))

    # 5. Offline harness over all tasks x conditions ----------------------
    per_condition: dict[str, dict] = {}
    for condition in CONDITIONS:
        per_condition[condition] = {"passed": 0, "failed": [],
                                    "completeness_failures": 0}
    for task in tasks:
        op = task["control_op"]["op"] if task["control_op"] else None
        for condition in CONDITIONS:
            record = run_baseline(condition, task, {})
            if task["kind"] == "protocol":
                passed = bool(control[op]["passed"]
                              and record["completeness"]["passed"])
            else:
                score = score_structured(task, _transmitted(record, task))
                passed = bool(score["passed"])
            slot = per_condition[condition]
            if passed:
                slot["passed"] += 1
            else:
                slot["failed"].append(task["task_id"])
            if not record["completeness"]["passed"]:
                slot["completeness_failures"] += 1

    b1_failed = set(per_condition["B1_native_handoff"]["failed"])
    extra_tasks = {t["task_id"] for t in tasks if extra(t)}
    check("b0_passes_all",
          per_condition["B0_single_agent"]["passed"] == 6805,
          f"{per_condition['B0_single_agent']['passed']}/6805")
    check("naive_passes_all",
          per_condition["naive_full_history"]["passed"] == 6805,
          f"{per_condition['naive_full_history']['passed']}/6805")
    check("b1_fails_exactly_extra_tasks", b1_failed == extra_tasks,
          f"B1 failed {len(b1_failed)} tasks, extra-material tasks "
          f"{len(extra_tasks)}, symmetric difference "
          f"{len(b1_failed ^ extra_tasks)}")
    check("b1_failure_rate_35_to_36_pct",
          0.35 <= len(b1_failed) / 6805 <= 0.36,
          f"{len(b1_failed)}/6805 = {len(b1_failed) / 6805:.2%}")

    elapsed = round(time.time() - t0, 1)
    report = {
        "experiment_id": "RP-W12-20261128-live2",
        "tasks": len(tasks),
        "checks": checks,
        "all_checks_passed": not failures,
        "failed_checks": failures,
        "control_ops": {k: v["passed"] for k, v in control.items()},
        "extra_material": {
            "protocol_new": f"{extra_proto}/3873",
            "structured_new": f"{extra_struct}/2904",
            "overall": f"{extra_all}/6805",
        },
        "per_condition": {
            condition: {
                "passed": slot["passed"],
                "failed_count": len(slot["failed"]),
                "failed_tasks": slot["failed"],
                "completeness_failures": slot["completeness_failures"],
            } for condition, slot in per_condition.items()
        },
        "harness_runs": len(tasks) * len(CONDITIONS),
        "elapsed_seconds": elapsed,
        "model_calls_performed": 0,
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2)
                        + "\n", encoding="utf-8")
    print(json.dumps({
        "all_checks_passed": report["all_checks_passed"],
        "failed_checks": failures,
        "per_condition_passed": {c: s["passed"]
                                 for c, s in per_condition.items()},
        "b1_failed": len(b1_failed),
        "elapsed_seconds": elapsed,
        "output": str(OUT_JSON),
    }, ensure_ascii=False, indent=2))
    return 0 if report["all_checks_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
