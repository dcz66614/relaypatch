#!/usr/bin/env python3
"""RelayPatch R3 worker 5 — stratified recompute (offline, zero model calls).

Recomputes, from the raw live3 records only, the stratified B5-vs-B1
comparison on the B1-material-complete subset and its complement, plus
the B2-cache decomposition and the B1/B2/B3 deterministic-failure check.

Inputs (read-only):
  artifacts/W12/results/live3_runs.jsonl   (244,980 records)
  artifacts/W12/live2_tasks.json          (6,805 task definitions)
  artifacts/W12/results/live3_verdict.json (sanity cross-check only)

Method (mirrors artifacts/W12/make_live3_results.py, re-implemented):
  * Unit of analysis is the TASK (04 §6/§8). Per (task, condition) the
    pass fraction = passes / runs over its 6 runs (3 repeats x 2
    providers). The headline difference is the MEAN over tasks of the
    per-task pass-fraction difference (B5 minus B1), in pp.
  * Paired bootstrap: 10,000 resamples, seed 20261129, tasks as the
    resampling unit, one index list per resample (random.choices);
    95% CI = linear-interpolation percentiles 2.5/97.5; one-sided 95%
    lower bound = 5th percentile. A normal-approximation CI on the
    per-task differences is reported alongside as a cross-check.
  * Harness-error / transport-failed / parse-failed runs are counted
    exactly as the frozen aggregator counts them: they carry
    task_passed=False and stay in the denominator (R2 S2b established
    this is already the frozen behaviour; live3.md's "excluded"
    wording is inaccurate).

Subset definitions (see required_material.md §2 for the full rationale):
  * R1 DESIGN (primary): a task is B1-material-complete iff
    required_material ⊆ required_fields, i.e. every B1 record for
    that task has offline_completeness.missing == []. Deterministic;
    verified identical across all 6 B1 runs of every task.
  * R2 OUTCOME (sensitivity): a task has NO B1 missing-field failure
    iff none of its 6 B1 runs shows a missing material field in the
    score: structured tasks -> score.structured.missing non-empty;
    protocol tasks -> score.verifier.missing non-empty (the verifier's
    expected set IS the required material for protocol tasks).
  * R3 CLASSIFY (sensitivity): classify_failure() (the frozen
    aggregator's rule, replicated here) contains structured_missing
    or verifier_missing in any B1 run. NOTE: for structured tasks
    verifier.missing also fires when a COMPUTED expected key (e.g.
    gross) is omitted from the answer, so R3 over-counts material
    incompleteness on structured tasks; it is reported only to show
    the boundary.

Outputs: artifacts/R3/stratified_recompute.json (+ stdout summary).
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "artifacts" / "W12" / "results" / "live3_runs.jsonl"
TASKS = ROOT / "artifacts" / "W12" / "live2_tasks.json"
VERDICT = ROOT / "artifacts" / "W12" / "results" / "live3_verdict.json"
OUT = ROOT / "artifacts" / "R3" / "stratified_recompute.json"

CONDITIONS = ("B0_single_agent", "B1_native_handoff", "B2_native_cache",
              "B3_rule_reference", "B5_relaypatch", "naive_full_history")
BOOTSTRAP_REAMPLES = 10_000
BOOTSTRAP_SEED = 20261129


def percentile(sorted_values, q):
    """Linear-interpolation percentile (same as make_live3_results)."""
    if not sorted_values:
        return None
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = q * (len(sorted_values) - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return sorted_values[lo]
    frac = pos - lo
    return sorted_values[lo] * (1 - frac) + sorted_values[hi] * frac


def classify_failure(record):
    """Replica of make_live3_results.classify_failure."""
    score = record.get("score") or {}
    if score.get("error"):
        return "scorer_error:" + str(score["error"])[:80]
    control = record.get("control")
    if control is not None and not control.get("passed"):
        return "control_op_failed"
    reasons = []
    structured = score.get("structured") or {}
    verifier = score.get("verifier") or {}
    if structured.get("missing"):
        reasons.append("structured_missing")
    if structured.get("mismatches"):
        reasons.append("structured_mismatch")
    if verifier.get("missing"):
        reasons.append("verifier_missing")
    if verifier.get("mismatches"):
        reasons.append("verifier_mismatch")
    if score.get("control_passed") is False:
        reasons.append("control_failed")
    return "+".join(reasons) if reasons else "score_failed_unspecified"


def paired_comparison(task_ids, frac, opt, base, label):
    """Per-task-mean difference + paired bootstrap + normal approx."""
    diffs = [frac[t][opt] - frac[t][base] for t in task_ids]
    n = len(diffs)
    obs = sum(diffs) / n
    mean = obs
    var = sum((d - mean) ** 2 for d in diffs) / (n - 1) if n > 1 else 0.0
    se = math.sqrt(var / n)
    rng = random.Random(BOOTSTRAP_SEED)
    boot = []
    for _ in range(BOOTSTRAP_REAMPLES):
        drawn = rng.choices(range(n), k=n)
        boot.append(sum(diffs[i] for i in drawn) / n)
    boot_sorted = sorted(boot)
    disagreements = sum(1 for d in diffs if d != 0)
    return {
        "label": label,
        "comparison": f"{opt}_minus_{base}",
        "n_tasks": n,
        "observed_mean_difference_pp": obs * 100,
        "bootstrap_95ci_pp": [percentile(boot_sorted, 0.025) * 100,
                              percentile(boot_sorted, 0.975) * 100],
        "bootstrap_one_sided_95_lower_bound_pp":
            percentile(boot_sorted, 0.05) * 100,
        "bootstrap_resamples": BOOTSTRAP_REAMPLES,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "normal_approx_95ci_pp": [(obs - 1.96 * se) * 100,
                                  (obs + 1.96 * se) * 100],
        "per_task_diff_sd_pp": math.sqrt(var) * 100,
        "paired_disagreement_tasks": disagreements,
        "paired_disagreement_rate": disagreements / n if n else None,
    }


def main() -> int:
    tasks = json.loads(TASKS.read_text(encoding="utf-8"))
    by_id = {t["task_id"]: t for t in tasks}
    assert len(tasks) == 6805 and len(by_id) == 6805

    # ---- design classification (R1) -------------------------------------
    design_extra = {}   # tid -> sorted extra fields (material - fields)
    for t in tasks:
        extra = sorted(set(t["required_material"]) - set(t["required_fields"]))
        design_extra[t["task_id"]] = extra
    r1_complete = [tid for tid, e in design_extra.items() if not e]
    r1_incomplete = [tid for tid, e in design_extra.items() if e]
    extra_field_counter = Counter()
    for e in design_extra.values():
        extra_field_counter.update(e)

    # ---- stream the JSONL once ------------------------------------------
    sha = hashlib.sha256()
    n_lines = 0
    # per (tid, condition): [passes, runs]
    acc = {tid: {c: [0, 0] for c in CONDITIONS} for tid in by_id}
    cell_counts = Counter()          # (tid, condition) -> n records
    status_counter = Counter()
    score_null = Counter()           # condition -> records with score None
    # B1 missing-field signals, per task (6 B1 runs each)
    b1_offline_missing = {}          # tid -> sorted missing (must be stable)
    b1_offline_none_runs = Counter()  # tid -> # B1 runs with offline_completeness None
    b1_offline_missing_runs = Counter()   # tid -> # B1 runs with offline missing
    b1_r2_runs = Counter()           # tid -> # B1 runs with R2 missing signal
    b1_r3_runs = Counter()           # tid -> # B1 runs with R3 missing signal
    b1_r2_detail = Counter()         # (kind, signal) -> runs
    b1_fail_reasons = Counter()      # classify_failure for failed B1 runs
    fail_reason_by_cond = {c: Counter() for c in CONDITIONS}
    # cache decomposition
    off_hit = defaultdict(int)       # (condition, stratum) -> offline_cache_hit_bytes
    off_sent = defaultdict(int)
    prov_cached = defaultdict(int)   # (condition, stratum, provider) -> cached_tokens
    prov_cached_runs = defaultdict(int)  # ... -> runs with cached_tokens > 0
    prov_runs = defaultdict(int)     # (condition, stratum, provider) -> runs
    prov_input = defaultdict(int)
    total_cached_all = 0
    total_input_all = 0
    b1_offline_missing_agree = True

    with open(RUNS, "rb") as fh:
        for raw in fh:
            if not raw.strip():
                continue
            sha.update(raw)
            n_lines += 1
            record = json.loads(raw)
            tid = record["task_id"]
            cond = record["condition"]
            task = by_id[tid]
            status_counter[record.get("status")] += 1
            cell = acc[tid][cond]
            cell[1] += 1
            if record.get("task_passed"):
                cell[0] += 1
            cell_counts[(tid, cond)] += 1
            if record.get("score") is None:
                score_null[cond] += 1
            if not record.get("task_passed"):
                fail_reason_by_cond[cond][classify_failure(record)] += 1
            # offline cache accounting
            stratum = record.get("stratum")
            off_hit[(cond, stratum)] += int(record.get("offline_cache_hit_bytes") or 0)
            off_sent[(cond, stratum)] += int(record.get("offline_bytes_sent") or 0)
            # provider usage cached_tokens (first priced attempt with usage)
            cached = 0
            input_tok = 0
            for a in record.get("attempts") or []:
                u = a.get("normalized_usage") or {}
                if u:
                    cached += int(u.get("cached_tokens") or 0)
                    input_tok += int(u.get("input_total") or 0)
            prov_cached[(cond, stratum, record.get("provider"))] += cached
            prov_input[(cond, stratum, record.get("provider"))] += input_tok
            prov_runs[(cond, stratum, record.get("provider"))] += 1
            if cached > 0:
                prov_cached_runs[(cond, stratum, record.get("provider"))] += 1
            total_cached_all += cached
            total_input_all += input_tok
            # B1 missing-field signals
            if cond == "B1_native_handoff":
                oc = record.get("offline_completeness")
                if oc is None:
                    # Harness-error runs (263) carry offline_completeness
                    # None and score None: they are failures with UNKNOWN
                    # completeness, never evidence of completeness.
                    b1_offline_none_runs[tid] += 1
                    om = None
                else:
                    om = sorted(oc.get("missing") or [])
                    if tid in b1_offline_missing:
                        if b1_offline_missing[tid] != om:
                            b1_offline_missing_agree = False
                    else:
                        b1_offline_missing[tid] = om
                    if om:
                        b1_offline_missing_runs[tid] += 1
                score = record.get("score") or {}
                st = score.get("structured") or {}
                ve = score.get("verifier") or {}
                r2 = False
                if task["kind"] == "structured":
                    r2 = bool(st.get("missing"))
                    if r2:
                        b1_r2_detail[("structured", "structured_missing")] += 1
                    if ve.get("missing"):
                        b1_r2_detail[("structured", "verifier_missing_also")] += 1
                else:  # protocol: verifier's expected set IS required_material
                    r2 = bool(ve.get("missing"))
                    if r2:
                        b1_r2_detail[("protocol", "verifier_missing")] += 1
                if r2:
                    b1_r2_runs[tid] += 1
                fr = classify_failure(record)
                if "structured_missing" in fr or "verifier_missing" in fr:
                    b1_r3_runs[tid] += 1
                if not record.get("task_passed"):
                    b1_fail_reasons[fr] += 1

    jsonl_sha = sha.hexdigest()
    assert n_lines == 244980, n_lines
    assert all(v == 6 for v in cell_counts.values()), "not every task-condition has 6 runs"
    assert len(cell_counts) == 6805 * 6

    # offline_completeness.missing must equal the design extra fields
    # (over the records where it is present; None = harness-error run)
    offline_matches_design = all(
        b1_offline_missing.get(tid, []) == design_extra[tid] for tid in by_id)
    offline_none_total = sum(b1_offline_none_runs.values())
    offline_none_tasks = sorted(
        t for t, n in b1_offline_none_runs.items() if n)
    assert b1_offline_missing_agree, "offline missing varies across a task's B1 runs"

    # per-task pass fractions
    frac = {tid: {c: (acc[tid][c][0] / acc[tid][c][1] if acc[tid][c][1] else 0.0)
                  for c in CONDITIONS} for tid in by_id}

    def pooled(subset, cond):
        p = sum(acc[t][cond][0] for t in subset)
        r = sum(acc[t][cond][1] for t in subset)
        return {"passes": p, "runs": r, "pass_rate": p / r if r else None}

    def subset_block(subset, label):
        out = {"label": label, "n_tasks": len(subset)}
        for cond in ("B1_native_handoff", "B2_native_cache",
                     "B3_rule_reference", "B5_relaypatch"):
            out[cond] = pooled(subset, cond)
        out["B5_minus_B1_pooled_pp"] = (
            out["B5_relaypatch"]["pass_rate"] - out["B1_native_handoff"]["pass_rate"]) * 100
        out["B5_minus_B1_paired"] = paired_comparison(
            subset, frac, "B5_relaypatch", "B1_native_handoff", label)
        out["B2_minus_B1_paired"] = paired_comparison(
            subset, frac, "B2_native_cache", "B1_native_handoff", label)
        out["B3_minus_B1_paired"] = paired_comparison(
            subset, frac, "B3_rule_reference", "B1_native_handoff", label)
        # per-task mean pass rates (the paired-comparison scale)
        for cond in ("B1_native_handoff", "B5_relaypatch"):
            out[cond + "_per_task_mean_rate"] = (
                sum(frac[t][cond] for t in subset) / len(subset))
        return out

    # R2 / R3 outcome subsets
    r2_complete = [tid for tid in by_id if b1_r2_runs.get(tid, 0) == 0]
    r2_incomplete = [tid for tid in by_id if b1_r2_runs.get(tid, 0) > 0]
    r3_complete = [tid for tid in by_id if b1_r3_runs.get(tid, 0) == 0]
    r3_incomplete = [tid for tid in by_id if b1_r3_runs.get(tid, 0) > 0]

    # deterministic-failure check: tasks where a condition NEVER passes (0/6)
    never_pass = {}
    for cond in ("B1_native_handoff", "B2_native_cache", "B3_rule_reference",
                 "B5_relaypatch", "B0_single_agent", "naive_full_history"):
        never_pass[cond] = sum(1 for tid in by_id if acc[tid][cond][0] == 0)
    # tasks with >=1 missing-field failure under R2, per condition is B1-only;
    # for the design-extra subset, count B1 runs failing with a missing signal
    b1_missing_runs_extra = sum(b1_r2_runs.get(t, 0) for t in r1_incomplete)
    b1_missing_runs_complete = sum(b1_r2_runs.get(t, 0) for t in r1_complete)
    b1_runs_extra = 6 * len(r1_incomplete)
    b1_runs_complete = 6 * len(r1_complete)

    result = {
        "generated_by": "artifacts/R3/recompute_stratified.py",
        "method": "task as unit; per-task pass fraction over 6 runs "
                  "(3 repeats x 2 providers); paired bootstrap 10,000 "
                  "resamples, seed 20261129; harness/transport/parse "
                  "failures counted as failures in the denominator",
        "inputs": {
            "live3_runs_jsonl": "artifacts/W12/results/live3_runs.jsonl",
            "live3_runs_jsonl_lines": n_lines,
            "live3_runs_jsonl_sha256": jsonl_sha,
            "live2_tasks_json": "artifacts/W12/live2_tasks.json",
            "tasks": len(tasks),
        },
        "design": {
            "n_tasks": len(tasks),
            "n_extra_material_tasks": len(r1_incomplete),
            "n_material_complete_tasks": len(r1_complete),
            "extra_field_instances": dict(extra_field_counter),
            "extra_by_kind": {
                f"{k[0]}:{'+'.join(k[1])}": v for k, v in
                Counter((by_id[t]["kind"], tuple(design_extra[t]))
                        for t in r1_incomplete).items()},
            "offline_completeness_matches_design": offline_matches_design,
            "offline_missing_stable_across_B1_runs": b1_offline_missing_agree,
            "b1_runs_with_offline_completeness_none": offline_none_total,
            "b1_runs_with_offline_completeness_none_tasks": offline_none_tasks,
            "note": "offline_completeness None occurs only on harness-error "
                    "runs (no offline reference was built for them); those "
                    "runs are failures with unknown completeness, never "
                    "evidence of completeness",
        },
        "overall_sanity": {
            "total_passed": sum(acc[t][c][0] for t in by_id for c in CONDITIONS),
            "total_runs": sum(acc[t][c][1] for t in by_id for c in CONDITIONS),
            "statuses": dict(status_counter),
            "score_null_by_condition": dict(score_null),
            "B1_passes": pooled(list(by_id), "B1_native_handoff"),
            "B5_passes": pooled(list(by_id), "B5_relaypatch"),
        },
        "overall_B5_minus_B1_paired": paired_comparison(
            list(by_id), frac, "B5_relaypatch", "B1_native_handoff", "overall"),
        "R1_design": {
            "complete": subset_block(r1_complete, "R1 design: B1 material complete (required_material ⊆ required_fields)"),
            "incomplete": subset_block(r1_incomplete, "R1 design: B1 material incomplete (extra field exists)"),
        },
        "R2_outcome": {
            "complete": subset_block(r2_complete, "R2 outcome: no B1 run with a missing-material-field signal"),
            "incomplete": subset_block(r2_incomplete, "R2 outcome: >=1 B1 run with a missing-material-field signal"),
            "n_complete": len(r2_complete),
            "n_incomplete": len(r2_incomplete),
        },
        "R3_classify": {
            "n_complete": len(r3_complete),
            "n_incomplete": len(r3_incomplete),
            "complete_B5_minus_B1_paired": paired_comparison(
                r3_complete, frac, "B5_relaypatch", "B1_native_handoff", "R3 complete"),
            "incomplete_B5_minus_B1_paired": paired_comparison(
                r3_incomplete, frac, "B5_relaypatch", "B1_native_handoff", "R3 incomplete"),
        },
        "deterministic_failure_check": {
            "never_pass_0_of_6_runs_by_condition": never_pass,
            "B1_runs_with_R2_missing_signal": {
                "on_design_extra_tasks": b1_missing_runs_extra,
                "on_design_complete_tasks": b1_missing_runs_complete,
                "denominator_extra_runs": b1_runs_extra,
                "denominator_complete_runs": b1_runs_complete,
            },
            "B1_failed_runs_by_classify_failure": dict(b1_fail_reasons),
            "failed_runs_by_condition_and_reason": {
                c: dict(fail_reason_by_cond[c]) for c in CONDITIONS},
        },
        "b2_cache": {
            "offline_cache_hit_bytes_by_condition_stratum": {
                f"{c}:{s}": off_hit[(c, s)] for c in CONDITIONS for s in ("cold", "hot")},
            "offline_bytes_sent_by_condition_stratum": {
                f"{c}:{s}": off_sent[(c, s)] for c in CONDITIONS for s in ("cold", "hot")},
            "provider_cached_tokens_by_condition_stratum_provider": {
                f"{c}:{s}:{p}": prov_cached[(c, s, p)]
                for c in CONDITIONS for s in ("cold", "hot") for p in ("openai", "deepseek")},
            "provider_runs_with_cached_tokens_gt0": {
                f"{c}:{s}:{p}": prov_cached_runs[(c, s, p)]
                for c in CONDITIONS for s in ("cold", "hot") for p in ("openai", "deepseek")},
            "provider_runs": {
                f"{c}:{s}:{p}": prov_runs[(c, s, p)]
                for c in CONDITIONS for s in ("cold", "hot") for p in ("openai", "deepseek")},
            "provider_input_tokens": {
                f"{c}:{s}:{p}": prov_input[(c, s, p)]
                for c in CONDITIONS for s in ("cold", "hot") for p in ("openai", "deepseek")},
            "total_cached_tokens_all_runs": total_cached_all,
            "total_input_tokens_all_runs": total_input_all,
        },
        "b1_r2_detail_runs": {f"{k[0]}:{k[1]}": v for k, v in b1_r2_detail.items()},
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
