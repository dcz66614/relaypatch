#!/usr/bin/env python3
"""RelayPatch R4 cost-interval recomputation (worker: cost interval).

Read-only: JSONL streamed, SQLite opened mode=ro, CSV read. No model
calls, no re-runs. All money Decimal. Output: artifacts/R4/cost_recompute.json
"""
import csv
import itertools
import json
import sqlite3
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path("/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff")
W12 = ROOT / "artifacts/W12"
R3 = ROOT / "artifacts/R3"
R4 = ROOT / "artifacts/R4"
LIVE3_JSONL = W12 / "results/live3_runs.jsonl"
LIVE2_JSONL = W12 / "results/live2_runs.jsonl"
LIVE3_DB = W12 / "live3_costs.sqlite3"
LIVE2_DB = W12 / "live2_costs.sqlite3"


def d(x):
    return Decimal(str(x))


def scan_jsonl(path):
    """Return per-record info needed for cost work."""
    priced = {}          # rid -> Decimal (final priced attempt)
    times = {}           # rid -> utc_time of priced attempt
    provider_of = {}     # rid -> provider
    carried_of = {}      # rid -> bool (record carried from live2)
    rec_provider = {}    # key -> provider
    rec_carried = {}     # key -> bool
    rec_attempt_rids = {}  # key -> [rids]
    unknown = []         # (key, provider, carried, [attempt rids])
    n_records = 0
    n_priced_records = 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            n_records += 1
            key = r["key"]
            carried = (r.get("experiment_id") == "RP-W12-20261128-live2")
            rec_provider[key] = r["provider"]
            rec_carried[key] = carried
            rids = []
            has_priced = False
            for a in r.get("attempts", []):
                rid = a.get("reservation_id")
                if rid:
                    rids.append(rid)
                if a.get("priced_usd") is not None and rid:
                    priced[rid] = d(a["priced_usd"])
                    times[rid] = a.get("utc_time")
                    provider_of[rid] = r["provider"]
                    carried_of[rid] = carried
                    has_priced = True
            rec_attempt_rids[key] = rids
            if has_priced:
                n_priced_records += 1
            if r.get("status") == "failed" and not has_priced:
                unknown.append((key, r["provider"], carried, rids))
    return {
        "n_records": n_records, "n_priced_records": n_priced_records,
        "priced": priced, "times": times, "provider_of": provider_of,
        "carried_of": carried_of, "rec_provider": rec_provider,
        "rec_carried": rec_carried, "rec_attempt_rids": rec_attempt_rids,
        "unknown": unknown,
    }


def ledger(db_path):
    """Read costs table (ro). Returns dicts keyed by rid (entry_id minus suffix)."""
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    res = defaultdict(lambda: Decimal("0"))
    rel = defaultdict(lambda: Decimal("0"))
    stl = {}
    rows = 0
    for entry_id, payload in con.execute("SELECT entry_id, payload FROM costs"):
        rows += 1
        body = json.loads(payload)
        val = d(body["value"]) if body.get("value") is not None else Decimal("0")
        if entry_id.endswith(":reservation"):
            res[entry_id[:-len(":reservation")]] += val
        elif entry_id.endswith(":settlement"):
            stl[entry_id[:-len(":settlement")]] = val
        elif entry_id.endswith(":release"):
            rel[entry_id[:-len(":release")]] += val
    con.close()
    held = {}
    for rid in set(res) | set(stl) | set(rel):
        h = res.get(rid, Decimal("0")) - stl.get(rid, Decimal("0")) - rel.get(rid, Decimal("0"))
        held[rid] = h
    return {"rows": rows, "reserved": res, "settled": stl, "released": rel,
            "held": held,
            "reserve_sum": sum(res.values(), Decimal("0")),
            "settle_sum": sum(stl.values(), Decimal("0")),
            "release_sum": sum(rel.values(), Decimal("0")),
            "held_total": sum(held.values(), Decimal("0")),
            "held_nonzero": sum(1 for v in held.values() if v != 0)}


def main():
    out = {}
    # ---- 1. live3 JSONL ----
    L3 = scan_jsonl(LIVE3_JSONL)
    priced = L3["priced"]
    times = L3["times"]
    out["jsonl"] = {
        "records": L3["n_records"],
        "priced_attempts": len(priced),
        "priced_sum": str(sum(priced.values(), Decimal("0"))),
        "priced_openai_n": sum(1 for r in priced if L3["provider_of"][r] == "openai"),
        "priced_openai_sum": str(sum(v for r, v in priced.items() if L3["provider_of"][r] == "openai")),
        "priced_deepseek_n": sum(1 for r in priced if L3["provider_of"][r] == "deepseek"),
        "priced_deepseek_sum": str(sum(v for r, v in priced.items() if L3["provider_of"][r] == "deepseek")),
        "priced_deepseek_nonzero": sum(1 for r, v in priced.items() if L3["provider_of"][r] == "deepseek" and v != 0),
        "max_single_priced_openai": str(max(v for r, v in priced.items() if L3["provider_of"][r] == "openai")),
        "max_single_priced_all": str(max(priced.values())),
        "carried_priced_n": sum(1 for r in priced if L3["carried_of"][r]),
        "carried_priced_sum": str(sum(v for r, v in priced.items() if L3["carried_of"][r])),
        "fresh_priced_n": sum(1 for r in priced if not L3["carried_of"][r]),
        "fresh_priced_sum": str(sum(v for r, v in priced.items() if not L3["carried_of"][r])),
        "unknown_cost_runs": len(L3["unknown"]),
        "unknown_carried": sum(1 for _, _, c, _ in L3["unknown"] if c),
        "unknown_fresh": sum(1 for _, _, c, _ in L3["unknown"] if not c),
        "unknown_by_provider": dict(Counter(p for _, p, _, _ in L3["unknown"])),
        "unknown_fresh_by_provider": dict(Counter(p for _, p, c, _ in L3["unknown"] if not c)),
    }
    # unknown-cost run rids: any reservation ids on those records?
    out["jsonl"]["unknown_runs_with_rid"] = sum(1 for _, _, _, rids in L3["unknown"] if rids)
    out["jsonl"]["unknown_rids_total"] = sum(len(rids) for _, _, _, rids in L3["unknown"])

    # ---- 2. attempt_ledger.csv ----
    rows = list(csv.DictReader(open(R3 / "attempt_ledger.csv")))
    by_src = defaultdict(Decimal)
    by_src_n = Counter()
    for r in rows:
        by_src[r["source"]] += d(r["amount_usd"])
        by_src_n[r["source"]] += 1
    out["attempt_ledger_csv"] = {
        "rows": len(rows),
        "by_source_sum": {k: str(v) for k, v in sorted(by_src.items())},
        "by_source_n": dict(by_src_n),
        "jobs": len({r["job_key"] for r in rows}),
        "two_row_jobs": sum(1 for k, v in Counter(r["job_key"] for r in rows).items() if v == 2),
        "one_row_jobs": sum(1 for k, v in Counter(r["job_key"] for r in rows).items() if v == 1),
        "total_sum": str(sum(by_src.values(), Decimal("0"))),
    }

    # ---- 3. R3 windows, replicated exactly ----
    def winsum(t0, t1):
        sel = [(r, priced[r]) for r in priced if times.get(r) and t0 <= times[r] <= t1]
        return {"window": [t0, t1], "jobs": len(sel),
                "sum_usd": str(sum(v for _, v in sel)),
                "openai_jobs": sum(1 for r, _ in sel if r.split("-")[1] == "openai"),
                "openai_sum_usd": str(sum(v for r, v in sel if r.split("-")[1] == "openai")),
                "deepseek_jobs": sum(1 for r, _ in sel if r.split("-")[1] == "deepseek")}
    diff_rids = [r["reservation_id"] for r in rows if r["source"] == "jsonl_final_attempt"]
    # detected-final time sets, as in build_attempt_ledger.py (fresh = live3- prefix)
    finals_fresh = sorted(times[r] for r in diff_rids if r.startswith("live3-"))
    finals_car = sorted(times[r] for r in diff_rids if r.startswith("live2-"))
    win_b = winsum("2026-11-28T17:22:35Z", max(t for t in finals_fresh if t[:13] == "2026-11-28T17"))
    win_c = winsum(min(t for t in finals_fresh if t[:13] == "2026-11-28T18"),
                   max(t for t in finals_fresh if t[:13] == "2026-11-28T18"))
    win_a = winsum(min(finals_car), max(finals_car))
    out["r3_windows_replicated"] = {"B": win_b, "C": win_c, "A": win_a,
        "upper_0.4398532": str(d(win_b["sum_usd"]) + d(win_c["sum_usd"]) + d(win_a["sum_usd"]))}

    # ---- 4. process-segment sums (for the structural bound B1) ----
    def segsum(pred):
        sel = [(r, priced[r]) for r in priced if pred(r)]
        return {"jobs": len(sel), "sum_usd": str(sum(v for _, v in sel)),
                "openai_jobs": sum(1 for r, _ in sel if r.split("-")[1] == "openai"),
                "deepseek_jobs": sum(1 for r, _ in sel if r.split("-")[1] == "deepseek")}
    t = times
    out["segments"] = {
        # carried finals before the live2 guard trip (first_run): cannot be re-run finals
        "carried_before_1425": segsum(lambda r: L3["carried_of"][r] and t.get(r, "") < "2026-11-28T14:25:00Z"),
        # carried finals at/after live2 resume1 start (14:57:50): possible re-run finals
        "carried_from_1457": segsum(lambda r: L3["carried_of"][r] and t.get(r, "") >= "2026-11-28T14:57:50Z"),
        # carried finals between 14:25 and 14:57:50 (dead process window; expect 0)
        "carried_1425_to_1457": segsum(lambda r: L3["carried_of"][r] and "2026-11-28T14:25:00Z" <= t.get(r, "") < "2026-11-28T14:57:50Z"),
        # fresh finals in live3 process 1 (16:33-17:21): first live3 process
        "fresh_P1_to_1721": segsum(lambda r: (not L3["carried_of"][r]) and t.get(r, "") <= "2026-11-28T17:21:59Z"),
        # fresh finals in live3 process 2 (17:22-18:23)
        "fresh_P2_1722_1823": segsum(lambda r: (not L3["carried_of"][r]) and "2026-11-28T17:22:00Z" <= t.get(r, "") <= "2026-11-28T18:23:59Z"),
        # fresh finals in live3 process 3 (>=18:27)
        "fresh_P3_from_1827": segsum(lambda r: (not L3["carried_of"][r]) and t.get(r, "") >= "2026-11-28T18:27:00Z"),
        # fresh finals in the gap 18:24-18:26 (expect ~0)
        "fresh_gap_1824_1826": segsum(lambda r: (not L3["carried_of"][r]) and "2026-11-28T18:24:00Z" <= t.get(r, "") < "2026-11-28T18:27:00Z"),
    }
    b1 = (d(out["segments"]["carried_from_1457"]["sum_usd"])
          + d(out["segments"]["fresh_P2_1722_1823"]["sum_usd"])
          + d(out["segments"]["fresh_P3_from_1827"]["sum_usd"]))
    b1_n = (out["segments"]["carried_from_1457"]["jobs"]
            + out["segments"]["fresh_P2_1722_1823"]["jobs"]
            + out["segments"]["fresh_P3_from_1827"]["jobs"])
    out["structural_bound_B1"] = {"candidate_jobs": b1_n, "bound_usd": str(b1),
        "definition": "sum of JSONL priced amounts over finals in {carried >=14:57:50Z} U {fresh P2 17:22-18:23} U {fresh P3 >=18:27}"}
    out["trivial_bound_B0"] = {"candidate_jobs": len(priced),
        "bound_usd": str(sum(priced.values(), Decimal("0"))),
        "definition": "sum of ALL JSONL priced amounts (every priced job rerun once at same price)"}

    # ---- 5. best-estimate arithmetic (same-price p, stub rate s) ----
    groups = defaultdict(list)
    for rid, v in priced.items():
        p = rid.split("-")
        if p[1] != "openai":
            continue
        groups.setdefault((tuple(p[2:-3]), p[-3]), []).append(v)
    pairs = eq = 0
    for vs in groups.values():
        for a, b in itertools.combinations(sorted(vs), 2):
            pairs += 1
            eq += (a == b)
    p_same = Decimal(eq) / Decimal(pairs)
    orph_o = sum(1 for r in rows if r["source"] == "ledger_settlement_single_call" and r["provider"] == "openai")
    orph_d = sum(1 for r in rows if r["source"] == "ledger_settlement_single_call" and r["provider"] == "deepseek")
    diff_o = len(diff_rids)
    s = (Decimal(orph_o) * (1 - p_same) / (Decimal(diff_o) + Decimal(orph_o) * (1 - p_same)))
    v_o = Decimal(orph_o) / s
    undet_o = v_o * (1 - s) * p_same
    v_d = Decimal(orph_d) / s
    undet_d = v_d * (1 - s)
    mean_o = (sum(v for k, v in priced.items() if k.split("-")[1] == "openai")
              / sum(1 for k in priced if k.split("-")[1] == "openai"))
    est_gap = undet_o * mean_o
    out["best_estimate"] = {"pairs": pairs, "equal_pairs": eq,
        "p_same": str(p_same), "stub_rate_s": str(s), "V_openai": str(v_o),
        "undetected_openai": str(undet_o), "V_deepseek": str(v_d),
        "undetected_deepseek": str(undet_d), "mean_openai_priced": str(mean_o),
        "est_gap_usd": str(est_gap),
        "sensitivity_p_0.03": str(v_o * (1 - s) * Decimal("0.03") * mean_o),
        "sensitivity_p_0.08": str(v_o * (1 - s) * Decimal("0.08") * mean_o)}

    # ---- 6. ledgers ----
    L3L = ledger(LIVE3_DB)
    L2L = ledger(LIVE2_DB)
    out["live3_ledger"] = {k: (str(v) if isinstance(v, Decimal) else v)
                           for k, v in L3L.items() if k in
                           ("rows", "reserve_sum", "settle_sum", "release_sum", "held_total", "held_nonzero")}
    out["live3_ledger"]["settlement_rows"] = len(L3L["settled"])
    out["live3_ledger"]["reservation_rows"] = len(L3L["reserved"])
    out["live3_ledger"]["reservations_without_settlement"] = len([r for r in L3L["reserved"] if r not in L3L["settled"]])
    out["live2_ledger"] = {k: (str(v) if isinstance(v, Decimal) else v)
                           for k, v in L2L.items() if k in
                           ("rows", "reserve_sum", "settle_sum", "release_sum", "held_total", "held_nonzero")}
    out["live2_ledger"]["settlement_rows"] = len(L2L["settled"])
    out["live2_ledger"]["reservation_rows"] = len(L2L["reserved"])
    out["live2_ledger"]["reservations_without_settlement"] = len([r for r in L2L["reserved"] if r not in L2L["settled"]])

    # live3: which unknown-cost runs does live3 held cover?
    # held per rid for rids on unknown-cost records (fresh only, live3 ledger)
    unk_rids = [rid for _, _, _, rids in L3["unknown"] for rid in rids]
    out["held_coverage_live3"] = {
        "unknown_rids": len(unk_rids),
        "unknown_rids_in_live3_ledger_held": sum(1 for rid in unk_rids if rid in L3L["held"]),
        "held_sum_over_unknown_rids_live3_ledger": str(sum((L3L["held"].get(rid, Decimal("0")) for rid in unk_rids), Decimal("0"))),
        "unknown_rids_in_live2_ledger_held": sum(1 for rid in unk_rids if rid in L2L["held"]),
        "held_sum_over_unknown_rids_live2_ledger": str(sum((L2L["held"].get(rid, Decimal("0")) for rid in unk_rids), Decimal("0"))),
        "unknown_rids_in_no_ledger": sum(1 for rid in unk_rids if rid not in L3L["held"] and rid not in L2L["held"]),
        "live3_held_total": str(L3L["held_total"]),
    }
    # live3 reservations without settlement: where are those rids in JSONL?
    priced_rids = set(priced)
    nosettle3 = [r for r in L3L["reserved"] if r not in L3L["settled"]]
    out["live3_unsettled_reservations"] = {
        "n": len(nosettle3),
        "held_sum": str(sum((L3L["held"].get(r, Decimal("0")) for r in nosettle3), Decimal("0"))),
        "in_jsonl_priced": sum(1 for r in nosettle3 if r in priced_rids),
        "on_unknown_cost_records": sum(1 for r in nosettle3 if r in set(unk_rids)),
        "absent_from_jsonl": sum(1 for r in nosettle3 if r not in priced_rids and r not in set(unk_rids)),
        "absent_list": [r for r in nosettle3 if r not in priced_rids and r not in set(unk_rids)][:20],
    }
    # live2: settlements not in live2 JSONL priced (orphan check) + reservations w/o settlement
    L2 = scan_jsonl(LIVE2_JSONL)
    priced2 = L2["priced"]
    out["live2_jsonl"] = {"records": L2["n_records"], "priced_attempts": len(priced2),
        "priced_sum": str(sum(priced2.values(), Decimal("0"))),
        "unknown_cost_runs": len(L2["unknown"])}
    l2_settle_only = [r for r in L2L["settled"] if r not in priced2]
    out["live2_ledger_only_settlements"] = {"n": len(l2_settle_only),
        "sum": str(sum((L2L["settled"][r] for r in l2_settle_only), Decimal("0")))}
    nosettle2 = [r for r in L2L["reserved"] if r not in L2L["settled"]]
    unk2_rids = {rid for _, _, _, rids in L2["unknown"] for rid in rids}
    # key of a live2 rid -> does the job appear in live3 JSONL (fresh, rerun in P1)?
    def key_of_rid(rid):
        pp = rid.split("-")
        # live2-{provider}-{task}-{condition}-r{repeat}-a{attempt}
        return f"{pp[1]}|{'-'.join(pp[2:-3])}|{pp[-3]}|{pp[-2][1:]}"
    live3_keys = set(L3["rec_provider"])
    absent2 = [r for r in nosettle2 if r not in priced2 and r not in unk2_rids]
    absent2_rerun_in_live3 = [r for r in absent2 if key_of_rid(r) in live3_keys]
    out["live2_unsettled_reservations"] = {
        "n": len(nosettle2),
        "held_sum": str(sum((L2L["held"].get(r, Decimal("0")) for r in nosettle2), Decimal("0"))),
        "in_live2_jsonl_priced": sum(1 for r in nosettle2 if r in priced2),
        "on_live2_unknown_cost_records": sum(1 for r in nosettle2 if r in unk2_rids),
        "absent_from_live2_jsonl": len(absent2),
        "absent_held_sum": str(sum((L2L["held"].get(r, Decimal("0")) for r in absent2), Decimal("0"))),
        "absent_rerun_in_live3": len(absent2_rerun_in_live3),
        "absent_rerun_in_live3_held_sum": str(sum((L2L["held"].get(r, Decimal("0")) for r in absent2_rerun_in_live3), Decimal("0"))),
        "absent_list": absent2[:20],
        "absent_rerun_list": absent2_rerun_in_live3[:20],
    }
    # live2 held for carried unknown-cost records in live3 JSONL (if any carried unknown)
    out["live2_held_for_live3_unknown"] = {
        "held_sum_live2_ledger_over_live3_unknown_rids": str(sum((L2L["held"].get(rid, Decimal("0")) for rid in unk_rids), Decimal("0"))),
    }

    # ---- 7. reconciled totals + additions ----
    first_total = d(out["attempt_ledger_csv"]["by_source_sum"]["ledger_settlement_first_attempt"]) \
        + d(out["attempt_ledger_csv"]["by_source_sum"]["ledger_settlement_single_call"])
    reconciled = d(out["jsonl"]["priced_sum"]) + first_total
    upper_r3 = d(out["r3_windows_replicated"]["upper_0.4398532"])
    held = d(out["live3_ledger"]["held_total"])
    out["totals"] = {
        "jsonl_priced": out["jsonl"]["priced_sum"],
        "first_attempt_rerun": out["attempt_ledger_csv"]["by_source_sum"]["ledger_settlement_first_attempt"],
        "orphan_single": out["attempt_ledger_csv"]["by_source_sum"]["ledger_settlement_single_call"],
        "first_attempt_total_0.0226454": str(first_total),
        "reconciled_12.1531821": str(reconciled),
        "r3_upper_0.4398532": str(upper_r3),
        "held_0.9551872": str(held),
        "add_12.1531821+0.4398532": str(reconciled + upper_r3),
        "add_+held_13.5482225": str(reconciled + upper_r3 + held),
        "B1_bound": str(b1),
        "add_12.1531821+B1": str(reconciled + b1),
        "add_12.1531821+B1+held": str(reconciled + b1 + held),
        "B0_bound": str(sum(priced.values(), Decimal("0"))),
        "add_12.1531821+B0+held": str(reconciled + sum(priced.values(), Decimal("0")) + held),
        "best_estimate_total": str(reconciled + d(out["best_estimate"]["est_gap_usd"])),
    }
    # live3_run.json / verdict cross-check
    run = json.load(open(W12 / "results/live3_run.json"))
    ver = json.load(open(W12 / "results/live3_verdict.json"))
    out["cross_check_live3_run_json"] = {
        "priced": run["totals"]["priced_cost_usd_list_price_estimate"],
        "reconciled": run["totals"]["reconciled_total_cost_usd"],
        "held": run["totals"]["held_total_usd"],
        "unknown": run["totals"]["unknown_cost_runs"],
        "ledger_settle_sum": run["ledger_check"]["settlement_sum_usd_live3_ledger"],
        "ledger_reserve_sum": run["ledger_check"]["reservation_sum_usd"],
        "ledger_release_sum": run["ledger_check"]["release_sum_usd"],
        "verdict": ver["verdict"], "verdict_held": ver["held_total_usd"],
        "verdict_unknown": ver["unknown_cost_runs"],
    }
    with open(R4 / "cost_recompute.json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
