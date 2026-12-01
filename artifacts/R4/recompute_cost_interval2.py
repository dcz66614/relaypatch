#!/usr/bin/env python3
"""R4 focused checks #2 (read-only): repeat/process breakdown, the live3
25 absent reservations, the live2 86 unsettled reservations, first-EMFILE
timing, carried-final time distribution."""
import json
import sqlite3
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path("/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff")
W12 = ROOT / "artifacts/W12"
R4 = ROOT / "artifacts/R4"
LIVE3_JSONL = W12 / "results/live3_runs.jsonl"
LIVE2_JSONL = W12 / "results/live2_runs.jsonl"
LIVE3_DB = W12 / "live3_costs.sqlite3"
LIVE2_DB = W12 / "live2_costs.sqlite3"


def d(x):
    return Decimal(str(x))


def scan(path):
    recs = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                recs.append(json.loads(line))
    return recs


def rep_of_rid(rid):
    return rid.split("-")[-2]  # e.g. 'r2'


def main():
    out = {}
    L3 = scan(LIVE3_JSONL)
    L2 = scan(LIVE2_JSONL)
    keys3 = {r["key"] for r in L3}
    keys2 = {r["key"] for r in L2}
    # priced rid -> (utc, provider, carried, repeat)
    priced = {}
    for r in L3:
        carried = r.get("experiment_id") == "RP-W12-20261128-live2"
        for a in r.get("attempts", []):
            if a.get("priced_usd") is not None and a.get("reservation_id"):
                priced[a["reservation_id"]] = (
                    a.get("utc_time"), r["provider"], carried, rep_of_rid(a["reservation_id"]))
    # ---- repeat x segment priced sums ----
    def seg(t, carried):
        if carried:
            if t < "2026-11-28T14:57:50Z":
                return "carried_pre_1457"
            return "carried_from_1457"
        if t <= "2026-11-28T17:21:59Z":
            return "fresh_P1"
        if t <= "2026-11-28T18:23:59Z":
            return "fresh_P2"
        return "fresh_P3"
    table = defaultdict(lambda: [0, Decimal("0")])
    for rid, (t, prov, carried, rep) in priced.items():
        k = (seg(t, carried), rep, prov)
        table[k][0] += 1
        table[k][1] += d(priced[rid][0] and 0) if False else Decimal(0)
    # redo sums properly (priced amounts needed)
    amounts = {}
    for r in L3:
        for a in r.get("attempts", []):
            if a.get("priced_usd") is not None and a.get("reservation_id"):
                amounts[a["reservation_id"]] = d(a["priced_usd"])
    table = defaultdict(lambda: [0, Decimal("0")])
    for rid, (t, prov, carried, rep) in priced.items():
        k = (seg(t, carried), rep, prov)
        table[k][0] += 1
        table[k][1] += amounts[rid]
    out["priced_by_segment_repeat_provider"] = {
        f"{s}|{rep}|{prov}": {"n": v[0], "sum": str(v[1])}
        for (s, rep, prov), v in sorted(table.items())}
    # min/max utc per (segment, repeat)
    mm = defaultdict(list)
    for rid, (t, prov, carried, rep) in priced.items():
        mm[(seg(t, carried), rep)].append(t)
    out["utc_range_by_segment_repeat"] = {
        f"{s}|{rep}": {"min": min(v), "max": max(v), "n": len(v)}
        for (s, rep), v in sorted(mm.items())}
    # ---- stubs by repeat ----
    stubs = [r for r in L3 if len(r.get("attempts", [])) == 0]
    out["stubs"] = {"n": len(stubs),
                    "by_repeat": dict(Counter(str(r["repeat"]) for r in stubs)),
                    "by_provider": dict(Counter(r["provider"] for r in stubs)),
                    "by_repeat_provider": {f"{a}|{b}": c for (a, b), c in Counter((str(r["repeat"]), r["provider"]) for r in stubs).items()}}
    # stub keys vs live3 ledger reservations: key_of rid check for the 25
    def ledger(db_path):
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        res, stl, rel = {}, {}, defaultdict(lambda: Decimal("0"))
        for entry_id, payload in con.execute("SELECT entry_id, payload FROM costs"):
            body = json.loads(payload)
            val = d(body["value"]) if body.get("value") is not None else Decimal("0")
            if entry_id.endswith(":reservation"):
                res[entry_id[:-12]] = val
            elif entry_id.endswith(":settlement"):
                stl[entry_id[:-11]] = val
            elif entry_id.endswith(":release"):
                rel[entry_id[:-8]] += val
        con.close()
        return res, stl, rel
    res3, stl3, rel3 = ledger(LIVE3_DB)
    res2, stl2, rel2 = ledger(LIVE2_DB)
    priced_rids = set(priced)
    unk_rids3 = {a["reservation_id"] for r in L3
                 if r.get("status") == "failed"
                 and not any(a.get("priced_usd") is not None for a in r.get("attempts", []))
                 for a in r.get("attempts", []) if a.get("reservation_id")}
    nosettle3 = [r for r in res3 if r not in stl3]
    absent3 = [r for r in nosettle3 if r not in priced_rids and r not in unk_rids3]
    def key_of(rid):
        p = rid.split("-")
        return f"{p[1]}|{'-'.join(p[2:-3])}|{p[-3]}|{p[-2][1:]}"
    stub_keys = {r["key"] for r in stubs}
    priced_keys = {r["key"] for r in L3 if any(a.get("priced_usd") is not None for a in r.get("attempts", []))}
    out["live3_25_absent"] = {
        "n": len(absent3),
        "by_provider": dict(Counter(r.split("-")[1] for r in absent3)),
        "held_sum": str(sum((res3[r] - rel3.get(r, Decimal("0")) for r in absent3), Decimal("0"))),
        "openai_held": str(sum((res3[r] for r in absent3 if r.split("-")[1] == "openai"), Decimal("0"))),
        "keys_in_stub_records": sum(1 for r in absent3 if key_of(r) in stub_keys),
        "keys_in_priced_records": sum(1 for r in absent3 if key_of(r) in priced_keys),
        "keys_in_neither": sum(1 for r in absent3 if key_of(r) not in stub_keys and key_of(r) not in priced_keys),
        "by_repeat": dict(Counter(rep_of_rid(r) for r in absent3)),
    }
    # ---- live2 86 unsettled ----
    priced2 = {}
    for r in L2:
        for a in r.get("attempts", []):
            if a.get("priced_usd") is not None and a.get("reservation_id"):
                priced2[a["reservation_id"]] = a
    unk_rids2 = {a["reservation_id"] for r in L2
                 if r.get("status") == "failed"
                 and not any(a.get("priced_usd") is not None for a in r.get("attempts", []))
                 for a in r.get("attempts", []) if a.get("reservation_id")}
    nosettle2 = [r for r in res2 if r not in stl2]
    absent2 = [r for r in nosettle2 if r not in priced2 and r not in unk_rids2]
    onunk2 = [r for r in nosettle2 if r in unk_rids2]
    out["live2_86_unsettled"] = {
        "n": len(nosettle2),
        "by_provider": dict(Counter(r.split("-")[1] for r in nosettle2)),
        "held_sum": str(sum((res2[r] - rel2.get(r, Decimal("0")) for r in nosettle2), Decimal("0"))),
        "absent_from_live2_jsonl": {"n": len(absent2),
            "by_provider": dict(Counter(r.split("-")[1] for r in absent2)),
            "held_sum": str(sum((res2[r] for r in absent2), Decimal("0"))),
            "openai_held": str(sum((res2[r] for r in absent2 if r.split("-")[1] == "openai"), Decimal("0"))),
            "deepseek_held": str(sum((res2[r] for r in absent2 if r.split("-")[1] == "deepseek"), Decimal("0"))),
            "keys_in_live3": sum(1 for r in absent2 if key_of(r) in keys3),
            "keys_in_live3_fresh": sum(1 for r in absent2 if key_of(r) in keys3 and not any(rr["key"] == key_of(r) and rr.get("experiment_id") == "RP-W12-20261128-live2" for rr in L3)),
            "by_repeat": dict(Counter(rep_of_rid(r) for r in absent2))},
        "on_live2_unknown_records": {"n": len(onunk2),
            "by_provider": dict(Counter(r.split("-")[1] for r in onunk2)),
            "held_sum": str(sum((res2[r] for r in onunk2), Decimal("0"))),
            "keys_in_live3": sum(1 for r in onunk2 if key_of(r) in keys3),
            "by_repeat": dict(Counter(rep_of_rid(r) for r in onunk2))},
    }
    # ---- carried finals 14:25-14:57: timestamps ----
    car_mid = sorted(t for (t, prov, carried, rep) in priced.values()
                     if carried and "2026-11-28T14:25:00Z" <= t < "2026-11-28T14:57:50Z")
    out["carried_1425_1457_times"] = {"n": len(car_mid),
        "min": min(car_mid) if car_mid else None, "max": max(car_mid) if car_mid else None,
        "by_minute": dict(Counter(t[:16] for t in car_mid))}
    # ---- detected diff rids by repeat (from CSV) ----
    import csv as _csv
    rows = list(_csv.DictReader(open(ROOT / "artifacts/R3/attempt_ledger.csv")))
    out["csv_diff_by_repeat"] = dict(Counter(
        r["reservation_id"].split("-")[-2] for r in rows if r["source"] == "jsonl_final_attempt"))
    out["csv_orphan_by_repeat"] = dict(Counter(
        r["reservation_id"].split("-")[-2] for r in rows if r["source"] == "ledger_settlement_single_call"))
    # ---- refined structural bound B1' ----
    def seg2(t, carried):
        return seg(t, carried)
    b1p = Decimal("0")
    b1p_n = 0
    for rid, (t, prov, carried, rep) in priced.items():
        s = seg(t, carried)
        if (carried and s == "carried_from_1457" and rep == "r1") or \
           (not carried and s == "fresh_P2" and rep == "r2") or \
           (not carried and s == "fresh_P3" and rep == "r3"):
            b1p += amounts[rid]
            b1p_n += 1
    out["structural_bound_B1_refined"] = {"candidate_jobs": b1p_n, "bound_usd": str(b1p),
        "definition": "carried repeat-1 finals >=14:57:50Z + fresh P2 repeat-2 finals + fresh P3 repeat-3 finals"}
    # B1'' : also allow carried repeat-1 finals in 14:25-14:57 (first_run tail cannot be reruns, so no)
    with open(R4 / "cost_recompute2.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
