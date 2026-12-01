#!/usr/bin/env python3
"""RelayPatch R3 worker 5 — supplementary checks for required_material.md.

Recomputes (offline, zero model calls) the secondary numbers cited in
the evidence file, so they are on disk and re-runnable:
  * never-pass (0/6 runs) cross-tabulated by design subset, per condition
  * B1/B3 pass rate on currency-extra tasks by TRUE currency value
    (tests whether B3's budget field {"currency": "USD"} leaks a USD prior)
  * B1 vs B2 payload / material / user-evidence identity (code-level,
    28 frozen + 200 random live2 tasks; no model calls)

Outputs: artifacts/R3/stratified_supplement.json
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))
RUNS = ROOT / "artifacts" / "W12" / "results" / "live3_runs.jsonl"
TASKS = ROOT / "artifacts" / "W12" / "live2_tasks.json"
OUT = ROOT / "artifacts" / "R3" / "stratified_supplement.json"

CONDITIONS = ("B0_single_agent", "B1_native_handoff", "B2_native_cache",
              "B3_rule_reference", "B5_relaypatch", "naive_full_history")


def tmpl(t):
    if t.get("template"):
        return t["template"]
    if t.get("control_op"):
        return t["control_op"]["op"]
    return {"S01_tax_gbp": "tax_gross", "S02_tax_usd_missing": "tax_missing",
            "S03_version_delta": "version_delta",
            "S04_unit_convert": "unit_convert",
            "S05_date_filter_tz": "date_filter_tz",
            "S06_error_location": "error_location",
            "S07_similar_ids": "similar_ids",
            "S08_negative_amount": "negative_amount",
            "S09_currency_mismatch": "currency_mismatch",
            "S10_chinese_invoice": "tax_gross",
            "S11_duplicate_rows": "duplicate_rows",
            "S12_empty_table": "empty_table"}[t["task_id"]]


def main() -> int:
    tasks = json.loads(TASKS.read_text(encoding="utf-8"))
    by_id = {t["task_id"]: t for t in tasks}
    extra = {tid for tid, t in by_id.items()
             if set(t["required_material"]) - set(t["required_fields"])}
    complete = set(by_id) - extra

    acc = {tid: {c: [0, 0] for c in CONDITIONS} for tid in by_id}
    b1miss = Counter()
    cur_tot = {"B1_native_handoff": Counter(), "B3_rule_reference": Counter()}
    cur_ps = {"B1_native_handoff": Counter(), "B3_rule_reference": Counter()}
    with open(RUNS, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            tid, cond = r["task_id"], r["condition"]
            cell = acc[tid][cond]
            cell[1] += 1
            if r.get("task_passed"):
                cell[0] += 1
            t = by_id[tid]
            if cond == "B1_native_handoff":
                s = r.get("score") or {}
                st, ve = s.get("structured") or {}, s.get("verifier") or {}
                miss = bool(st.get("missing")) if t["kind"] == "structured" \
                    else bool(ve.get("missing"))
                if miss:
                    b1miss[tid] += 1
            if cond in cur_tot and "currency" in (
                    set(t["required_material"]) - set(t["required_fields"])):
                cur = t["object"].get("currency")
                cur_tot[cond][cur] += 1
                if r.get("task_passed"):
                    cur_ps[cond][cur] += 1

    never_pass = {}
    for cond in CONDITIONS:
        never_pass[cond] = {
            "extra_tasks_0_of_6": sum(1 for t in extra if acc[t][cond][0] == 0),
            "complete_tasks_0_of_6": sum(1 for t in complete if acc[t][cond][0] == 0),
            "extra_denominator": len(extra),
            "complete_denominator": len(complete),
        }
    r2_extra_zero = [t for t in extra if b1miss.get(t, 0) == 0]
    result = {
        "generated_by": "artifacts/R3/recompute_stratified.py (supplement)",
        "never_pass_0_of_6_by_design_subset": never_pass,
        "r2_complete_but_design_extra_tasks": {
            "n": len(r2_extra_zero),
            "by_template": dict(Counter(tmpl(by_id[t]) for t in r2_extra_zero)),
            "task_ids_sample": sorted(r2_extra_zero)[:10],
        },
        "design_complete_tasks_with_b1_missing_signal": [
            {"task_id": t, "b1_missing_signal_runs": b1miss[t],
             "template": tmpl(by_id[t])} for t in complete if b1miss.get(t, 0) > 0
        ],
        "currency_extra_pass_by_true_currency": {
            cond: {cur: {"passed": cur_ps[cond][cur], "runs": cur_tot[cond][cur],
                         "pass_rate": cur_ps[cond][cur] / cur_tot[cond][cur]}
                   for cur in sorted(cur_tot[cond])}
            for cond in ("B1_native_handoff", "B3_rule_reference")
        },
        "b1_pass_on_extra_tasks_by_template": dict(Counter(
            tmpl(by_id[t]) for t in extra if acc[t]["B1_native_handoff"][0] > 0)),
        "b3_pass_on_extra_tasks_by_template": dict(Counter(
            tmpl(by_id[t]) for t in extra if acc[t]["B3_rule_reference"][0] > 0)),
    }

    # ---- B1 vs B2 payload identity (code-level, offline) --------------
    from bench.baselines.strategies import build_payload  # noqa: E402
    from bench.live import build_user_evidence  # noqa: E402
    from bench.tasks import TASKS as FROZEN  # noqa: E402
    sample = list(FROZEN) + random.Random(7).sample(tasks, 200)
    diffs = {"payload": 0, "material": 0, "user_evidence": 0}
    for t in sample:
        p1, m1, _, _ = build_payload("B1_native_handoff", t, {})
        p2, m2, _, _ = build_payload("B2_native_cache", t, {})
        if p1 != p2:
            diffs["payload"] += 1
        if m1 != m2:
            diffs["material"] += 1
        if build_user_evidence(t, p1) != build_user_evidence(t, p2):
            diffs["user_evidence"] += 1
    result["b1_vs_b2_payload_identity"] = {
        "tasks_checked": len(sample),
        "frozen_tasks": len(FROZEN),
        "random_live2_tasks": 200,
        "random_seed": 7,
        "differences": diffs,
    }

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
