#!/usr/bin/env python3
"""Verify the carried live2 openai records against the live3 offline
reference (seed 20261129, run_live3.build_offline_reference).

The live3 seed differs from live2's (20261128 -> 20261129), which
changes only the per-task condition-order shuffle (job order). The
offline fields of a record (bytes_sent, bytes_total,
cache_hit_bytes, completeness) must be identical under either seed:
each condition has its own cache, so processing order cannot change
a condition's bytes. This script checks all 48,876 carried records
against the freshly built live3 reference and fails on any mismatch.
It also checks that every carried key is a valid live3 job key
(same task list, conditions, repeats) and that the live3 job list
has the frozen 244,980 jobs.

Offline only: no spend, no model calls, no network. Run from the
handoff root:
    relaypatch/.venv-probe/bin/python artifacts/W12/verify_live3_carried.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))
sys.path.insert(0, str(ROOT / "artifacts" / "W12"))
import run_live3  # noqa: E402
from bench.live import job_list  # noqa: E402
from generate_live2_tasks import list_sha256  # noqa: E402

TASKS = ROOT / "artifacts" / "W12" / "live2_tasks.json"
RUNS = ROOT / "artifacts" / "W12" / "results" / "live3_runs.jsonl"


def main() -> int:
    tasks = json.loads(TASKS.read_text(encoding="utf-8"))
    assert list_sha256(tasks) == (
        "sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8"), \
        "task list hash changed"
    print("building live3 offline reference (seed 20261129, no spend)...")
    t0 = time.perf_counter()
    offline_index, prompts, control_index = run_live3.build_offline_reference(tasks)
    print(f"offline reference built in {time.perf_counter() - t0:.1f}s: "
          f"{len(offline_index)} records, {len(prompts)} prompts")
    jobs = job_list(tasks, seed=run_live3.SEED, repeats=3)
    assert len(jobs) == 244980, len(jobs)
    job_keys = {j["key"] for j in jobs}
    assert len(job_keys) == 244980, "duplicate job keys"
    print(f"live3 job list: {len(jobs)} jobs, keys unique, seed {run_live3.SEED}")
    n = 0
    mismatches = 0
    for line in RUNS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        n += 1
        assert record["key"] in job_keys, f"carried key not a live3 job: {record['key']}"
        ref = offline_index[(record["task_id"], record["condition"],
                             record["repeat"])]
        for field in ("bytes_sent", "bytes_total", "cache_hit_bytes",
                      "completeness"):
            if record["offline_" + field] != ref[field]:
                mismatches += 1
                if mismatches <= 5:
                    print(f"MISMATCH {record['key']} {field}: "
                          f"carried {record['offline_' + field]} != "
                          f"live3 {ref[field]}")
                break
    print(f"carried records checked: {n}; offline-field mismatches: {mismatches}")
    assert n == 48876, n
    assert mismatches == 0, f"{mismatches} offline-field mismatches"
    print("ALL CARRIED RECORDS VERIFIED: offline fields identical under "
          "the live3 seed; every carried key is a live3 job key")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
