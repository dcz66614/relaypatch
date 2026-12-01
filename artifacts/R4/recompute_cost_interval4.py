#!/usr/bin/env python3
"""R4 focused check #4 (read-only): for the 77 live2 rids absent from live2
JSONL, what record (if any) does live2 JSONL hold for their keys? Also the
live2 62 conflict rids by repeat (context)."""
import json
import sqlite3
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path("/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff")
W12 = ROOT / "artifacts/W12"
LIVE2_JSONL = W12 / "results/live2_runs.jsonl"
LIVE2_DB = W12 / "live2_costs.sqlite3"


def key_of(rid):
    p = rid.split("-")
    return f"{p[1]}|{'-'.join(p[2:-3])}|{p[-3]}|{p[-2][1:]}"


con = sqlite3.connect(f"file:{LIVE2_DB}?mode=ro", uri=True)
res = {}
stl = {}
for entry_id, payload in con.execute("SELECT entry_id, payload FROM costs"):
    body = json.loads(payload)
    if entry_id.endswith(":reservation"):
        res[entry_id[:-12]] = body.get("value")
    elif entry_id.endswith(":settlement"):
        stl[entry_id[:-11]] = body.get("value")
con.close()
priced2 = set()
unk2 = set()
rec_by_key = {}
conflict_rids = set()
for line in open(LIVE2_JSONL, encoding="utf-8"):
    if not line.strip():
        continue
    r = json.loads(line)
    rec_by_key[r["key"]] = r
    has_priced = False
    for a in r.get("attempts", []):
        rid = a.get("reservation_id")
        if a.get("priced_usd") is not None and rid:
            priced2.add(rid)
            has_priced = True
        s = a.get("settlement") or {}
        if s.get("status") == "settlement_failed" and "idempotency conflict" in str(s.get("reason")):
            conflict_rids.add(rid)
    if r.get("status") == "failed" and not has_priced:
        for a in r.get("attempts", []):
            if a.get("reservation_id"):
                unk2.add(a["reservation_id"])
nosettle = [r for r in res if r not in stl]
absent = [r for r in nosettle if r not in priced2 and r not in unk2]
print("absent n =", len(absent))
forms = Counter()
for rid in absent:
    k = key_of(rid)
    rec = rec_by_key.get(k)
    if rec is None:
        forms["no_live2_record"] += 1
    elif len(rec.get("attempts", [])) == 0:
        forms["live2_stub_record"] += 1
    else:
        forms["other_live2_record:" + str(rec.get("status")) + "/" + str(rec.get("reason"))[:40]] += 1
print("live2 record forms for the 77 keys:", dict(forms))
print("conflict rids n =", len(conflict_rids),
      "by repeat:", dict(Counter(r.split("-")[-2] for r in conflict_rids)),
      "by provider:", dict(Counter(r.split("-")[1] for r in conflict_rids)))
print("absent by repeat:", dict(Counter(r.split("-")[-2] for r in absent)),
      "by provider:", dict(Counter(r.split("-")[1] for r in absent)))
