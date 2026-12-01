#!/usr/bin/env python3
"""Independent verification of the live3 aggregation (RP-W12-20261128-live3).

Deliberately NOT reusing make_live3_results.py: it re-reads the raw JSONL
and the two ledgers with separate code and recomputes the headline numbers
from scratch, then compares them with live3_run.json / live3_verdict.json.
Checks:
  - record counts, statuses, providers, experiment ids, carried count
  - per-condition pass counts/rates
  - per-task pass fractions -> the three primary observed differences
  - paired disagreement counts + Wilson upper bound -> formal N (04 §6)
  - every (task, condition) has >= 1 scored run
  - failure breakdown (harness / transport / parse)
  - reconciled total cost (JSONL priced + first-attempt costs of
    re-attempted jobs, joined by reservation_id against both ledgers)
  - normal-approximation one-sided 95% lower bounds as a sanity check on
    the bootstrap bounds (independent method, same task-as-unit pairing)
No network, no spend, no model calls. Read-only on the inputs.
"""
import json
import math
import sqlite3
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W12 = ROOT / "artifacts" / "W12"
RESULTS = W12 / "results"
JSONL = RESULTS / "live3_runs.jsonl"
RUN_JSON = RESULTS / "live3_run.json"
VERDICT_JSON = RESULTS / "live3_verdict.json"
TASKS_FILE = W12 / "live2_tasks.json"

CONDITIONS = ("B0_single_agent", "B1_native_handoff", "B2_native_cache",
              "B3_rule_reference", "B5_relaypatch", "naive_full_history")
PRIMARY = (("B5_relaypatch", "B1_native_handoff"),
           ("B2_native_cache", "B1_native_handoff"),
           ("B3_rule_reference", "B1_native_handoff"))
Z = 1.645


def wilson_upper(k, n, z=Z):
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre + spread) / denom


def main():
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    task_ids = [t["task_id"] for t in tasks]
    assert len(task_ids) == 6805
    agg = json.loads(RUN_JSON.read_text(encoding="utf-8"))
    verdict = json.loads(VERDICT_JSON.read_text(encoding="utf-8"))

    n = 0
    statuses = Counter()
    providers = Counter()
    expids = Counter()
    carried = 0
    by_cond = {c: [0, 0] for c in CONDITIONS}  # [passes, runs]
    per_task = {t: {c: [0, 0] for c in CONDITIONS} for t in task_ids}
    reasons = Counter()
    priced_by_rid = {}
    carried_rids = set()
    seen_keys = set()
    dup = 0
    expected_keys = {f"{p}|{t}|{c}|{r}" for p in ("openai", "deepseek")
                     for t in task_ids for c in CONDITIONS for r in (1, 2, 3)}
    for line in open(JSONL, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        n += 1
        if r["key"] in seen_keys:
            dup += 1
        seen_keys.add(r["key"])
        statuses[r.get("status")] += 1
        providers[r.get("provider")] += 1
        expids[r.get("experiment_id")] += 1
        if (r.get("provenance") or {}).get("carried_from") == "live2":
            carried += 1
        c = r["condition"]
        by_cond[c][1] += 1
        per_task[r["task_id"]][c][1] += 1
        if r.get("task_passed"):
            by_cond[c][0] += 1
            per_task[r["task_id"]][c][0] += 1
        reasons[r.get("reason") or "(completed)"] += 1
        for a in r.get("attempts", []):
            if a.get("reservation_id"):
                if (r.get("provenance") or {}).get("carried_from") == "live2":
                    carried_rids.add(a["reservation_id"])
                if a.get("priced_usd") is not None:
                    priced_by_rid[a["reservation_id"]] = Decimal(a["priced_usd"])
    missing = expected_keys - seen_keys
    extra = seen_keys - expected_keys

    # per-task fractions -> observed differences + normal-approx lower bounds
    diffs = {}
    for opt, base in PRIMARY:
        ds = []
        for t in task_ids:
            po, ro = per_task[t][opt]
            pb, rb = per_task[t][base]
            ds.append(po / ro - pb / rb)
        mean = sum(ds) / len(ds)
        var = sum((d - mean) ** 2 for d in ds) / (len(ds) - 1)
        se = math.sqrt(var / len(ds))
        disag = sum(1 for d in ds if d != 0)
        d_rate = disag / len(ds)
        w_up = wilson_upper(disag, len(ds))
        formal_n = math.ceil(d_rate * (1.645 + 0.842) ** 2 / 0.02 ** 2)
        formal_n_cons = math.ceil(w_up * (1.645 + 0.842) ** 2 / 0.02 ** 2)
        diffs[f"{opt}_vs_{base}"] = {
            "observed_pp": mean * 100,
            "normal_lower_pp": (mean - Z * se) * 100,
            "disagreements": disag,
            "formal_n_observed": formal_n,
            "formal_n_conservative": formal_n_cons,
        }
    unmeasured = [f"{t}:{c}" for t in task_ids for c in CONDITIONS
                  if per_task[t][c][1] == 0]

    # reconciled total: join priced rids against both ledgers
    def settlements(db):
        out = {}
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        for entry_id, payload in con.execute(
                "SELECT entry_id, payload FROM costs WHERE entry_id LIKE '%:settlement'"):
            body = json.loads(payload)
            if body.get("value") is not None:
                out[entry_id[:-len(":settlement")]] = Decimal(body["value"])
        con.close()
        return out
    l3 = settlements(W12 / "live3_costs.sqlite3")
    l2 = settlements(W12 / "live2_costs.sqlite3")
    diff_sum_l = Decimal("0")
    diff_n = 0
    orphan_sum = Decimal("0")
    orphan_n = 0
    no_settle = []
    for rid, jv in priced_by_rid.items():
        lv = l3.get(rid, l2.get(rid))
        if lv is None:
            no_settle.append(rid)
        elif lv != jv:
            diff_n += 1
            diff_sum_l += lv
    for rid, lv in l3.items():
        if rid not in priced_by_rid:
            orphan_n += 1
            orphan_sum += lv
    for rid, lv in l2.items():
        if rid in carried_rids and rid not in priced_by_rid:
            orphan_n += 1
            orphan_sum += lv
    jsonl_total = sum(priced_by_rid.values())
    reconciled = jsonl_total + diff_sum_l + orphan_sum

    # compare with the aggregator
    out = {"records": n, "statuses": dict(statuses), "providers": dict(providers),
           "experiment_ids": dict(expids), "carried": carried,
           "duplicates": dup, "missing_keys": len(missing), "extra_keys": len(extra),
           "unmeasured_cells": len(unmeasured),
           "by_condition": {c: {"passes": p, "runs": r, "rate": p / r}
                            for c, (p, r) in by_cond.items()},
           "comparisons": diffs,
           "failure_reasons_top": reasons.most_common(5),
           "harness_errors": sum(v for k, v in reasons.items() if k.startswith("harness_error")),
           "transport_errors": sum(v for k, v in reasons.items() if k.startswith("transport_error")),
           "parse_errors": sum(v for k, v in reasons.items() if k.startswith("structured_parse_error")),
           "jsonl_priced_total": str(jsonl_total),
           "reconciled_total": str(reconciled),
           "diff_rids": diff_n, "orphan_rids": orphan_n,
           "priced_without_settlement": no_settle}
    print(json.dumps(out, indent=1, ensure_ascii=False, default=str))

    checks = []
    def chk(name, cond):
        checks.append((name, bool(cond)))
        print(("PASS " if cond else "FAIL ") + name)
    chk("records == 244980", n == 244980)
    chk("completed == 244555", statuses["completed"] == 244555)
    chk("failed == 425", statuses["failed"] == 425)
    chk("openai == deepseek == 122490", providers["openai"] == 122490 and providers["deepseek"] == 122490)
    chk("carried == 48876", carried == 48876)
    chk("no duplicates/missing/extra", dup == 0 and not missing and not extra)
    chk("no unmeasured cells", not unmeasured)
    for c in CONDITIONS:
        a = agg["by_condition"][c]
        chk(f"by_condition {c} passes match", by_cond[c][0] == a["passed"] and by_cond[c][1] == a["runs"])
    for k, d in diffs.items():
        av = verdict["primary_comparisons"][k]
        chk(f"{k} observed diff matches (within 0.01pp)",
            abs(d["observed_pp"] - av["observed_mean_difference_pp"]) < 0.01)
        chk(f"{k} normal lower bound > -2pp", d["normal_lower_pp"] > -2.0)
        chk(f"{k} bootstrap lower bound > -2pp",
            av["bootstrap_one_sided_95_lower_bound_pp"] > -2.0)
    chk("formal N conservative <= 6805",
        max(d["formal_n_conservative"] for d in diffs.values()) <= 6805)
    chk("formal N conservative matches aggregator",
        max(d["formal_n_conservative"] for d in diffs.values())
        == verdict["formal_n_required_conservative"])
    chk("harness errors == 263", out["harness_errors"] == 263)
    chk("transport errors == 147", out["transport_errors"] == 147)
    chk("parse errors == 15", out["parse_errors"] == 15)
    chk("reconciled total matches aggregator",
        str(reconciled) == agg["totals"]["reconciled_total_cost_usd"])
    chk("diff+orphan rids == 300", diff_n + orphan_n == 300)
    chk("no priced rid without settlement", not no_settle)
    chk("verdict == PASS", verdict["verdict"] == "PASS")
    failed = [name for name, ok in checks if not ok]
    print(f"\n{len(checks) - len(failed)}/{len(checks)} independent checks passed")
    if failed:
        print("FAILED:", failed)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
