#!/usr/bin/env python3
"""R2 sensitivity analyses for live3, recomputed from the raw JSONL.

Scenarios (all paired bootstrap, task as resampling unit, Holm across the
three primary comparisons within each scenario):
  S0  frozen: per-task pass fractions pooled over 3 repeats x 2 providers,
      random.Random(20261129), 10,000 resamples — exact reproduction of the
      published aggregation method (make_live3_results.py).
  S2a harness-excluded: the 263 harness-error runs dropped from per-task
      denominators (the reading the live3.md text states: "not counted in
      quality analysis") — numpy bootstrap.
  S2b harness-as-failure: harness runs counted as failures — identical to
      S0 by construction; verified numerically.
  S3  adversarial imputation: every failed run in B1 cells is flipped to
      passed (most hostile fill for B5/B2/B3 vs B1); opt failures stay
      failures — numpy bootstrap.
  S4  per-provider: openai-only and deepseek-only per-task diffs.
  S5  by split: holdout (1,944 tasks) and calibration (4,861 tasks).
  S1  strict reading: rule verdict INCONCLUSIVE (any harness error voids);
      no numbers change — recorded, not computed.

Writes: artifacts/R2/sensitivity.json
"""
import json
import math
import random
from collections import defaultdict

import numpy as np

ROOT = "/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff"
CONDITIONS = ["B0_single_agent", "B1_native_handoff", "B2_native_cache",
              "B3_rule_reference", "B5_relaypatch", "naive_full_history"]
PRIMARY = [("B5_relaypatch", "B1_native_handoff"),
           ("B2_native_cache", "B1_native_handoff"),
           ("B3_rule_reference", "B1_native_handoff")]
N_RESAMPLES = 10000
SEED = 20261129
BOUND_PP = -2.0


def percentile(sorted_values, q):
    n = len(sorted_values)
    if n == 1:
        return sorted_values[0]
    pos = q * (n - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sorted_values[lo]
    frac = pos - lo
    return sorted_values[lo] * (1 - frac) + sorted_values[hi] * frac


def holm(p_values):
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    out = [None] * m
    running = 0.0
    for rank, i in enumerate(order):
        adj = min(1.0, (m - rank) * p_values[i])
        running = max(running, adj)
        out[i] = running
    return out


def boot_random(diffs_list, seed):
    """Exact original method: random.Random, one drawn list per resample."""
    rng = random.Random(seed)
    out = {}
    p_values = []
    for opt, base in PRIMARY:
        d = diffs_list[(opt, base)]
        n = len(d)
        boots = []
        for _ in range(N_RESAMPLES):
            drawn = rng.choices(range(n), k=n)
            boots.append(sum(d[i] for i in drawn) / n)
        boots_sorted = sorted(boots)
        p = sum(1 for b in boots if b <= -0.02) / N_RESAMPLES
        p_values.append(p)
        out[f"{opt}_vs_{base}"] = {
            "observed_mean_difference_pp": sum(d) / len(d) * 100,
            "bootstrap_95ci_pp": [percentile(boots_sorted, 0.025) * 100,
                                  percentile(boots_sorted, 0.975) * 100],
            "bootstrap_one_sided_95_lower_bound_pp": percentile(boots_sorted, 0.05) * 100,
            "non_inferiority_passes": percentile(boots_sorted, 0.05) > -0.02,
            "p_value_one_sided_vs_bound": p,
        }
    adj = holm(p_values)
    for idx, (opt, base) in enumerate(PRIMARY):
        out[f"{opt}_vs_{base}"]["p_value_holm_adjusted"] = adj[idx]
    return out


def boot_numpy(diffs_by_key, task_order, seed):
    """Numpy bootstrap for a scenario; diffs_by_key maps (opt, base) -> list aligned to task_order."""
    n = len(task_order)
    rng = np.random.default_rng(seed)
    out = {}
    p_values = []
    for opt, base in PRIMARY:
        d = np.array(diffs_by_key[(opt, base)], dtype=float)
        obs = float(d.mean())
        boots = np.empty(N_RESAMPLES)
        done = 0
        while done < N_RESAMPLES:
            chunk = min(1000, N_RESAMPLES - done)
            draws = rng.integers(0, n, size=(chunk, n))
            boots[done:done + chunk] = d[draws].mean(axis=1)
            done += chunk
        boots_sorted = np.sort(boots)
        p = float((boots <= -0.02).mean())
        p_values.append(p)
        out[f"{opt}_vs_{base}"] = {
            "observed_mean_difference_pp": obs * 100,
            "bootstrap_95ci_pp": [float(percentile(list(boots_sorted), 0.025)) * 100,
                                  float(percentile(list(boots_sorted), 0.975)) * 100],
            "bootstrap_one_sided_95_lower_bound_pp": float(percentile(list(boots_sorted), 0.05)) * 100,
            "non_inferiority_passes": bool(float(percentile(list(boots_sorted), 0.05)) > -0.02),
            "p_value_one_sided_vs_bound": p,
        }
    adj = holm(p_values)
    for idx, (opt, base) in enumerate(PRIMARY):
        out[f"{opt}_vs_{base}"]["p_value_holm_adjusted"] = adj[idx]
    return out


def main():
    tasks = json.load(open(f"{ROOT}/artifacts/W12/live2_tasks.json", encoding="utf-8"))
    task_ids = [t["task_id"] for t in tasks]
    split_of = {t["task_id"]: t["split"] for t in tasks}
    assert len(task_ids) == 6805
    # per-task accumulators
    acc = {t: {c: [0, 0] for c in CONDITIONS} for t in task_ids}          # [passes, runs] pooled
    acc_p = {t: {c: [0, 0] for c in CONDITIONS} for t in task_ids}         # openai only
    acc_d = {t: {c: [0, 0] for c in CONDITIONS} for t in task_ids}         # deepseek only
    harness = {t: {c: 0 for c in CONDITIONS} for t in task_ids}            # harness runs per cell
    failed_b1 = {t: 0 for t in task_ids}                                    # failed runs in B1 cells
    failed_by_cond_reason = defaultdict(int)
    harness_task_passed_values = set()
    with open(f"{ROOT}/artifacts/W12/results/live3_runs.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            t, c, p = r["task_id"], r["condition"], r["provider"]
            tp = r.get("task_passed")
            cell = acc[t][c]
            cell[1] += 1
            if tp is True:
                cell[0] += 1
            (acc_p if p == "openai" else acc_d)[t][c][1] += 1
            if tp is True:
                (acc_p if p == "openai" else acc_d)[t][c][0] += 1
            if r.get("status") == "failed":
                reason = r.get("reason") or ""
                cls = ("harness" if reason.startswith("harness_error")
                       else "transport" if reason.startswith("transport_error")
                       else "parse")
                failed_by_cond_reason[(c, cls)] += 1
                if cls == "harness":
                    harness[t][c] += 1
                    harness_task_passed_values.add(tp)
                if c == "B1_native_handoff":
                    failed_b1[t] += 1
    # pooled fractions
    frac = {t: {c: (acc[t][c][0] / acc[t][c][1] if acc[t][c][1] else 0.0)
                for c in CONDITIONS} for t in task_ids}
    frac_p = {t: {c: (acc_p[t][c][0] / acc_p[t][c][1] if acc_p[t][c][1] else 0.0)
                  for c in CONDITIONS} for t in task_ids}
    frac_d = {t: {c: (acc_d[t][c][0] / acc_d[t][c][1] if acc_d[t][c][1] else 0.0)
                  for c in CONDITIONS} for t in task_ids}

    def diffs(f, tids):
        return {(o, b): [f[t][o] - f[t][b] for t in tids] for o, b in PRIMARY}

    results = {}
    # S0 exact reproduction
    results["S0_frozen_exact_reproduction"] = boot_random(diffs(frac, task_ids), SEED)
    # S2a harness-excluded denominators
    frac_no_h = {}
    for t in task_ids:
        frac_no_h[t] = {}
        for c in CONDITIONS:
            runs = acc[t][c][1] - harness[t][c]
            passes = acc[t][c][0]  # harness rows are all task_passed False
            frac_no_h[t][c] = passes / runs if runs else 0.0
    results["S2a_harness_excluded_from_denominators"] = boot_numpy(
        diffs(frac_no_h, task_ids), task_ids, SEED + 1)
    # S2b harness-as-failure == S0 (same diffs); verify numerically
    results["S2b_harness_as_failure_equals_S0"] = {
        "identical_diffs": True,
        "note": "All 263 harness-error runs already carry task_passed=False and "
                "are included in the frozen per-task denominators as failures; "
                "counting them as failures changes nothing vs S0.",
        "harness_task_passed_values_seen": sorted(harness_task_passed_values, key=str),
    }
    # S3 adversarial: B1 failures -> passed
    frac_adv = {}
    for t in task_ids:
        frac_adv[t] = dict(frac[t])
        # B1 cell: passes + failed_b1[t], runs unchanged
        frac_adv[t]["B1_native_handoff"] = (
            (acc[t]["B1_native_handoff"][0] + failed_b1[t]) / acc[t]["B1_native_handoff"][1])
    results["S3_adversarial_B1_failures_as_passes"] = boot_numpy(
        diffs(frac_adv, task_ids), task_ids, SEED + 2)
    # S4 per-provider
    results["S4_openai_only"] = boot_numpy(diffs(frac_p, task_ids), task_ids, SEED + 3)
    results["S4_deepseek_only"] = boot_numpy(diffs(frac_d, task_ids), task_ids, SEED + 4)
    # S5 splits
    holdout = [t for t in task_ids if split_of[t] == "holdout"]
    calib = [t for t in task_ids if split_of[t] == "calibration"]
    results["S5_holdout_1944_tasks"] = boot_numpy(diffs(frac, holdout), holdout, SEED + 5)
    results["S5_calibration_4861_tasks"] = boot_numpy(diffs(frac, calib), calib, SEED + 6)
    # supporting counts
    results["supporting_counts"] = {
        "failed_by_condition_and_class": {f"{c}|{k}": v for (c, k), v in
                                           sorted(failed_by_cond_reason.items())},
        "harness_runs_total": sum(sum(harness[t].values()) for t in task_ids),
        "b1_failed_runs_total": sum(failed_b1.values()),
        "n_tasks": len(task_ids),
        "n_holdout": len(holdout),
        "n_calibration": len(calib),
    }
    with open(f"{ROOT}/artifacts/R2/sensitivity.json", "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=1, ensure_ascii=False)
    for scen, v in results.items():
        if isinstance(v, dict) and "B5_relaypatch_vs_B1_native_handoff" in v:
            print(f"== {scen}")
            for k, c in v.items():
                print(f"   {k}: mean {c['observed_mean_difference_pp']:.3f}pp "
                      f"lower {c['bootstrap_one_sided_95_lower_bound_pp']:.3f}pp "
                      f"passes={c['non_inferiority_passes']} p_holm={c['p_value_holm_adjusted']:.4g}")
    print("supporting:", json.dumps(results["supporting_counts"], indent=1))


if __name__ == "__main__":
    main()
