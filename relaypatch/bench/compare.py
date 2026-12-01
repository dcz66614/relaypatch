"""Compare harness (04_EVALUATION_PROTOCOL.md §6-§9).

Runs every baseline over the frozen task set, randomizing the
condition order per task with a seeded RNG (§8), separating cold
(repeat 1) from hot (repeats 2-3) cache strata, and aggregating per
§7: total bytes/calls, successes on deterministic checks, harness
latency quantiles, and all attempts/repairs/fallbacks.

What this harness measures offline is transmission, not product
effect. Model quality is unmeasured (no live model runs), model cost
is unknown (bytes are never converted to tokens or dollars), and the
formal sample size (§6, ~1546 tasks for a 2pp non-inferiority claim)
is not reached (28 tasks, budget $0). The verdict is therefore
INCONCLUSIVE by design — the offline run exists to prove the harness,
freeze the tasks, and measure transmission, not to claim savings.
CPAO is undefined offline: there are no live-qualified results.

Run from the project directory:
    PYTHONPATH=relaypatch python -m bench.compare --seed 20261125 \\
        --repeats 3 --preregistration artifacts/W12/preregistration.json \\
        --output artifacts/W12/results/offline_run.json
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench.baselines.strategies import (  # noqa: E402
    CONDITIONS,
    NOT_RUN_CONDITIONS,
    UNKNOWN_COSTS,
    UNSUPPORTED_CONDITIONS,
    run_baseline,
)
from bench.control_ops import run_control_op  # noqa: E402
from bench.tasks import TASKS  # noqa: E402
from relaypatch.canonical import RelayError, canonical, digest  # noqa: E402

EXPERIMENT_ID = "RP-W12-20261125"
FORMAL_N_TARGET = 1546


def _quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(q * len(ordered))))
    return ordered[index]


def paired_bootstrap(differences: list[float], *, seed: int,
                     n: int = 10_000) -> dict[str, Any]:
    """Paired bootstrap over per-task differences (§8), tasks as the
    resampling unit. Returns the mean and the 95% interval. Offline the
    per-task values are deterministic, so the interval quantifies
    variation across the task mix — not model sampling noise, which
    does not exist here; that is what the interval means, and it is
    labelled as such in the results."""
    if not differences:
        raise RelayError("paired bootstrap needs at least one difference")
    rng = random.Random(seed)
    size = len(differences)
    means = []
    for _ in range(n):
        sample = [differences[rng.randrange(size)] for _ in range(size)]
        means.append(sum(sample) / size)
    means.sort()
    return {"mean": sum(differences) / size,
            "ci_low": means[int(0.025 * n)],
            "ci_high": means[min(n - 1, int(0.975 * n))],
            "resamples": n, "seed": seed}


def _material(transmitted: dict[str, Any]) -> dict[str, Any]:
    if isinstance(transmitted.get("object"), dict):
        return transmitted["object"]
    return transmitted


def _decimal(value: Any) -> Decimal | None:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


# Frozen-task template map (live2): the frozen 28 carry no "template"
# field, so score_structured resolves them here. S01 and S10 share
# tax_gross, exactly as their original branches did. New tasks carry
# task["template"] and never consult this map.
_FROZEN_TEMPLATE = {
    "S01_tax_gbp": "tax_gross",
    "S02_tax_usd_missing": "tax_missing",
    "S03_version_delta": "version_delta",
    "S04_unit_convert": "unit_convert",
    "S05_date_filter_tz": "date_filter_tz",
    "S06_error_location": "error_location",
    "S07_similar_ids": "similar_ids",
    "S08_negative_amount": "negative_amount",
    "S09_currency_mismatch": "currency_mismatch",
    "S10_chinese_invoice": "tax_gross",
    "S11_duplicate_rows": "duplicate_rows",
    "S12_empty_table": "empty_table",
}


def score_structured(task: dict[str, Any],
                     transmitted: dict[str, Any]) -> dict[str, Any]:
    """Score one structured task from the transmitted material only.
    Returns passed/computed/missing/mismatches; a missing field is a
    failure with its name, never a zero.

    Dispatch is by template: new tasks carry task["template"]; the
    frozen 28 carry no template field, so they are resolved through
    _FROZEN_TEMPLATE below. The branch bodies are the original
    per-task_id branches, unchanged — S01 and S10 share the tax_gross
    body, as they always did."""
    material = _material(transmitted)
    expected = task["expected"]
    template = task.get("template") or _FROZEN_TEMPLATE.get(task["task_id"])
    missing = [f for f in task["required_material"] if f not in material]
    computed: dict[str, Any] = {}
    if template == "tax_gross":
        if "net" in material and "tax_rate" in material:
            net, rate = _decimal(material["net"]), _decimal(material["tax_rate"])
            if net is not None and rate is not None:
                computed["gross"] = format(
                    (net * (Decimal(1) + rate)).quantize(Decimal("0.01")), "f")
    elif template == "tax_missing":
        computed["missing"] = [f for f in ("tax_rate",) if f not in material]
    elif template == "version_delta":
        def parts(v: str) -> list[int]:
            return [int(p) for p in str(v).split(".")]
        if "from" in material and "to" in material:
            a, b = parts(material["from"]), parts(material["to"])
            computed = {"major": b[0], "minor": b[1] - a[1]}
    elif template == "unit_convert":
        if "kg" in material:
            kg = _decimal(material["kg"])
            if kg is not None:
                computed["lb"] = format(
                    (kg * Decimal("2.20462")).quantize(Decimal("0.0001")), "f")
    elif template == "date_filter_tz":
        from datetime import datetime, timezone

        def parse(value: str) -> datetime:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))

        if all(k in material for k in ("deadline_a", "deadline_b", "cutoff")):
            cutoff = parse(material["cutoff"])
            included = [k for k in ("deadline_a", "deadline_b")
                        if parse(material[k]) < cutoff]
            computed["included"] = included
    elif template == "error_location":
        rate = material.get("tax_rate")
        computed["error_field"] = "tax_rate" if _decimal(rate) is None else None
    elif template == "similar_ids":
        if "id" in material:
            computed["id"] = material["id"]
    elif template == "negative_amount":
        if "amount" in material:
            computed["amount"] = material["amount"]
    elif template == "currency_mismatch":
        if "currency" in material and "expected_currency" in material:
            computed["mismatch"] = ["currency"] \
                if material["currency"] != material["expected_currency"] else []
    elif template == "duplicate_rows":
        if "row_id" in material and "duplicate_source" in material:
            computed["conflict"] = ["row_id"]
    elif template == "empty_table":
        if "rows" in material:
            computed = {"rows": len(material["rows"]), "cpao": "undefined"}
    elif template is not None:
        # A structured task with an unknown template fails closed
        # instead of silently scoring nothing. A non-structured task
        # (template None) keeps the old fall-through: no branch runs,
        # computed stays empty, and the expected keys mismatch below —
        # exactly the old behaviour for callers that scored one.
        raise RelayError("unknown structured template: " + str(template))
    mismatches = []
    for key, want in expected.items():
        if key == "missing":
            # The expected outcome IS a missing-field report: the
            # reported missing list must equal it exactly, not be empty.
            if sorted(missing) != sorted(want):
                mismatches.append({"field": "missing", "expected": want,
                                   "actual": missing})
            continue
        if key not in computed:
            mismatches.append({"field": key, "expected": want,
                               "actual": None})
        elif canonical(computed[key]) != canonical(want):
            mismatches.append({"field": key, "expected": want,
                               "actual": computed[key]})
    other_missing = [f for f in missing if f not in expected.get("missing", [])]
    passed = not other_missing and not mismatches
    return {"passed": passed, "computed": computed, "missing": missing,
            "mismatches": mismatches}


def run_comparison(tasks: list[dict[str, Any]], *, seed: int = 20261125,
                   repeats: int = 3,
                   preregistration_sha: str | None = None) -> dict[str, Any]:
    """Run all conditions over all tasks. Deterministic given the seed:
    the same seed reproduces the same condition orders and the same
    records byte for byte (latencies excepted)."""
    if repeats < 1:
        raise RelayError("repeats must be at least 1")
    rng = random.Random(seed)
    task_list_sha = digest(tasks)
    runs: list[dict[str, Any]] = []
    condition_orders: dict[str, list[str]] = {}
    control_outcomes: dict[str, dict[str, Any]] = {}
    for task in tasks:
        if task["control_op"] is not None:
            control_outcomes[task["task_id"]] = run_control_op(
                task["control_op"]["op"])
        order = list(CONDITIONS)
        rng.shuffle(order)
        condition_orders[task["task_id"]] = order
        caches: dict[str, dict[str, int]] = {c: {} for c in CONDITIONS}
        for repeat in range(1, repeats + 1):
            stratum = "cold" if repeat == 1 else "hot"
            for condition in order:
                start = time.perf_counter()
                record = run_baseline(condition, task, caches[condition])
                latency = time.perf_counter() - start
                record["stratum"] = stratum
                record["repeat"] = repeat
                record["harness_latency_seconds"] = round(latency, 6)
                if task["kind"] == "protocol":
                    control = control_outcomes[task["task_id"]]
                    record["control"] = control
                    record["task_passed"] = bool(
                        control["passed"]
                        and record["completeness"]["passed"])
                    record["score"] = {"control_passed": control["passed"],
                                       "missing": record["completeness"]["missing"]}
                else:
                    score = score_structured(task, _transmitted(record, task))
                    record["task_passed"] = bool(score["passed"])
                    record["score"] = score
                runs.append(record)
    aggregates = _aggregate(runs, tasks)
    paired = _paired_differences(runs, seed)
    return {"schema_version": "relaypatch.handoff/0.1",
            "experiment_id": EXPERIMENT_ID,
            "seed": seed, "repeats": repeats,
            "task_list_sha256": task_list_sha,
            "preregistration_sha256": preregistration_sha,
            "tasks": len(tasks),
            "conditions": list(CONDITIONS),
            "unsupported_conditions": list(UNSUPPORTED_CONDITIONS),
            "not_run_conditions": list(NOT_RUN_CONDITIONS),
            "condition_orders": condition_orders,
            "runs": runs,
            "aggregates": aggregates,
            "paired_bytes_vs_B1": paired,
            "cost": {"known_usd": "0",
                     "known_note": "no billable call was made offline",
                     "unknown": list(UNKNOWN_COSTS)},
            "cpao": "undefined",
            "cpao_note": ("no live-qualified results offline; qualified "
                          "results require a live quality verdict"),
            "verdict": "INCONCLUSIVE",
            "verdict_reasons": [
                "live_quality_unmeasured",
                "live_cost_unmeasured",
                "formal_n_not_reached",
                "live_budget_usd_0",
            ],
            "formal_n_target": FORMAL_N_TARGET,
            "model_calls_performed": 0}


def _transmitted(record: dict[str, Any],
                 task: dict[str, Any]) -> dict[str, Any]:
    """Rebuild the transmitted material from a run record for scoring.
    The record stores transmitted fields, not the full object."""
    transmitted: dict[str, Any] = {}
    for field in record["transmitted_fields"]:
        if field in task["object"]:
            transmitted[field] = task["object"][field]
    for key in ("objective", "budget", "deadline"):
        if key in record["transmitted_fields"]:
            transmitted[key] = {"objective": task["objective"],
                                "budget": {"amount": "300.00",
                                           "currency": "USD"},
                                "deadline": "2026-11-25T12:00:00Z"}[key]
    return transmitted


def _aggregate(runs: list[dict[str, Any]],
               tasks: list[dict[str, Any]]) -> dict[str, Any]:
    by_condition: dict[str, Any] = {}
    for condition in CONDITIONS:
        mine = [r for r in runs if r["condition"] == condition]
        latencies = [r["harness_latency_seconds"] for r in mine]
        by_condition[condition] = {
            "runs": len(mine),
            "bytes_sent_total": sum(r["bytes_sent"] for r in mine),
            "bytes_sent_mean": (sum(r["bytes_sent"] for r in mine) / len(mine)
                                if mine else None),
            "control_calls_total": sum(r["control_calls"] for r in mine),
            "model_calls_planned_total": sum(r["model_calls_planned"]
                                             for r in mine),
            "cache_hit_bytes_total": sum(r["cache_hit_bytes"] for r in mine),
            "tasks_passed": sum(1 for r in mine if r["task_passed"]),
            "tasks_total": len({r["task_id"] for r in mine}),
            "completeness_failures": sum(
                1 for r in mine if not r["completeness"]["passed"]),
            "failed_tasks": sorted({r["task_id"] for r in mine
                                    if not r["task_passed"]}),
            "attempts_total": sum(r["attempts"] for r in mine),
            "repairs_total": sum(r["repairs"] for r in mine),
            "fallbacks_total": sum(r["fallbacks"] for r in mine),
            "harness_latency_p50_seconds": _quantile(latencies, 0.5),
            "harness_latency_p95_seconds": _quantile(latencies, 0.95),
            "harness_latency_note": ("wall time of the offline harness "
                                     "itself, not model latency"),
            "cold_bytes_sent_total": sum(r["bytes_sent"] for r in mine
                                         if r["stratum"] == "cold"),
            "hot_bytes_sent_total": sum(r["bytes_sent"] for r in mine
                                        if r["stratum"] == "hot"),
        }
    splits: dict[str, Any] = {}
    for split in ("calibration", "holdout"):
        split_tasks = {t["task_id"] for t in tasks if t["split"] == split}
        splits[split] = {
            condition: {
                "tasks_passed": sum(1 for r in runs
                                    if r["condition"] == condition
                                    and r["task_id"] in split_tasks
                                    and r["task_passed"]),
                "tasks_total": len(split_tasks),
            } for condition in CONDITIONS
        }
    return {"by_condition": by_condition, "by_split": splits}


def _paired_differences(runs: list[dict[str, Any]],
                        seed: int) -> dict[str, Any]:
    """Per-task paired byte differences against B1 (the strong baseline
    of the §10 first round), cold stratum, repeat 1. The interval
    quantifies variation across the task mix, not sampling noise."""
    out: dict[str, Any] = {}
    base = {(r["task_id"]): r["bytes_sent"] for r in runs
            if r["condition"] == "B1_native_handoff"
            and r["stratum"] == "cold" and r["repeat"] == 1}
    for condition in CONDITIONS:
        if condition == "B1_native_handoff":
            continue
        diffs = []
        for r in runs:
            if r["condition"] == condition and r["stratum"] == "cold" \
                    and r["repeat"] == 1:
                diffs.append(r["bytes_sent"] - base[r["task_id"]])
        out[condition + "_minus_B1_bytes"] = paired_bootstrap(
            diffs, seed=seed)
        out[condition + "_minus_B1_bytes"]["tasks"] = len(diffs)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the W12 offline bench.")
    parser.add_argument("--seed", type=int, default=20261125)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--preregistration", type=str, default=None)
    parser.add_argument("--output", type=str, required=True)
    args = parser.parse_args(argv)
    preregistration_sha = None
    if args.preregistration:
        raw = Path(args.preregistration).read_bytes()
        preregistration_sha = digest(json.loads(raw))
    result = run_comparison(TASKS, seed=args.seed, repeats=args.repeats,
                            preregistration_sha=preregistration_sha)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    summary = {c: {"tasks_passed": a["tasks_passed"],
                   "bytes_sent_total": a["bytes_sent_total"],
                   "completeness_failures": a["completeness_failures"]}
               for c, a in result["aggregates"]["by_condition"].items()}
    print(json.dumps({"experiment_id": EXPERIMENT_ID,
                      "verdict": result["verdict"],
                      "runs": len(result["runs"]),
                      "aggregates": summary,
                      "output": str(out)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
