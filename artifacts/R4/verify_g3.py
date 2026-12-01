#!/usr/bin/env python3
"""Independent verification of the R4 cost worker's G3 finding.

Checks, from disk, read-only:
  1. live2 ledger: reservations without settlement (count and held sum).
  2. For each such rid: whether its key has no record / a failed record /
     a completed record in live2_runs.jsonl, and whether it completed
     (fresh) in live3_runs.jsonl.
Expected (cost_interval.md section 3.2): 86 unsettled ($2.1266432),
of which 76 no-record ($1.6842752) + 9 live2-failed ($0.3981312)
= 85 G3 ($2.0824064), plus 1 live2-completed exclusion ($0.0442368).
"""
import json
import re
import sqlite3
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RID_RE = re.compile(r"^live2-(openai|deepseek)-(.+)-r(\d+)-a(\d+)$")


def load_keys(path):
    keys, failed = set(), set()
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            k = r["key"]
            keys.add(k)
            if r.get("status") == "failed":
                failed.add(k)
    return keys, failed


def main():
    con = sqlite3.connect(f"file:{ROOT}/artifacts/W12/live2_costs.sqlite3?mode=ro", uri=True)
    by_rid = {}
    for entry_id, payload in con.execute("SELECT entry_id, payload FROM costs"):
        rid, _, comp = entry_id.rpartition(":")
        d = json.loads(payload)
        by_rid.setdefault(rid, {})[comp] = Decimal(d["value"])
    con.close()

    unsettled = {rid: v for rid, v in by_rid.items()
                 if "reservation" in v and "settlement" not in v}
    total = sum(v["reservation"] for v in unsettled.values())
    print(f"unsettled reservations: {len(unsettled)}  held sum: {total}")
    assert len(unsettled) == 86, len(unsettled)
    assert total == Decimal("2.1266432"), total

    live2_keys, live2_failed = load_keys(ROOT / "artifacts/W12/results/live2_runs.jsonl")
    live3_keys, _ = load_keys(ROOT / "artifacts/W12/results/live3_runs.jsonl")
    print(f"live2 keys: {len(live2_keys)} (failed {len(live2_failed)}); live3 keys: {len(live3_keys)}")

    # distinct condition slugs from live2 keys, for rid parsing
    conds = sorted({k.split("|")[2] for k in live2_keys})
    classes = {"no_record": [], "live2_failed": [], "live2_completed": [], "unparsed": []}
    for rid, v in sorted(unsettled.items()):
        m = RID_RE.match(rid)
        if not m:
            classes["unparsed"].append((rid, v["reservation"]))
            continue
        provider, rest, rep, _att = m.group(1), m.group(2), m.group(3), m.group(4)
        cond = next((c for c in conds if rest.endswith("-" + c)), None)
        if cond is None:
            classes["unparsed"].append((rid, v["reservation"]))
            continue
        task = rest[: -(len(cond) + 1)]
        key = f"{provider}|{task}|{cond}|{rep}"
        if key not in live2_keys:
            classes["no_record"].append((rid, key, v["reservation"], key in live3_keys))
        elif key in live2_failed:
            classes["live2_failed"].append((rid, key, v["reservation"], key in live3_keys))
        else:
            classes["live2_completed"].append((rid, key, v["reservation"], key in live3_keys))

    for name, items in classes.items():
        s = sum((it[-2] for it in items), Decimal("0"))
        print(f"{name}: n={len(items)} sum={s} all_in_live3={all(it[-1] for it in items)}")
        for it in items[:6]:
            print("   ", it)
    assert len(classes["no_record"]) == 76
    assert sum((it[-2] for it in classes["no_record"]), Decimal("0")) == Decimal("1.6842752")
    assert len(classes["live2_failed"]) == 9
    assert sum((it[-2] for it in classes["live2_failed"]), Decimal("0")) == Decimal("0.3981312")
    assert len(classes["live2_completed"]) == 1
    assert sum((it[-2] for it in classes["live2_completed"]), Decimal("0")) == Decimal("0.0442368")
    assert not classes["unparsed"]
    print("G3 VERIFIED: 85 runs / $2.0824064; 1 exclusion $0.0442368")


if __name__ == "__main__":
    sys.exit(main())
