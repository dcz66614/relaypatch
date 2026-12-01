#!/usr/bin/env python3
"""R2 P2 recheck: recompute live2 coverage and live3 classification from raw JSONL.

Reads (streaming, never loads full files):
  artifacts/W12/results/live2_runs.jsonl  (final live2 partial sample)
  artifacts/W12/results/live3_runs.jsonl  (full live3 sample)

Writes:
  artifacts/R2/p2_recheck.json  (all recomputed numbers)
"""
import json
from collections import Counter, defaultdict

ROOT = "/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff"
TOTAL_JOBS = 244980
CONDITIONS = ["B0_single_agent", "B1_native_handoff", "B2_native_cache",
              "B3_rule_reference", "B5_relaypatch", "naive_full_history"]


def scan_live2():
    path = f"{ROOT}/artifacts/W12/results/live2_runs.jsonl"
    n = 0
    keys = set()
    dup = 0
    scored_tc = Counter()      # (task, condition) -> scored runs (task_passed is not None)
    scored_tcp = Counter()     # (task, condition, provider) -> scored runs
    scored_task = Counter()    # task -> scored runs
    completed_tc = Counter()   # (task, condition) -> status==completed runs
    per_provider = Counter()
    per_provider_passed = Counter()
    per_condition = Counter()
    per_condition_passed = Counter()
    total_passed = 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            n += 1
            k = r["key"]
            if k in keys:
                dup += 1
            keys.add(k)
            tp = r.get("task_passed")
            tc = (r["task_id"], r["condition"])
            if tp is not None:
                scored_tc[tc] += 1
                scored_tcp[(r["task_id"], r["condition"], r["provider"])] += 1
                scored_task[r["task_id"]] += 1
            if r.get("status") == "completed":
                completed_tc[tc] += 1
            per_provider[r["provider"]] += 1
            per_condition[r["condition"]] += 1
            if tp is True:
                total_passed += 1
                per_provider_passed[r["provider"]] += 1
                per_condition_passed[r["condition"]] += 1
    # universe: 6805 tasks x 6 conditions
    tasks = json.load(open(f"{ROOT}/artifacts/W12/live2_tasks.json", encoding="utf-8"))
    tids = [t["task_id"] for t in tasks]
    assert len(tids) == 6805
    tc_universe = [(t, c) for t in tids for c in CONDITIONS]
    tc_unmeasured_scored = sum(1 for tc in tc_universe if scored_tc.get(tc, 0) == 0)
    tc_unmeasured_completed = sum(1 for tc in tc_universe if completed_tc.get(tc, 0) == 0)
    tcp_universe = [(t, c, p) for t in tids for c in CONDITIONS
                    for p in ("openai", "deepseek")]
    tcp_unmeasured = sum(1 for k in tcp_universe if scored_tcp.get(k, 0) == 0)
    task_unmeasured = sum(1 for t in tids if scored_task.get(t, 0) == 0)
    return {
        "records": n,
        "unique_keys": len(keys),
        "duplicate_keys": dup,
        "missing_keys": TOTAL_JOBS - len(keys),
        "passed": total_passed,
        "per_provider": dict(per_provider),
        "per_provider_passed": dict(per_provider_passed),
        "per_condition": dict(per_condition),
        "per_condition_passed": dict(per_condition_passed),
        "task_condition_unmeasured_scored_definition": tc_unmeasured_scored,
        "task_condition_unmeasured_completed_definition": tc_unmeasured_completed,
        "task_condition_provider_unmeasured": tcp_unmeasured,
        "task_unmeasured": task_unmeasured,
        "task_condition_total": len(tc_universe),
        "task_condition_provider_total": len(tcp_universe),
    }


def scan_live3():
    path = f"{ROOT}/artifacts/W12/results/live3_runs.jsonl"
    n = 0
    passed = 0
    cross = Counter()  # (status, task_passed) -> count
    reason_prefix = Counter()
    other_failed = []  # failed rows whose reason is neither harness nor transport
    harness_keys = []
    transport_keys = []
    per_condition = Counter()
    per_condition_passed = Counter()
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            n += 1
            tp = r.get("task_passed")
            cross[(r.get("status"), tp)] += 1
            if tp is True:
                passed += 1
            per_condition[r["condition"]] += 1
            if tp is True:
                per_condition_passed[r["condition"]] += 1
            if r.get("status") == "failed":
                reason = r.get("reason") or ""
                if reason.startswith("harness_error"):
                    reason_prefix["harness_error"] += 1
                    harness_keys.append(r["key"])
                elif reason.startswith("transport_error"):
                    reason_prefix["transport_error"] += 1
                    transport_keys.append(r["key"])
                else:
                    reason_prefix["other"] += 1
                    other_failed.append({"key": r["key"], "reason": reason,
                                         "score": r.get("score"),
                                         "attempt_outcomes": [
                                             a.get("outcome") for a in r.get("attempts", [])],
                                         "attempt_error_codes": [
                                             a.get("error_code") for a in r.get("attempts", [])]})
    return {
        "records": n,
        "passed": passed,
        "cross_status_x_task_passed": {
            f"{s}|{tp}": v for (s, tp), v in sorted(cross.items(), key=lambda kv: str(kv[0]))},
        "failed_reason_prefix": dict(reason_prefix),
        "other_failed_rows": other_failed,
        "n_harness_keys": len(harness_keys),
        "n_transport_keys": len(transport_keys),
        "per_condition": dict(per_condition),
        "per_condition_passed": dict(per_condition_passed),
    }


if __name__ == "__main__":
    out = {"live2_final": scan_live2(), "live3": scan_live3()}
    with open(f"{ROOT}/artifacts/R2/p2_recheck.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False)[:6000])
