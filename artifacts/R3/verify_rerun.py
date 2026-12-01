#!/usr/bin/env python3
"""R3 rerun verification: new live3 outputs vs pre-R3 backups.

Checks:
1. verdict is INCONCLUSIVE in both live3_run.json and live3_verdict.json.
2. strict_reading_verdict retained (INCONCLUSIVE) with its note.
3. Primary comparison numbers (observed mean diff + one-sided 95%
   lower bound) are BITWISE identical to the pre-R3 values.
4. Totals (priced, reconciled, held, unknown_cost_runs) unchanged.
5. Only the verdict dict (run.json) / verdict fields (verdict.json)
   differ; everything else in both files is identical to the backup.
Usage: python3 artifacts/R3/verify_rerun.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
R3 = ROOT / "artifacts" / "R3"
RES = ROOT / "artifacts" / "W12" / "results"

failures = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        failures.append(msg)


old_run = json.loads((R3 / "live3_run.json.pre-r3.bak").read_text())
new_run = json.loads((RES / "live3_run.json").read_text())
old_v = json.loads((R3 / "live3_verdict.json.pre-r3.bak").read_text())
new_v = json.loads((RES / "live3_verdict.json").read_text())

check(new_run["verdict"]["verdict"] == "INCONCLUSIVE",
      f"run.json verdict == INCONCLUSIVE (got {new_run['verdict']['verdict']})")
check(new_v["verdict"] == "INCONCLUSIVE",
      f"verdict.json verdict == INCONCLUSIVE (got {new_v['verdict']})")
check(new_run["verdict"]["strict_reading_verdict"] == "INCONCLUSIVE",
      "run.json strict_reading_verdict retained INCONCLUSIVE")
check(new_run["verdict"]["strict_reading_note"]
      == old_run["verdict"]["strict_reading_note"],
      "strict_reading_note unchanged")
check(new_v["strict_reading_verdict"] == "INCONCLUSIVE",
      "verdict.json strict_reading_verdict retained INCONCLUSIVE")
check(new_run["verdict"]["cost_complete"] is False,
      "run.json cost_complete still false")
check(new_run["verdict"]["live_cost_measured"] is False,
      "run.json live_cost_measured still false")
check(new_v.get("cost_complete") is False,
      "verdict.json now carries cost_complete=false")
check(new_v.get("live_cost_measured") is False,
      "verdict.json now carries live_cost_measured=false")
check(new_v.get("unknown_cost_runs") == 410,
      "verdict.json now carries unknown_cost_runs=410")
check(new_v.get("held_total_usd") == "0.9551872",
      "verdict.json now carries held_total_usd=0.9551872")
reason = new_run["verdict"]["reason"]
for frag in ("410 runs never got usage", "0.9551872", "CPAO partial",
             "invoice unknown", "Cost completeness is a necessary condition"):
    check(frag in reason, f"verdict reason contains {frag!r}")
check("live cost measured: reconciled" not in reason,
      "verdict reason no longer claims live cost measured")

for k in old_run["primary_comparisons"]:
    o, n = old_run["primary_comparisons"][k], new_run["primary_comparisons"][k]
    check(o["observed_mean_difference_pp"] == n["observed_mean_difference_pp"]
          and repr(o["observed_mean_difference_pp"])
          == repr(n["observed_mean_difference_pp"]),
          f"{k} observed_mean_difference_pp bitwise identical "
          f"({n['observed_mean_difference_pp']!r})")
    check(o["bootstrap_one_sided_95_lower_bound_pp"]
          == n["bootstrap_one_sided_95_lower_bound_pp"]
          and repr(o["bootstrap_one_sided_95_lower_bound_pp"])
          == repr(n["bootstrap_one_sided_95_lower_bound_pp"]),
          f"{k} bootstrap_one_sided_95_lower_bound_pp bitwise identical "
          f"({n['bootstrap_one_sided_95_lower_bound_pp']!r})")
    check(o["bootstrap_95ci_pp"] == n["bootstrap_95ci_pp"],
          f"{k} bootstrap_95ci_pp identical")
    check(o["p_value_holm_adjusted"] == n["p_value_holm_adjusted"],
          f"{k} p_value_holm_adjusted identical")

for k in old_run["totals"]:
    check(old_run["totals"][k] == new_run["totals"][k],
          f"totals.{k} unchanged ({new_run['totals'][k]!r})")

# Whole-file diff: only the verdict dict may differ in run.json.
run_diff_keys = [k for k in old_run
                 if old_run[k] != new_run[k]]
check(run_diff_keys == ["verdict"],
      f"run.json differs ONLY in 'verdict' (got {run_diff_keys})")
v_diff_keys = sorted(k for k in set(old_v) | set(new_v)
                     if old_v.get(k) != new_v.get(k))
check(v_diff_keys == ["cost_complete", "held_total_usd",
                      "live_cost_measured", "reason",
                      "unknown_cost_runs", "verdict"],
      f"verdict.json differs only in verdict fields (got {v_diff_keys})")

print()
if failures:
    print(f"{len(failures)} CHECK(S) FAILED")
    sys.exit(1)
print("ALL R3 RERUN CHECKS PASSED")
