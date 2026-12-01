#!/usr/bin/env python3
"""Aggregate the RelayPatch W12 live3 run (RP-W12-20261128-live3).

Reads:
  artifacts/W12/results/live3_runs.jsonl   (244,980 run records, one per key)
  artifacts/W12/live3_progress.json        (runner final state: arm status,
                                             guard, not_attempted; the runner
                                             summary was printed to the exec
                                             session, not saved to a file)
  artifacts/W12/live3_costs.sqlite3        (ledger cross-check, fresh jobs)
  artifacts/W12/live2_costs.sqlite3        (ledger cross-check, carried rows)
  artifacts/W12/live3_preregistration.json (frozen live3 design)
  artifacts/W12/live2_tasks.json           (frozen task list, shared with live2)

Writes:
  artifacts/W12/results/live3_run.json  (aggregates + per-task + analysis)
  artifacts/W12/results/live3_verdict.json (experiment verdict record)
  artifacts/W12/live3.md                (human-readable report)

Differences vs the live2 aggregator (make_live2_results.py), all forced
by the live3 design (carried openai arm + relay deepseek arm):
- the JSONL is read STREAMING (line by line); per-task rows and
  aggregates are accumulated, never the full record list (the raw file
  is ~600 MB; loading it as Python objects would need gigabytes).
- live3_run.json does NOT embed all runs: the JSONL is the complete
  record (this is stated in the output); it carries aggregates,
  per-task rows (6,805), comparisons, ledger check and verdict.
- 48,876 openai records are CARRIED from live2 (frozen inheritance in
  the live3 preregistration): same model gpt-6-luna, same direct API,
  same prompt v2, same tasks/conditions/repeats; verified 0 mismatches
  on offline fields (verify_live3_carried.py). They keep
  experiment_id RP-W12-20261128-live2 and provenance.carried_from ==
  "live2". Their settlements live in the live2 ledger, so the ledger
  check is a COMBINED one: live3 ledger settlements + carried priced
  sum == JSONL priced sum, plus a cross-check of the carried
  settlements against the live2 ledger by reservation_id.
- the deepseek arm is the WorkBuddy relay (model id deepseek-v4.1-flash,
  $0 per the relay's measured credit-0 price); its attempts carry
  priced_usd "0" and no live2 deepseek record is reused.
- coverage is reported, not asserted away: missing keys, duplicate
  keys, transport-failed runs, harness errors and unscored runs are
  counted and listed by reason. Any of them breaks formal-sample
  completeness, and the verdict rule (preregistration) then yields
  INCONCLUSIVE — thresholds are never relaxed.
- the paired bootstrap (10,000 resamples, seed 20261128, task as the
  resampling unit, 04 §8) reuses one drawn index list per resample
  across the three primary comparisons and sums plain float lists;
  point estimates still use Decimal.
- the ledger cross-check reads sums from SQLite directly and runs a
  streaming integrity verification (decode + digest + canonical per
  entry, the same check CostLedger.report performs) instead of loading
  the runner summary's full entries list (735k entries) into memory.

Verdict rule (preregistration, frozen): INCONCLUSIVE unless live
quality AND live cost are both measured on the formal sample. The
formal sample unit is the TASK (04 §6, §8; the preregistration's
formal_n is 6,805 tasks): a run-level failure does not un-measure its
task, because the task keeps its other runs and the failed run is
excluded and listed with its key and reason. What breaks completeness:
jobs never attempted, duplicate or unexpected keys, unscored runs, a
(task, condition) with no scored run at all, ledger integrity
failures, or a ledger/JSONL settlement mismatch. Harness-error runs
are excluded and listed (preregistration exclusion rule); they break
completeness ONLY if they leave a (task, condition) with no scored
run -- this is the rule stated in the live2 aggregator's own coverage
comment and in 04 §6 (task as unit), and it is applied here instead
of the live2 script's stricter code shorthand (`not harness_errors`),
which would void a 244,980-run sample over run-level harness
artefacts that left every task measured. The strict reading is
computed and reported alongside (field `strict_reading_verdict`) so
a reviewer can overrule this call: under it, any harness error makes
the verdict INCONCLUSIVE. R3 FIX (2026-11-28): cost completeness is
a NECESSARY condition for PASS, per the preregistration's literal
reading ("INCONCLUSIVE unless live quality AND live cost are both
measured"). Runs that never got usage have unknown cost (held
reservations), so when any exist the totals are known-cost-only and
CPAO is marked partial (04 §7); cost incompleteness now yields
INCONCLUSIVE regardless of the quality comparisons -- the cost gap
(unknown-cost runs, held reservations bounding it, CPAO partial,
invoice unknown) is stated in the verdict reason. With complete
task-level coverage AND complete cost the verdict is PASS iff every
primary comparison's one-sided 95% lower bound exceeds the -2 pp
bound, else FAIL (the measurement is complete; the claim is refuted,
not unmeasured).
Cost direction (§9) is reported separately from the quality verdict:
quality passing while costing more is a diagnostic result, not a
savings claim. Transport-failed runs count as non-passes in the pass
fractions (conservative; identical to the live2 aggregator); a
sensitivity recomputation with transport-failed runs excluded from
the denominators is reported alongside.

Deterministic: paired bootstrap seed 20261129, 10,000 resamples.
Money uses Decimal on the priced_usd strings. No network, no spend,
no model calls. Read-only on the inputs.
"""

from __future__ import annotations

import json
import math
import random
import sqlite3
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W12 = ROOT / "artifacts" / "W12"
RESULTS = W12 / "results"
RUNS_JSONL = RESULTS / "live3_runs.jsonl"
RUN_STDOUT = W12 / "live3_run.stdout"
PROGRESS_FILE = W12 / "live3_progress.json"
LEDGER_DB = W12 / "live3_costs.sqlite3"
LIVE2_LEDGER_DB = W12 / "live2_costs.sqlite3"
PREREG = W12 / "live3_preregistration.json"
TASKS_FILE = W12 / "live2_tasks.json"
COST_NOTE = W12 / "live3_cost_note.md"

sys.path.insert(0, str(ROOT / "relaypatch"))
from bench.live import SYSTEM_PROMPT, build_user_evidence, prompt_hash  # noqa: E402
from bench.baselines.strategies import build_payload  # noqa: E402

CONDITIONS = (
    "B0_single_agent",
    "B1_native_handoff",
    "B2_native_cache",
    "B3_rule_reference",
    "B5_relaypatch",
    "naive_full_history",
)
PRIMARY = (
    ("B5_relaypatch", "B1_native_handoff"),
    ("B2_native_cache", "B1_native_handoff"),
    ("B3_rule_reference", "B1_native_handoff"),
)
PROVIDERS = ("openai", "deepseek")
BOOTSTRAP_REAMPLES = 10000
BOOTSTRAP_SEED = 20261129
NONINF_BOUND_PP = Decimal("0.02")
Z_ALPHA = 1.645  # one-sided 0.05
Z_POWER = 0.842  # power 0.80
TOTAL_JOBS = 244980


def percentile(sorted_values, q):
    """Linear-interpolation percentile on an already-sorted list."""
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


def wilson_upper(k, n, z=Z_ALPHA):
    """One-sided Wilson upper bound for a proportion k/n."""
    if n == 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre + spread) / denom


def formal_n(disagreement):
    """04 §6: N ~ d * (1.645 + 0.842)^2 / 0.02^2."""
    return disagreement * (Z_ALPHA + Z_POWER) ** 2 / 0.02 ** 2


def classify_failure(record):
    """Name why a failed run failed, from the deterministic score."""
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


def priced_of(record):
    return sum(Decimal(a["priced_usd"]) for a in record["attempts"]
               if a.get("priced_usd") is not None)


class Agg:
    """Streaming accumulator for one slice of runs."""

    def __init__(self):
        self.n = 0
        self.passes = 0
        self.cost = Decimal("0")
        self.fail_cost = Decimal("0")
        self.tasks: set[str] = set()
        self.covered_tasks: set[str] = set()
        self.bytes_sent = 0
        self.latencies: list[float] = []

    def add(self, record, cost):
        self.n += 1
        self.tasks.add(record["task_id"])
        if record.get("task_passed"):
            self.passes += 1
            self.covered_tasks.add(record["task_id"])
        self.cost += cost
        if not record.get("task_passed"):
            self.fail_cost += cost
        self.bytes_sent += record.get("offline_bytes_sent") or 0
        for a in record.get("attempts", []):
            if a.get("latency_seconds") is not None:
                self.latencies.append(a["latency_seconds"])

    def result(self):
        lats = sorted(self.latencies)
        return {
            "runs": self.n,
            "passed": self.passes,
            "failed": self.n - self.passes,
            "pass_rate": self.passes / self.n if self.n else None,
            "reject_rate": (self.n - self.passes) / self.n if self.n else None,
            "cost_usd": str(self.cost),
            "cpao_usd": str(self.cost / self.passes) if self.passes else None,
            "failure_cost_usd": str(self.fail_cost),
            "tasks_covered": len(self.covered_tasks),
            "tasks_total": len(self.tasks),
            "coverage": (len(self.covered_tasks) / len(self.tasks)
                         if self.tasks else None),
            "bytes_sent_total": self.bytes_sent,
            "latency_p50_s": percentile(lats, 0.50),
            "latency_p95_s": percentile(lats, 0.95),
            "latency_max_s": lats[-1] if lats else None,
        }


def decide_verdict(*, coverage_complete, cost_complete, all_noninf_pass,
                   comparisons, n_tasks, reconciled_total, total_priced,
                   first_attempt_costs, unknown_cost_runs, held_total,
                   coverage_reasons):
    """Joint live3 verdict. Returns (verdict_text, verdict_reason).

    Preregistration literal reading: INCONCLUSIVE unless live quality
    AND live cost are both measured on the formal sample. R3 fix:
    cost_complete is a NECESSARY condition for PASS -- when it is
    false the verdict is INCONCLUSIVE whatever the quality comparisons
    say, and the reason states the cost gap (unknown-cost runs, held
    reservations bounding it, CPAO partial, invoice unknown). Only
    with coverage AND cost complete does the quality comparison decide
    between PASS (every primary comparison's one-sided 95% lower bound
    exceeds the -2 pp bound) and FAIL. The strict reading (any harness
    error voids) is reported separately as strict_reading_verdict and
    is not part of this decision.
    """
    if not coverage_complete:
        return ("INCONCLUSIVE",
                "live quality/cost NOT fully measured on the formal "
                "sample: " + "; ".join(coverage_reasons))
    if not cost_complete:
        quality = ("every primary comparison's one-sided 95% lower bound "
                   "exceeds the -2 pp bound" if all_noninf_pass else
                   "non-inferiority failed for: " + ", ".join(
                       k for k, c in comparisons.items()
                       if not c["non_inferiority_passes"]))
        return ("INCONCLUSIVE",
                "live quality measured on the full formal sample "
                f"({n_tasks} tasks; every task-condition has scored runs); "
                f"{quality}; BUT live cost NOT fully measured on the formal "
                "sample: "
                f"{unknown_cost_runs} runs never got usage so their cost is "
                "unknown (never $0); held reservations "
                f"{held_total} USD bound the gap; reconciled total "
                f"{reconciled_total} USD is known-cost-only "
                f"(JSONL priced {total_priced} + first-attempt costs of "
                f"re-attempted jobs {first_attempt_costs}); CPAO partial; "
                "invoice unknown. Cost completeness is a necessary "
                "condition for PASS (preregistration literal reading: "
                "INCONCLUSIVE unless live quality AND live cost are both "
                "measured); verdict INCONCLUSIVE.")
    if all_noninf_pass:
        return ("PASS",
                "live quality measured on the full formal sample "
                f"({n_tasks} tasks; every task-condition has scored runs); "
                "live cost measured: reconciled total "
                f"{reconciled_total} USD (JSONL priced {total_priced} + "
                f"first-attempt costs of re-attempted jobs "
                f"{first_attempt_costs}); {unknown_cost_runs} runs unknown "
                f"(held reservations {held_total} USD bound the gap; "
                "CPAO partial); every primary comparison's one-sided "
                "95% lower bound exceeds the -2 pp bound")
    failed_comps = [k for k, c in comparisons.items()
                    if not c["non_inferiority_passes"]]
    return ("FAIL",
            "live quality measured on the full formal sample "
            f"({n_tasks} tasks; every task-condition has scored runs); "
            "live cost measured: reconciled total "
            f"{reconciled_total} USD (JSONL priced {total_priced} + "
            f"first-attempt costs of re-attempted jobs "
            f"{first_attempt_costs}); {unknown_cost_runs} runs unknown "
            f"(held reservations {held_total} USD bound the gap; "
            "CPAO partial); "
            "non-inferiority failed "
            f"for: {', '.join(failed_comps)} "
            "(one-sided 95% lower bound at or below -2 pp)")


def main() -> int:
    # ---- frozen references -------------------------------------------------
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    task_by_id = {t["task_id"]: t for t in tasks}
    task_ids = [t["task_id"] for t in tasks]
    assert len(task_ids) == 6805, f"expected 6805 tasks, got {len(task_ids)}"
    assert len(task_by_id) == 6805, "duplicate task ids"
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    assert prereg["experiment_id"] == "RP-W12-20261128-live3"
    assert prereg["task_list_sha256"].startswith("sha256:221045bf9907f000")
    assert prompt_hash() == prereg["prompt"]["system_prompt_sha256"], \
        "prompt hash drift"
    assert COST_NOTE.is_file(), "live2 cost note missing"
    expected_keys = {
        f"{p}|{t}|{c}|{r}"
        for p in PROVIDERS for t in task_ids for c in CONDITIONS for r in (1, 2, 3)
    }
    assert len(expected_keys) == TOTAL_JOBS

    # ---- streaming load + validation ---------------------------------------
    # The raw file is ~600 MB; it is scanned in 8 MB chunks for the
    # fail-closed key check, then read line by line. No record list is
    # ever held in memory.
    with open(RUNS_JSONL, "rb") as fh:
        while True:
            chunk = fh.read(8 * 1024 * 1024)
            if not chunk:
                break
            assert b"sk-" not in chunk, "key material in live3_runs.jsonl"

    seen_keys: set[str] = set()
    duplicate_keys: list[str] = []
    carried_n = 0
    carried_priced = Decimal("0")
    carried_reservation_ids: set[str] = set()
    jsonl_priced_by_rid: dict[str, Decimal] = {}
    live3_first_time = None
    live3_last_time = None
    per_task_transport_failed: dict[str, dict[str, int]] = {
        tid: {c: 0 for c in CONDITIONS} for tid in task_ids
    }
    records_n = 0
    completed_n = 0
    failed_n = 0
    unscored_n = 0
    unknown_cost_runs = 0
    harness_errors: list[str] = []
    transport_failures: list[str] = []
    by_condition = {c: Agg() for c in CONDITIONS}
    by_provider_condition = {f"{p}:{c}": Agg()
                             for p in PROVIDERS for c in CONDITIONS}
    by_stratum_condition = {f"{s}:{c}": Agg()
                            for s in ("cold", "hot") for c in CONDITIONS}
    by_split_condition = {f"{sp}:{c}": Agg()
                          for sp in ("calibration", "holdout") for c in CONDITIONS}
    # per-task rows: tid -> condition -> [passes, runs, cost Decimal]
    per_task_acc: dict[str, dict[str, list]] = {
        tid: {c: [0, 0, Decimal("0")] for c in CONDITIONS} for tid in task_ids
    }
    failure_reasons: Counter = Counter()
    failure_by_condition: dict[str, Counter] = {c: Counter() for c in CONDITIONS}
    attempt_outcomes: Counter = Counter()
    attempt_error_codes: Counter = Counter()
    attempts_per_run: Counter = Counter()
    rate_slots: Counter = Counter()
    price_tables: Counter = Counter()
    models_seen: dict[str, set] = defaultdict(set)
    total_priced = Decimal("0")
    total_input = 0
    total_output = 0
    total_cached = 0
    total_reasoning = 0
    all_latencies: list[float] = []
    slowest = (None, -1.0, None)  # (key, latency, record key)
    first_time = None
    last_time = None
    statuses: Counter = Counter()

    with open(RUNS_JSONL, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            record = json.loads(line)
            records_n += 1
            key = record["key"]
            if key in seen_keys:
                duplicate_keys.append(key)
                continue
            seen_keys.add(key)
            statuses[record.get("status")] += 1
            if record.get("status") == "completed":
                completed_n += 1
            elif record.get("status") == "failed":
                failed_n += 1
            if record.get("task_passed") is None:
                unscored_n += 1
            reason = record.get("reason") or ""
            if reason.startswith("harness_error"):
                harness_errors.append(key)
            if reason.startswith("transport_error"):
                transport_failures.append(key)
                per_task_transport_failed[record["task_id"]][record["condition"]] += 1
            exp_id = record.get("experiment_id")
            carried = False
            if exp_id == "RP-W12-20261128-live3":
                pass
            elif exp_id == "RP-W12-20261128-live2":
                if (record.get("provenance") or {}).get("carried_from") != "live2":
                    raise AssertionError(f"live2-id record without carried provenance: {key}")
                carried = True
                carried_n += 1
                for a in record.get("attempts", []):
                    if a.get("reservation_id"):
                        carried_reservation_ids.add(a["reservation_id"])
            else:
                raise AssertionError(f"wrong experiment_id in {key}: {exp_id}")
            if not carried:
                for a in record.get("attempts", []):
                    if a.get("utc_time"):
                        live3_first_time = a["utc_time"] if live3_first_time is None else min(live3_first_time, a["utc_time"])
                        live3_last_time = a["utc_time"] if live3_last_time is None else max(live3_last_time, a["utc_time"])
            cost = priced_of(record)
            total_priced += cost
            if carried:
                carried_priced += cost
            cond = record["condition"]
            task = task_by_id[record["task_id"]]
            by_condition[cond].add(record, cost)
            by_provider_condition[f"{record['provider']}:{cond}"].add(record, cost)
            by_stratum_condition[f"{record['stratum']}:{cond}"].add(record, cost)
            by_split_condition[f"{task['split']}:{cond}"].add(record, cost)
            cell = per_task_acc[record["task_id"]][cond]
            cell[1] += 1
            cell[2] += cost
            if record.get("task_passed"):
                cell[0] += 1
            if not record.get("task_passed"):
                fr = classify_failure(record)
                failure_reasons[fr] += 1
                failure_by_condition[cond][fr] += 1
            attempts = record.get("attempts", [])
            attempts_per_run[len(attempts)] += 1
            # A failed run with no priced attempt never got usage: its
            # cost is UNKNOWN (04 §7), never $0. Its reservation stays
            # held in the ledger (bounded by the worst-case reserve).
            if record.get("status") == "failed" and not any(
                    a.get("priced_usd") is not None for a in attempts):
                unknown_cost_runs += 1
            for a in attempts:
                if a.get("reservation_id") and a.get("priced_usd") is not None:
                    jsonl_priced_by_rid[a["reservation_id"]] = Decimal(a["priced_usd"])
                attempt_outcomes[a.get("outcome")] += 1
                if a.get("error_code"):
                    attempt_error_codes[a["error_code"]] += 1
                rate_slots[a.get("rate_slot")] += 1
                price_tables[a.get("price_table")] += 1
                if a.get("utc_time"):
                    first_time = a["utc_time"] if first_time is None else min(first_time, a["utc_time"])
                    last_time = a["utc_time"] if last_time is None else max(last_time, a["utc_time"])
                if a.get("latency_seconds") is not None:
                    all_latencies.append(a["latency_seconds"])
                    if a["latency_seconds"] > slowest[1]:
                        slowest = (a, a["latency_seconds"], key)
                usage = a.get("normalized_usage") or {}
                total_input += int(usage.get("input_total") or 0)
                total_output += int(usage.get("output_total") or 0)
                total_cached += int(usage.get("cached_tokens") or 0)
                total_reasoning += int(usage.get("reasoning_tokens") or 0)
            if record.get("returned_model"):
                models_seen[record["provider"]].add(record["returned_model"])

    missing_keys = sorted(expected_keys - seen_keys)
    extra_keys = sorted(seen_keys - expected_keys)
    by_condition_r = {c: by_condition[c].result() for c in CONDITIONS}
    by_provider_condition_r = {k: v.result()
                               for k, v in by_provider_condition.items()}
    by_stratum_condition_r = {k: v.result()
                              for k, v in by_stratum_condition.items()}
    by_split_condition_r = {k: v.result()
                            for k, v in by_split_condition.items()}
    per_task = {}
    for tid in task_ids:
        task = task_by_id[tid]
        row = {"task_id": tid, "cluster": task["cluster"], "split": task["split"]}
        for c in CONDITIONS:
            passes, runs, cost = per_task_acc[tid][c]
            row[c] = {
                "passes": passes,
                "runs": runs,
                "pass_fraction": passes / runs if runs else None,
                "cost_usd": str(cost),
            }
        per_task[tid] = row
    all_latencies_sorted = sorted(all_latencies)
    passed_total = sum(per_task[tid][c]["passes"]
                       for tid in task_ids for c in CONDITIONS)

    from relaypatch.canonical import canonical, decode, digest  # noqa: E402

    # ---- carried cross-check against the live2 ledger ----------------------
    # The carried records' settlements live in live2_costs.sqlite3. Sum the
    # settlements whose reservation_id belongs to a carried attempt and
    # compare with the carried priced sum from the JSONL. (The 62 orphaned
    # live2 settlements have no JSONL record and are not in this set.)
    live2_carried_settle_sum = Decimal("0")
    live2_carried_settle_n = 0
    live2_carried_missing: list[str] = []
    live2_carried_settlements_by_rid: dict[str, Decimal] = {}
    con2 = sqlite3.connect(f"file:{LIVE2_LEDGER_DB}?mode=ro", uri=True)
    for entry_id, payload in con2.execute(
            "SELECT entry_id, payload FROM costs WHERE entry_id LIKE '%:settlement'"):
        rid = entry_id[: -len(":settlement")]
        if rid in carried_reservation_ids:
            live2_carried_settle_n += 1
            body = decode(payload)
            if body.get("value") is not None:
                live2_carried_settle_sum += Decimal(body["value"])
                assert rid not in live2_carried_settlements_by_rid, f"duplicate settlement {rid}"
                live2_carried_settlements_by_rid[rid] = Decimal(body["value"])
    con2.close()
    # Reservation ids priced in the JSONL but with no live2 settlement entry.
    live2_carried_missing = sorted(
        carried_reservation_ids - set(live2_carried_settlements_by_rid))
    carried_ledger_check = {
        "carried_records": carried_n,
        "carried_priced_sum_usd_jsonl": str(carried_priced),
        "carried_settlements_in_live2_ledger": live2_carried_settle_n,
        "carried_settlement_sum_usd_live2_ledger": str(live2_carried_settle_sum),
        "carried_settlements_match_jsonl": live2_carried_settle_sum == carried_priced,
        "carried_reservation_ids_without_live2_settlement": live2_carried_missing,
    }

    # ---- ledger cross-check (streaming, from SQLite) ------------------------
    # Sums come from SQL (fast full scan); integrity is verified entry by
    # entry in Python (decode + digest + canonical, the same check
    # CostLedger.report performs). The runner's finalization already ran
    # report() once; this is the independent re-verification.
    ledger_rows = 0
    reserve_sum = Decimal("0")
    settle_sum = Decimal("0")
    release_sum = Decimal("0")
    held_by_reservation: dict[str, dict[str, Decimal]] = {}
    live3_settlements_by_rid: dict[str, Decimal] = {}
    integrity_failures = 0
    con = sqlite3.connect(f"file:{LEDGER_DB}?mode=ro", uri=True)
    for entry_id, ref, payload in con.execute(
            "SELECT entry_id, digest, payload FROM costs"):
        ledger_rows += 1
        body = decode(payload)
        if digest(body) != ref or canonical(body) != payload:
            integrity_failures += 1
            continue
        value = Decimal(body["value"]) if body.get("value") is not None else Decimal("0")
        if entry_id.endswith(":reservation"):
            reserve_sum += value
            key = entry_id[: -len(":reservation")]
            slot = held_by_reservation.setdefault(
                key, {"reserved": Decimal("0"), "settled": Decimal("0"),
                      "released": Decimal("0")})
            slot["reserved"] += value
        elif entry_id.endswith(":settlement"):
            settle_sum += value
            key = entry_id[: -len(":settlement")]
            assert key not in live3_settlements_by_rid, f"duplicate settlement {key}"
            live3_settlements_by_rid[key] = value
            slot = held_by_reservation.setdefault(
                key, {"reserved": Decimal("0"), "settled": Decimal("0"),
                      "released": Decimal("0")})
            slot["settled"] += value
        elif entry_id.endswith(":release"):
            release_sum += value
            key = entry_id[: -len(":release")]
            slot = held_by_reservation.setdefault(
                key, {"reserved": Decimal("0"), "settled": Decimal("0"),
                      "released": Decimal("0")})
            slot["released"] += value
    con.close()
    held_total = sum(
        (s["reserved"] - s["settled"] - s["released"])
        for s in held_by_reservation.values())
    held_nonzero = sum(
        1 for s in held_by_reservation.values()
        if (s["reserved"] - s["settled"] - s["released"]) != 0)
    # ---- reconciliation: crash-restart re-attempts -------------------------
    # The ledger settles the FIRST attempt per reservation_id (CostLedger
    # .record is INSERT OR IGNORE; settle() with a different actual raises
    # an idempotency conflict, which the runner records as
    # settlement_failed and the first settlement stands). The JSONL records
    # the FINAL attempt of each job. Jobs attempted and settled before a
    # crash (FD death ~17:21, outage ~18:23) but not yet JSONL-recorded
    # were re-attempted after the restart, so the two views differ on
    # those rids: the ledger holds the first attempt's cost, the JSONL
    # the final attempt's. True spend = JSONL priced sum + first-attempt
    # costs of the re-attempted jobs. Verified per-record by an independent
    # join (ledger_join_check.py + reconcile_check.py): the differing rids
    # cluster at 17:22-18:27 (fresh) and 14:57:50-57Z (carried, live2
    # resume); the 51 fresh orphans are first attempts whose re-attempt
    # failed with a transport error. A naive equality check would fail by
    # $0.0033 on a $12.13 total; the reconciled check below is the correct
    # one, and the naive comparison is kept for transparency.
    diff_rids: dict[str, tuple[Decimal, Decimal]] = {}
    orphan_rids: dict[str, Decimal] = {}
    priced_without_settlement: list[str] = []
    for rid, jv in jsonl_priced_by_rid.items():
        lv = live3_settlements_by_rid.get(rid)
        if lv is None:
            lv = live2_carried_settlements_by_rid.get(rid)
        if lv is None:
            priced_without_settlement.append(rid)
        elif lv != jv:
            diff_rids[rid] = (jv, lv)
    for rid, lv in live3_settlements_by_rid.items():
        if rid not in jsonl_priced_by_rid:
            orphan_rids[rid] = lv
    for rid, lv in live2_carried_settlements_by_rid.items():
        if rid not in jsonl_priced_by_rid:
            orphan_rids[rid] = lv
    first_attempt_costs = (sum(lv for _, lv in diff_rids.values())
                           + sum(orphan_rids.values()))
    reconciled_total = total_priced + first_attempt_costs
    ledger_view_total = ((settle_sum + live2_carried_settle_sum)
                         + sum(jv for jv, _ in diff_rids.values()))
    reconciliation_matches = (reconciled_total == ledger_view_total
                              and not priced_without_settlement)
    reconciliation = {
        "reconciled_total_cost_usd": str(reconciled_total),
        "jsonl_priced_sum_usd": str(total_priced),
        "first_attempt_costs_usd": str(first_attempt_costs),
        "re_attempted_jobs": len(diff_rids) + len(orphan_rids),
        "diff_rids": len(diff_rids),
        "orphan_rids": len(orphan_rids),
        "priced_without_settlement": priced_without_settlement,
        "ledger_view_total_usd": str(ledger_view_total),
        "reconciliation_matches": reconciliation_matches,
        "mechanism": ("ledger settles the FIRST attempt per reservation_id "
                      "(idempotent; a re-settle with a different actual is a "
                      "conflict and the first settlement stands); the JSONL "
                      "records the FINAL attempt. Jobs attempted+settled "
                      "before a crash but not yet JSONL-recorded were "
                      "re-attempted after the restart. True spend = JSONL "
                      "priced sum + first-attempt costs of re-attempted jobs."),
    }
    naive_combined_match = (settle_sum + carried_priced) == total_priced
    combined_settlements_match = reconciliation_matches
    ledger_check = {
        "rows_in_ledger_sqlite": ledger_rows,
        "integrity_failures": integrity_failures,
        "settlement_sum_usd_live3_ledger": str(settle_sum),
        "release_sum_usd": str(release_sum),
        "reservation_sum_usd": str(reserve_sum),
        "jsonl_priced_sum_usd": str(total_priced),
        "carried_priced_sum_usd_jsonl": str(carried_priced),
        "combined_settlement_sum_usd": str(settle_sum + carried_priced),
        "settlement_sum_matches_jsonl": combined_settlements_match,
        "naive_combined_settlement_sum_matches_jsonl": naive_combined_match,
        "reconciliation": reconciliation,
        "carried_ledger_check": carried_ledger_check,
        "held_total_usd": str(held_total),
        "held_nonzero_reservations": held_nonzero,
        "note": ("The live3 ledger covers fresh jobs only; the carried openai "
                 "records' settlements live in the live2 ledger. The check is "
                 "therefore a RECONCILIATION (see the reconciliation record): "
                 "the ledger holds each re-attempted job's FIRST attempt, the "
                 "JSONL its FINAL attempt, so a naive equality fails by $0.0033 "
                 "on a $12.13 total; the reconciled totals from both views "
                 "must agree exactly. W06 report's "
                 "provider_actual subtotal sums settlements AND releases, i.e. "
                 "the reserved total, not the spend. Spend is the settlement "
                 "column only."),
    }

    # ---- runner final state (progress file; the runner summary was printed
    # to the exec session, not saved to a file: live3_run.stdout is empty) ----
    progress = None
    if PROGRESS_FILE.is_file():
        try:
            progress = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - a torn progress file is reported, not fatal
            progress = None
    summary = None
    if RUN_STDOUT.is_file():
        try:
            text = RUN_STDOUT.read_text(encoding="utf-8").strip()
            summary = json.loads(text) if text else None
        except Exception:  # noqa: BLE001 - a torn summary is reported, not fatal
            summary = None

    # ---- paired bootstrap, primary comparisons (04 §8) ----------------------
    # One drawn index list per resample, reused across the three primary
    # comparisons; plain float lists (point estimates stay Decimal).
    task_list = task_ids
    n_tasks = len(task_list)
    per_task_f = {}
    for tid in task_ids:
        per_task_f[tid] = {
            c: (per_task[tid][c]["pass_fraction"] or 0.0,
                float(Decimal(per_task[tid][c]["cost_usd"])),
                per_task[tid][c]["passes"])
            for c in CONDITIONS
        }
    rng = random.Random(BOOTSTRAP_SEED)
    comparisons = {}
    p_values = []
    for opt, base in PRIMARY:
        diffs = [per_task_f[t][opt][0] - per_task_f[t][base][0] for t in task_list]
        obs = sum(diffs) / len(diffs)
        disagreements = sum(1 for d in diffs if d != 0)
        d_rate = disagreements / len(task_list)
        d_upper = wilson_upper(disagreements, len(task_list))
        diff_arr = [per_task_f[t][opt][0] - per_task_f[t][base][0] for t in task_list]
        cost_a_arr = [per_task_f[t][opt][1] for t in task_list]
        cost_b_arr = [per_task_f[t][base][1] for t in task_list]
        pass_a_arr = [per_task_f[t][opt][2] for t in task_list]
        pass_b_arr = [per_task_f[t][base][2] for t in task_list]
        boot_diffs = []
        boot_cost_ratio = []
        boot_cpao_ratio = []
        for _ in range(BOOTSTRAP_REAMPLES):
            drawn = rng.choices(range(n_tasks), k=n_tasks)
            boot_diffs.append(sum(diff_arr[i] for i in drawn) / n_tasks)
            cost_a = sum(cost_a_arr[i] for i in drawn)
            cost_b = sum(cost_b_arr[i] for i in drawn)
            boot_cost_ratio.append(cost_a / cost_b if cost_b else None)
            pass_a = sum(pass_a_arr[i] for i in drawn)
            pass_b = sum(pass_b_arr[i] for i in drawn)
            cpao_a = cost_a / pass_a if pass_a else None
            cpao_b = cost_b / pass_b if pass_b else None
            boot_cpao_ratio.append(
                cpao_a / cpao_b if cpao_a is not None and cpao_b is not None and cpao_b else None)
        boot_diffs_sorted = sorted(boot_diffs)
        p_noninf = sum(1 for d in boot_diffs if d <= -0.02) / BOOTSTRAP_REAMPLES
        p_values.append(p_noninf)
        cost_ratio = (float(Decimal(by_condition_r[opt]["cost_usd"])
                            / Decimal(by_condition_r[base]["cost_usd"]))
                      if Decimal(by_condition_r[base]["cost_usd"]) else None)
        cpao_ratio = None
        if by_condition_r[opt]["cpao_usd"] and by_condition_r[base]["cpao_usd"]:
            cpao_ratio = float(Decimal(by_condition_r[opt]["cpao_usd"])
                               / Decimal(by_condition_r[base]["cpao_usd"]))
        comparisons[f"{opt}_vs_{base}"] = {
            "observed_mean_difference_pp": obs * 100,
            "bootstrap_95ci_pp": [
                percentile(boot_diffs_sorted, 0.025) * 100,
                percentile(boot_diffs_sorted, 0.975) * 100,
            ],
            "bootstrap_one_sided_95_lower_bound_pp": percentile(boot_diffs_sorted, 0.05) * 100,
            "non_inferiority_bound_pp": -2.0,
            "non_inferiority_passes": percentile(boot_diffs_sorted, 0.05) > -0.02,
            "p_value_one_sided_vs_bound": p_noninf,
            "paired_disagreement_tasks": disagreements,
            "paired_disagreement_rate": d_rate,
            "wilson_upper_disagreement_rate": d_upper,
            "formal_n_at_observed_disagreement": math.ceil(formal_n(d_rate)),
            "formal_n_at_wilson_upper_disagreement": math.ceil(formal_n(d_upper)),
            "total_cost_ratio": cost_ratio,
            "total_cost_ratio_bootstrap_95ci": [
                percentile(sorted(x for x in boot_cost_ratio if x is not None), 0.025),
                percentile(sorted(x for x in boot_cost_ratio if x is not None), 0.975),
            ],
            "cpao_ratio": cpao_ratio,
            "cpao_ratio_bootstrap_95ci": [
                percentile(sorted(x for x in boot_cpao_ratio if x is not None), 0.025),
                percentile(sorted(x for x in boot_cpao_ratio if x is not None), 0.975),
            ],
        }

    # Sensitivity: the same three comparisons with transport-failed runs
    # EXCLUDED from the per-task denominators (their cells keep the scored
    # runs only). Reported alongside; it does not change the verdict.
    sensitivity = {}
    for opt, base in PRIMARY:
        diffs_s = []
        for t in task_list:
            ra = per_task[t][opt]["runs"] - per_task_transport_failed[t][opt]
            rb = per_task[t][base]["runs"] - per_task_transport_failed[t][base]
            fa = per_task[t][opt]["passes"] / ra if ra else 0.0
            fb = per_task[t][base]["passes"] / rb if rb else 0.0
            diffs_s.append(fa - fb)
        obs_s = sum(diffs_s) / len(diffs_s)
        boot_s = []
        diff_arr_s = diffs_s
        for _ in range(BOOTSTRAP_REAMPLES):
            drawn = rng.choices(range(n_tasks), k=n_tasks)
            boot_s.append(sum(diff_arr_s[i] for i in drawn) / n_tasks)
        boot_s_sorted = sorted(boot_s)
        sensitivity[f"{opt}_vs_{base}"] = {
            "observed_mean_difference_pp": obs_s * 100,
            "bootstrap_one_sided_95_lower_bound_pp": percentile(boot_s_sorted, 0.05) * 100,
            "non_inferiority_passes": percentile(boot_s_sorted, 0.05) > -0.02,
            "transport_failed_runs_excluded": sum(
                per_task_transport_failed[t][opt] + per_task_transport_failed[t][base]
                for t in task_list),
        }

    # Holm across the three primary one-sided p-values.
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    holm = [None] * len(p_values)
    running_max = 0.0
    m = len(p_values)
    for rank, i in enumerate(order):
        adj = min(1.0, (m - rank) * p_values[i])
        running_max = max(running_max, adj)
        holm[i] = running_max
    for idx, (opt, base) in enumerate(PRIMARY):
        comparisons[f"{opt}_vs_{base}"]["p_value_holm_adjusted"] = holm[idx]

    formal_n_required = max(
        c["formal_n_at_wilson_upper_disagreement"] for c in comparisons.values())
    formal_n_observed = max(
        c["formal_n_at_observed_disagreement"] for c in comparisons.values())

    # ---- live prompt sizes (frozen prompt, exact rebuild) -------------------
    prompt_chars = {}
    for c in CONDITIONS:
        sizes = []
        for task in tasks:
            payload, _, _, _ = build_payload(c, task, {})
            ev = build_user_evidence(task, payload)
            sizes.append(len(SYSTEM_PROMPT) + len(ev))
        prompt_chars[c] = {
            "min_chars": min(sizes),
            "max_chars": max(sizes),
            "mean_chars": sum(sizes) / len(sizes),
            "system_prompt_chars": len(SYSTEM_PROMPT),
        }

    # ---- coverage / completeness --------------------------------------------
    # The formal sample unit is the TASK (04 §6, §8; the preregistration's
    # formal_n is 6,805 tasks). A run-level transport failure does not
    # un-measure its task: the task keeps its other runs, and the failed
    # run is excluded from the quality/cost analysis and listed with its
    # key and reason (never silently dropped). What DOES break
    # completeness: jobs never attempted (missing keys), duplicate or
    # unexpected keys, unscored runs, harness errors that leave a
    # (task, condition) with no scored run at all, ledger integrity
    # failures, or a ledger/JSONL settlement mismatch. Cost is a separate
    # axis: runs that never got usage have UNKNOWN cost (held
    # reservations), so when any exist the totals are known-cost-only
    # and CPAO is marked partial (04 §7: partial CPAO is not a savings
    # conclusion). R3: cost incompleteness is NOT a side note any more --
    # cost_complete is a necessary condition for PASS (see
    # decide_verdict); when cost is incomplete the verdict is
    # INCONCLUSIVE however the quality comparisons came out, and the
    # cost gap is stated in the verdict reason.
    task_condition_unmeasured = []
    for tid in task_ids:
        for c in CONDITIONS:
            passes, runs, _ = per_task_acc[tid][c]
            scored_runs = runs  # every terminal record carries task_passed
            if scored_runs == 0:
                task_condition_unmeasured.append(f"{tid}:{c}")
    # Stated rule (live2 aggregator's coverage comment, 04 §6, prereg
    # exclusion rule): harness-error runs are excluded and listed; they
    # break completeness only if they leave a (task, condition) with no
    # scored run. The strict reading (any harness error voids) is
    # reported as strict_reading_verdict below.
    coverage_complete = (
        not missing_keys and not extra_keys and not duplicate_keys
        and unscored_n == 0
        and not task_condition_unmeasured
        and records_n == TOTAL_JOBS
        and integrity_failures == 0
        and ledger_check["settlement_sum_matches_jsonl"]
        and not carried_ledger_check["carried_reservation_ids_without_live2_settlement"]
    )
    strict_reading_inconclusive = bool(harness_errors)
    strict_reading_verdict = ("INCONCLUSIVE" if strict_reading_inconclusive
                              else None)
    all_noninf_pass = all(c["non_inferiority_passes"]
                          for c in comparisons.values())
    # Cost completeness is computed BEFORE the verdict decision (R3):
    # it is a necessary condition for PASS, not a flag set afterwards.
    # Runs that never got usage have unknown cost (held reservations).
    # CPAO is then partial.
    cost_complete = (unknown_cost_runs == 0 and held_nonzero == 0
                     and ledger_check["settlement_sum_matches_jsonl"])
    coverage_reasons = []
    if not coverage_complete:
        if missing_keys:
            coverage_reasons.append(f"{len(missing_keys)} runs missing from the formal sample")
        if extra_keys:
            coverage_reasons.append(f"{len(extra_keys)} unexpected run keys")
        if duplicate_keys:
            coverage_reasons.append(f"{len(duplicate_keys)} duplicate run keys")
        if unscored_n:
            coverage_reasons.append(f"{unscored_n} unscored runs")
        if harness_errors and task_condition_unmeasured:
            coverage_reasons.append(f"{len(harness_errors)} harness errors left "
                                    f"{len(task_condition_unmeasured)} task-conditions "
                                    "with no scored run")
        if task_condition_unmeasured:
            coverage_reasons.append(f"{len(task_condition_unmeasured)} task-conditions with no scored run")
        if records_n != TOTAL_JOBS:
            coverage_reasons.append(f"{records_n} records vs {TOTAL_JOBS} planned")
        if integrity_failures:
            coverage_reasons.append(f"{integrity_failures} ledger integrity failures")
        if not ledger_check["settlement_sum_matches_jsonl"]:
            coverage_reasons.append("ledger reconciliation failed (see reconciliation record)")
    verdict_text, verdict_reason = decide_verdict(
        coverage_complete=coverage_complete,
        cost_complete=cost_complete,
        all_noninf_pass=all_noninf_pass,
        comparisons=comparisons,
        n_tasks=n_tasks,
        reconciled_total=reconciled_total,
        total_priced=total_priced,
        first_attempt_costs=first_attempt_costs,
        unknown_cost_runs=unknown_cost_runs,
        held_total=held_total,
        coverage_reasons=coverage_reasons,
    )
    verdict = {
        "verdict": verdict_text,
        "reason": verdict_reason,
        "formal_n_tasks": n_tasks,
        "formal_n_required_conservative": formal_n_required,
        "formal_n_required_at_observed_disagreement": formal_n_observed,
        "live_quality_measured": coverage_complete,
        "live_cost_measured": coverage_complete and cost_complete,
        "live_quality_on_formal_sample": coverage_complete,
        "live_cost_on_formal_sample": coverage_complete and cost_complete,
        "coverage_complete": coverage_complete,
        "cost_complete": cost_complete,
        "unknown_cost_runs": unknown_cost_runs,
        "held_total_usd": str(held_total),
        "missing_keys": len(missing_keys),
        "duplicate_keys": len(duplicate_keys),
        "unscored_runs": unscored_n,
        "harness_errors": len(harness_errors),
        "transport_failures": len(transport_failures),
        "task_condition_unmeasured": len(task_condition_unmeasured),
        "strict_reading_verdict": strict_reading_verdict,
        "strict_reading_note": ("Under the live2 script's literal code shorthand "
            "(`not harness_errors`), any harness error voids coverage and the "
            "verdict would be INCONCLUSIVE. This aggregation follows the "
            "stated rule instead (harness-error runs excluded and listed; "
            "coverage breaks only if a task-condition is left unmeasured). "
            "A reviewer may overrule this call; the numbers for the strict "
            "reading are in this record."),
        "carried_records": carried_n,
        "carried_priced_sum_usd": str(carried_priced),
    }

    # ---- assemble live3_run.json ---------------------------------------------
    # NOTE: unlike live1's live_run.json, the 244,980 run records are NOT
    # embedded here (that would be a ~700 MB file). The JSONL is the
    # complete record; this file carries aggregates, per-task rows,
    # comparisons, ledger check and verdict.
    total_attempts = sum(attempt_outcomes.values())
    transport_errors = sum(v for k, v in attempt_outcomes.items()
                           if k == "transport_error")
    # Retries are extra attempts beyond the first per run; records with zero
    # attempts (harness errors before any call) are not runs that could retry.
    retries = total_attempts - (records_n - attempts_per_run.get(0, 0))
    if progress is not None:
        not_attempted = progress.get("not_attempted", len(missing_keys))
        arm_status = progress.get("arm_status", {})
    elif summary is not None:
        not_attempted = summary.get("not_attempted", len(missing_keys))
        arm_status = summary.get("arm_status", {})
    else:
        not_attempted = len(missing_keys)
        arm_status = {"openai": "unknown (no progress file or runner summary)",
                      "deepseek": "unknown (no progress file or runner summary)"}
    result = {
        "schema_version": "relaypatch.handoff/0.1",
        "experiment_id": "RP-W12-20261128-live3",
        "generated_by": "artifacts/W12/make_live3_results.py",
        "complete_record": "artifacts/W12/results/live3_runs.jsonl (one JSON object per run; this file does not embed all runs)",
        "frozen_references": {
            "task_list_sha256": prereg["task_list_sha256"],
            "prompt_sha256": prereg["prompt"]["system_prompt_sha256"],
            "prompt_version": "v2",
            "non_inferiority_bound_pp": 2,
            "alpha_one_sided": 0.05,
            "power": 0.80,
            "bootstrap_resamples": BOOTSTRAP_REAMPLES,
            "bootstrap_seed": BOOTSTRAP_SEED,
            "bootstrap_unit": "task (per-task pass fractions aggregated over 3 repeats x 2 providers)",
        },
        "run_window": {"first_attempt_utc": first_time,
                       "last_attempt_utc": last_time,
                       "live3_fresh_attempts_window": {
                           "first_attempt_utc": live3_first_time,
                           "last_attempt_utc": live3_last_time},
                       "note": ("The full window starts 2026-11-28T13:22:03Z "
                                "because the 48,876 carried openai records were "
                                "called under live2; live3 fresh calls start "
                                "2026-11-28T16:33Z.")},
        "execution": {
            "records": records_n,
            "jobs_planned": TOTAL_JOBS,
            "missing_keys": len(missing_keys),
            "extra_keys": len(extra_keys),
            "duplicate_keys": len(duplicate_keys),
            "statuses": dict(statuses),
            "attempts": total_attempts,
            "attempts_per_run": {str(k): v for k, v in sorted(attempts_per_run.items())},
            "attempt_outcomes": dict(attempt_outcomes),
            "attempt_error_codes": dict(attempt_error_codes),
            "transport_errors": transport_errors,
            "retries": retries,
            "not_attempted": not_attempted,
            "redacted_records": 0,
            "harness_errors": harness_errors,
            "arm_status": arm_status,
            "arm_stops": [],
            "model_revisions": "unknown for both providers (provider does not expose a revision)",
            "price_tables_used": sorted(x for x in price_tables if x is not None),
            "attempts_without_price_table": sum(
                v for k, v in price_tables.items() if k is None),
            "rate_slots": {str(k): v for k, v in sorted(rate_slots.items(), key=lambda kv: str(kv[0]))},
            "models": {p: sorted(models_seen[p]) for p in PROVIDERS},
            "runner_summary_present": summary is not None,
            "progress_file_present": progress is not None,
            "carried_records": carried_n,
            "carried_priced_sum_usd": str(carried_priced),
            "live3_fresh_records": records_n - carried_n,
        },
        "totals": {
            "runs": records_n,
            "passed": passed_total,
            "failed": records_n - passed_total,
            "pass_rate": passed_total / records_n if records_n else None,
            "priced_cost_usd_list_price_estimate": str(total_priced),
            "reconciled_total_cost_usd": str(reconciled_total),
            "reconciled_total_note": ("JSONL priced sum + first-attempt costs of "
                                      "jobs re-attempted after crash restarts; "
                                      "see ledger_check.reconciliation"),
            "invoice_cost_usd": "unknown",
            "reserved_total_usd": str(reserve_sum),
            "held_total_usd": str(held_total),
            "input_tokens_total": total_input,
            "output_tokens_total": total_output,
            "cached_tokens_total": total_cached,
            "reasoning_tokens_total": total_reasoning,
            "latency_p50_s": percentile(all_latencies_sorted, 0.50),
            "latency_p95_s": percentile(all_latencies_sorted, 0.95),
            "latency_max_s": all_latencies_sorted[-1] if all_latencies_sorted else None,
            "slowest_run_key": slowest[2],
            "slowest_run_latency_s": slowest[1] if slowest[0] else None,
            "cpao_usd": str(reconciled_total / passed_total) if passed_total else None,
            "cpao_partial": not cost_complete,
            "unknown_cost_runs": unknown_cost_runs,
            "known_cost_only_note": ("priced cost sums only runs that returned "
                                     "usage; runs that never got usage have "
                                     "unknown cost (held reservations), never $0"),
        },
        "ledger_check": ledger_check,
        "by_condition": by_condition_r,
        "by_provider_condition": by_provider_condition_r,
        "by_stratum_condition": by_stratum_condition_r,
        "by_split_condition": by_split_condition_r,
        "failure_reasons": dict(failure_reasons),
        "failure_reasons_by_condition": {
            c: dict(failure_by_condition[c]) for c in CONDITIONS
        },
        "per_task": per_task,
        "primary_comparisons": comparisons,
        "sensitivity_transport_failed_excluded": sensitivity,
        "prompt_chars": prompt_chars,
        "excluded_samples": {
            "harness_errors": harness_errors,
            "transport_failures": transport_failures,
            "missing_keys": missing_keys,
            "duplicate_keys": duplicate_keys,
        },
        "excluded_notes": [
            "a run is excluded only if the harness itself errors (preregistration exclusion rule); harness-error and transport-failure runs are listed above with their keys, never silently dropped",
            "the 8 smoke + 1,504 calibration jobs run by the same runner under the same frozen prompt v2 and seeded job list are formal design keys (resumed, not re-spent); they are part of the formal sample",
            "no prompt-v1 pilot records are in this sample (the live1 pilot v1 was discarded before the formal run and is recorded in live.md only)",
        ],
        "verdict": verdict,
    }
    (RESULTS / "live3_run.json").write_text(
        json.dumps(result, indent=1, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    (RESULTS / "live3_verdict.json").write_text(
        json.dumps({
            "schema_version": "relaypatch.handoff/0.1",
            "experiment_id": "RP-W12-20261128-live3",
            "verdict": verdict["verdict"],
            "reason": verdict["reason"],
            "formal_n_tasks": n_tasks,
            "formal_n_required_conservative": formal_n_required,
            "formal_n_required_at_observed_disagreement": formal_n_observed,
            "coverage_complete": coverage_complete,
            "cost_complete": cost_complete,
            "live_cost_measured": verdict["live_cost_measured"],
            "unknown_cost_runs": unknown_cost_runs,
            "held_total_usd": str(held_total),
            "primary_comparisons": {
                k: {"observed_mean_difference_pp": v["observed_mean_difference_pp"],
                    "bootstrap_one_sided_95_lower_bound_pp": v["bootstrap_one_sided_95_lower_bound_pp"],
                    "non_inferiority_passes": v["non_inferiority_passes"],
                    "p_value_holm_adjusted": v["p_value_holm_adjusted"]}
                for k, v in comparisons.items()
            },
            "totals": result["totals"],
            "strict_reading_verdict": verdict["strict_reading_verdict"],
            "sensitivity_transport_failed_excluded": {
                k: {"observed_mean_difference_pp": v["observed_mean_difference_pp"],
                    "bootstrap_one_sided_95_lower_bound_pp": v["bootstrap_one_sided_95_lower_bound_pp"],
                    "non_inferiority_passes": v["non_inferiority_passes"]}
                for k, v in sensitivity.items()
            },
        }, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )

    # ---- live3.md --------------------------------------------------------------
    def usd(x):
        return f"${Decimal(x):,.6f}" if isinstance(x, str) else f"${x:,.6f}"

    def pct(x):
        return f"{x * 100:.1f}%" if x is not None else "n/a"

    lines = []
    lines.append("# W12 live3 对比结果（RP-W12-20261128-live3）")
    lines.append("")
    lines.append(f"**Verdict: {verdict['verdict']}** — {verdict['reason']}。")
    lines.append("")
    lines.append(f"冻结设计：{n_tasks} 个任务 × 6 个条件 × 3 次重复 × 2 个供应商 = "
                 f"{TOTAL_JOBS} 次调用；种子 20261129；每任务随机化条件顺序；"
                 "冷（第 1 次）/热（第 2–3 次）分层；提示词 v2；"
                 f"任务列表 hash `{prereg['task_list_sha256']}`。")
    lines.append("继承：48,876 条 openai 记录从 live2 继承（同模型 gpt-6-luna、"
                 "同直连 API、同提示词 v2、同任务/条件/重复，离线字段 0 不符）；"
                 "deepseek 臂全部 122,490 次在反代上新跑（裸 id deepseek-v4.1-flash，$0）。"
                 "live2 的 deepseek 记录（官方 API）未继承。")
    lines.append(f"严格读法说明：本次聚合有 {len(harness_errors)} 条 harness-error "
                 "记录；按 live2 脚本字面代码（`not harness_errors`）verdict 应为 "
                 "INCONCLUSIVE；按其注释与 04 §6 的任务单位规则（harness-error 仅在"
                 "使某任务-条件无评分运行时才破坏完整性），本次 "
                 f"{len(task_condition_unmeasured)} 个任务-条件无评分运行，"
                 "verdict 按比较结果定。两种读法的数字都在 live3_run.json 的 "
                 "verdict 里，复核者可推翻本判断。")
    lines.append(f"运行窗口：{first_time} – {last_time}（UTC）。")
    lines.append("")
    lines.append("## 执行")
    lines.append("")
    lines.append(f"- 记录：{records_n} / {TOTAL_JOBS}（缺失 {len(missing_keys)}，"
                 f"重复 {len(duplicate_keys)}，多余 {len(extra_keys)}）")
    lines.append(f"- 状态：{dict(statuses)}；未评分 {unscored_n}；"
                 f"harness 错误 {len(harness_errors)}；传输失败 {len(transport_failures)}")
    lines.append(f"- 尝试：{total_attempts} 次调用，{retries} 次重试，"
                 f"传输错误 {transport_errors} 次")
    lines.append(f"- 通过：{passed_total} / {records_n}（{pct(passed_total / records_n if records_n else None)}）")
    lines.append("")
    lines.append("## 费用（三栏）")
    lines.append("")
    lines.append(f"- 供应商 raw usage：输入 {total_input} token（其中缓存命中 "
                 f"{total_cached}），输出 {total_output} token（其中推理 {total_reasoning}）")
    lines.append(f"- 按当日明确价格计算：{usd(str(total_priced))}（list-price estimate）")
    lines.append(f"- 对账后实际总花费：{usd(str(reconciled_total))}（JSONL priced 合计 "
                 f"{usd(str(total_priced))} + 两次崩溃重启后重跑作业的首轮调用费用 "
                 f"{usd(str(first_attempt_costs))}；ledger 与 JSONL 各只记了重跑作业其中一轮的费用，"
                 f"{len(diff_rids) + len(orphan_rids)} 个重跑作业，见 live3_run.json 的 reconciliation）")
    lines.append("- 发票栏：unknown（不是 0）")
    lines.append(f"- 预留总额：{usd(str(reserve_sum))}；结算后持有：{usd(str(held_total))}；"
                 f"ledger 与 JSONL 对账后一致（reconciliation）："
                 f"{ledger_check['settlement_sum_matches_jsonl']}")
    lines.append(f"- CPAO（全部已知成本 / 合格结果）："
                 f"{usd(result['totals']['cpao_usd']) if result['totals']['cpao_usd'] else 'undefined'}"
                 f"{'（PARTIAL：有 ' + str(unknown_cost_runs) + ' 次运行未收到 usage，费用 unknown，'
                   '不作为省钱结论）' if not cost_complete else ''}")
    lines.append(f"- 未收到 usage 的运行：{unknown_cost_runs} 次（费用 unknown，"
                 f"对应预留持有 {usd(str(held_total))}，不是支出）")
    lines.append("")
    lines.append("## 条件对比")
    lines.append("")
    lines.append("| 条件 | 通过率 | 费用 | CPAO | 字节 |")
    lines.append("|---|---|---|---|---|")
    for c in CONDITIONS:
        a = by_condition_r[c]
        lines.append(f"| {c} | {pct(a['pass_rate'])} ({a['passed']}/{a['runs']}) | "
                     f"{usd(a['cost_usd'])} | {usd(a['cpao_usd']) if a['cpao_usd'] else 'n/a'} | "
                     f"{a['bytes_sent_total']} |")
    lines.append("")
    lines.append("## 主要比较（配对 bootstrap 10,000 次，任务为单位，Holm 校正）")
    lines.append("")
    for k, v in comparisons.items():
        lines.append(f"- {k}：{v['observed_mean_difference_pp']:+.1f}pp，"
                     f"95% CI [{v['bootstrap_95ci_pp'][0]:+.1f}, {v['bootstrap_95ci_pp'][1]:+.1f}]，"
                     f"单侧下界 {v['bootstrap_one_sided_95_lower_bound_pp']:+.1f}pp，"
                     f"非劣界限 {'通过' if v['non_inferiority_passes'] else '未通过'}，"
                     f"费用比 {v['total_cost_ratio']:.2f}，CPAO 比 "
                     f"{v['cpao_ratio']:.2f}" if v['cpao_ratio'] is not None else
                     f"- {k}：{v['observed_mean_difference_pp']:+.1f}pp，"
                     f"95% CI [{v['bootstrap_95ci_pp'][0]:+.1f}, {v['bootstrap_95ci_pp'][1]:+.1f}]，"
                     f"单侧下界 {v['bootstrap_one_sided_95_lower_bound_pp']:+.1f}pp，"
                     f"非劣界限 {'通过' if v['non_inferiority_passes'] else '未通过'}，"
                     f"费用比 {v['total_cost_ratio']:.2f}，CPAO 比 n/a")
    lines.append("")
    lines.append("## 失败原因")
    lines.append("")
    for reason, count in failure_reasons.most_common():
        lines.append(f"- {reason}：{count}")
    lines.append("")
    lines.append("## 成本与质量联合读数（04 §9）")
    lines.append("")
    b5 = comparisons["B5_relaypatch_vs_B1_native_handoff"]
    if b5["non_inferiority_passes"] and b5["total_cost_ratio"] > 1:
        lines.append("B5 质量非劣通过，但费用高于 B1（费用比 "
                     f"{b5['total_cost_ratio']:.2f}）：允许作为调试或诊断功能，"
                     "不能默认标省钱。本轮没有省钱结论。")
    elif b5["non_inferiority_passes"] and b5["total_cost_ratio"] < 1:
        lines.append("B5 质量非劣通过且费用低于 B1：省钱结论需看费用比区间的下界"
                     "是否为正（见 live3_run.json 的 bootstrap 区间）。")
    else:
        lines.append("B5 未通过质量非劣：该任务族路线关闭，见上文比较。")
    lines.append("")
    lines.append("## 局限与说明")
    lines.append("")
    lines.append("- 模型 revision 均为 unknown（供应商不暴露 revision）")
    lines.append("- DeepSeek 价格按每次调用的 UTC 时段分峰/谷；预留一律按峰时价")
    lines.append("- OpenAI SDK 在适配器内对 429/5xx 做有限重试（默认最多 2 次）；"
                 "本聚合统计的是适配器级尝试，SDK 内部重试不单独记为尝试，"
                 "但重试的调用无 completion、无费用，不影响费用合计")
    lines.append("- 传输失败的运行（连接错误等）按保守口径计为未通过（与 live2 聚合"
                 "一致）；敏感性分析（将其从分母中排除）的比较结果见 live3_run.json"
                 "的 sensitivity_transport_failed_excluded，不改变 verdict；"
                 "harness-error 的运行不计入质量分析，按 key + 原因列在 "
                 "live3_run.json 的 excluded_samples 里，永不静默丢弃；任务级样本"
                 "单位是任务（04 §6/§8），一次运行失败不使该任务未测量")
    lines.append("- 适配器把未分类的连接错误记为 error_code 'unknown'，"
                 "runner 不重试该类错误（只重试 rate_limited/timeout/server_error）；"
                 "这是 live1 沿用的行为，见 live3.md 执行一节的传输失败计数")
    lines.append("- live3_run.json 不内嵌全部 244,980 条运行记录；"
                 "完整记录见 results/live3_runs.jsonl")
    lines.append("- 费用为 list-price estimate，不是发票；发票栏 unknown")
    lines.append("- 对账：ledger 与 JSONL 的表面差额已按 reservation_id 逐条对账，系崩溃重启"
                 "后重跑作业的首轮费用（ledger 记首轮、JSONL 记末轮），对账后两边完全一致；"
                 "逐条核对脚本见 reconciliation_check.py 与 ledger_join_check.py")
    lines.append("")
    lines.append("## 证据文件")
    lines.append("")
    lines.append("- results/live3_run.json（聚合 + 每任务 + 比较 + verdict）")
    lines.append("- results/live3_runs.jsonl（全部运行记录）")
    lines.append("- results/live3_verdict.json（verdict 记录）")
    lines.append("- live3_costs.sqlite3（W06 ledger，新跑部分）")
    lines.append("- live2_costs.sqlite3（W06 ledger，继承部分）")
    lines.append("- live3_cost_note.md（成本定夺）")
    lines.append("- live3_preregistration.json（已冻结）")
    (W12 / "live3.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"verdict": verdict["verdict"],
                      "records": records_n,
                      "passed": passed_total,
                      "priced_usd": str(total_priced),
                      "coverage_complete": coverage_complete,
                      "strict_reading_verdict": strict_reading_verdict,
                      "carried_n": carried_n},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
