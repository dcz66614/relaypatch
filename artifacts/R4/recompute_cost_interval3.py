#!/usr/bin/env python3
"""R4 focused check #3 (read-only, streaming): per-minute repeat mix of
fresh live3 records 16:33-17:21 and carried live2 records 13:22-14:25.
Answers whether waves were sequential in the processes that actually ran.
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path("/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff")
LIVE3_JSONL = ROOT / "artifacts/W12/results/live3_runs.jsonl"

cnt = Counter()
for line in open(LIVE3_JSONL, encoding="utf-8"):
    if not line.strip():
        continue
    r = json.loads(line)
    carried = r.get("experiment_id") == "RP-W12-20261128-live2"
    for a in r.get("attempts", []):
        t = a.get("utc_time")
        if not t or a.get("priced_usd") is None:
            continue
        minute = t[:16]
        if (not carried and "2026-11-28T16:33" <= minute <= "2026-11-28T17:21") or \
           (carried and "2026-11-28T13:22" <= minute <= "2026-11-28T14:26"):
            cnt[(minute, "carried" if carried else "fresh", r["provider"], str(r["repeat"]))] += 1
for k in sorted(cnt):
    print(k, cnt[k])
