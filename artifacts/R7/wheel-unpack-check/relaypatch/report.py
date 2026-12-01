"""W13: local report and replayable export for the RelayPatch live3 experiment.

Builds a JSON report (``artifacts/W13/report.json``) from the frozen live3
aggregates (``results/live3_run.json``) and the raw run records
(``results/live3_runs.jsonl``), and renders the same numbers as a
self-contained HTML page (``relaypatch/examples/report.html``) that opens
offline.

Rules the module enforces (02_EXECUTION_PLAN.md W13):

* Report and JSON numbers are consistent: every headline number in the
  report is cross-checked against the frozen aggregates by re-streaming
  the raw JSONL, and a mismatch raises RelayError instead of a report.
* Every figure carries its unit and its sample size.
* Unknown costs are the word ``"unknown"``, never zero.
* The HTML carries no ``<script>`` at all and every data-derived string
  is HTML-escaped, so data can never execute as HTML or JavaScript.
  The page uses no external resource (no network needed to open it).
* One minimal replayable trace is included: task P07_missing_base, where
  B5 passes and B1 fails. The trace re-derives the offline payloads and
  re-scores the recorded model answers with the same deterministic code
  the runner used, without any model call and without spend.
"""

from __future__ import annotations

import html
import json
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from relaypatch import RelayError

REPORT_SCHEMA = "relaypatch.report/0.1"
TRACE_TASK_ID = "P07_missing_base"
# R5 (P2-R4-01 (a)): the frozen live3_run.json verdict still carries the old
# strict-reading wording "harness-error runs excluded and listed"
# (written by artifacts/W12/make_live3_results.py:957-960; that generator
# and the frozen aggregates are outside the R5 file scope, so they are NOT
# silently rewritten here). The report must not repeat the contradiction:
# the builder substitutes the corrected wording below, which agrees with
# the failures note (S0: the 263 harness-error runs count in the
# denominator as failures; S2a is the from-denominator-excluded
# sensitivity recomputation). The frozen record keeps its old text as a
# frozen record; this report carries the corrected text.
CORRECTED_STRICT_READING_NOTE = (
    "Under the live2 script's literal code shorthand "
    "(`not harness_errors`), any harness error voids coverage and the "
    "verdict would be INCONCLUSIVE. This aggregation follows the "
    "stated rule instead (the 263 harness-error runs are listed in "
    "excluded_samples and counted in the denominator as failures under "
    "S0; the from-denominator-excluded recomputation is S2a only, "
    "changing the three mean differences by at most 0.025pp; coverage "
    "breaks only if a task-condition is left unmeasured). A reviewer "
    "may overrule this call; the numbers for the strict reading are in "
    "this record.")
# R6 (P2-R5-01): the frozen live3_run.json verdict.reason still says
# "first-attempt costs of re-attempted jobs 0.0226454"
# (written by artifacts/W12/make_live3_results.py:292-316; that generator
# and the frozen aggregates are outside the R6 file scope, so they are NOT
# silently rewritten here — GPT R5 §3: the frozen record may keep its old
# text as a frozen record, and must not be altered for report
# consistency). The $0.0226454 figure is not the re-run first-attempt
# cost alone: $0.0196632 + $0.0029822 = $0.0226454, where $0.0196632 is
# the first-attempt cost of the 249 true re-runs and $0.0029822 is the
# settlement of the 51 single-call orphans (canonical split:
# artifacts/R5/cost_interval_r5.md §0 and §3; artifacts/R3/
# attempt_reconciliation.md §7). The report must not repeat the error
# in its executive summary, so the builder substitutes the corrected
# wording below — the frozen sentence verbatim except for the corrected
# fee composition in parentheses. Choice of fix (GPT R5 §3 offered two):
# corrected reason, not a "historical record" label, because the top
# summary is a current claim of this report, the frozen original stays
# intact in live3_run.json / live3_verdict.json for anyone who needs
# the historical wording, and the report's own fee limitation and
# reconciled_unit already carry the same split.
CORRECTED_VERDICT_REASON = (
    "live quality measured on the full formal sample (6805 tasks; every "
    "task-condition has scored runs); every primary comparison's "
    "one-sided 95% lower bound exceeds the -2 pp bound; BUT live cost "
    "NOT fully measured on the formal sample: 410 runs never got usage "
    "so their cost is unknown (never $0); held reservations 0.9551872 "
    "USD bound the gap; reconciled total 12.1531821 USD is "
    "known-cost-only (JSONL priced 12.1305367 + first-attempt costs of "
    "249 re-attempted jobs 0.0196632 + single-call orphan settlements "
    "of 51 jobs 0.0029822; the two sum to 0.0226454); CPAO partial; "
    "invoice unknown. Cost completeness is a necessary condition for "
    "PASS (preregistration literal reading: INCONCLUSIVE unless live "
    "quality AND live cost are both measured); verdict INCONCLUSIVE.")
# A no-attempt gap counts as a runner stoppage. Calibrated on the live3
# data: the two real stoppages are 224 s (18:23 outage) and 256 s (17:18
# FD-leak death); the largest normal lull between attempts is 165 s, so
# 180 s separates stoppages from ordinary lulls.
GAP_SECONDS = 180
EVIDENCE_EXCERPT_CHARS = 600

# Human labels for the six benchmark conditions (02_EXECUTION_PLAN.md W12).
CONDITION_LABELS = {
    "B0_single_agent": "B0 optimized single agent",
    "B1_native_handoff": "B1 framework-native handoff",
    "B2_native_cache": "B2 native cache",
    "B3_rule_reference": "B3 rule-based reference",
    "B5_relaypatch": "B5 RelayPatch",
    "naive_full_history": "naive full history (teaching only)",
}


def _load_json(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise RelayError(f"expected a JSON object in {path}")
    return data


def _parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _pct(part: int, whole: int) -> float:
    return round(100.0 * part / whole, 2) if whole else 0.0


def _money(value: str) -> str:
    """Normalize a Decimal money string to plain fixed-point; never coerce
    unknown to zero (Decimal('0E-7') would otherwise print as '0E-7')."""
    return format(Decimal(str(value)), "f")


def _collect_runs(runs_jsonl_path: str | Path, trace_task_id: str) -> dict:
    """Stream the raw run records once.

    Returns totals, per-condition counts, the failure classification, the
    trace-task records, and every attempt time (for the gap scan). The
    classification reuses the aggregator's rule: a record's ``reason``
    starts with ``harness_error`` or ``transport_error``; any other failed
    run is listed under its own reason.
    """
    records_n = 0
    passed_n = 0
    priced = Decimal("0")
    per_condition: dict[str, dict[str, int | Decimal]] = {}
    failure_reasons: dict[str, int] = {}
    harness_n = 0
    transport_n = 0
    other_failed: dict[str, list[str]] = {}
    trace_records: list[dict] = []
    attempt_times: list[datetime] = []

    with open(runs_jsonl_path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            record = json.loads(line)
            records_n += 1
            cond = record["condition"]
            slot = per_condition.setdefault(
                cond, {"runs": 0, "passed": 0, "cost_usd": Decimal("0")})
            slot["runs"] += 1
            if record.get("task_passed"):
                passed_n += 1
                slot["passed"] += 1
            for attempt in record.get("attempts", []):
                if attempt.get("priced_usd") is not None:
                    amount = Decimal(str(attempt["priced_usd"]))
                    priced += amount
                    slot["cost_usd"] += amount
                if attempt.get("utc_time"):
                    attempt_times.append(_parse_utc(attempt["utc_time"]))
            if record.get("task_id") == trace_task_id:
                trace_records.append(record)
            if record.get("status") == "failed":
                reason = record.get("reason") or "failed_no_reason"
                failure_reasons[reason] = failure_reasons.get(reason, 0) + 1
                if reason.startswith("harness_error"):
                    harness_n += 1
                elif reason.startswith("transport_error"):
                    transport_n += 1
                else:
                    other_failed.setdefault(reason, []).append(record["key"])
    return {
        "records_n": records_n,
        "passed_n": passed_n,
        "priced_usd": priced,
        "per_condition": per_condition,
        "failure_reasons": failure_reasons,
        "harness_n": harness_n,
        "transport_n": transport_n,
        "other_failed": other_failed,
        "trace_records": trace_records,
        "attempt_times": attempt_times,
    }


def _attempt_gaps(times: list[datetime], fresh_start: datetime | None) -> list[dict]:
    """Gaps with no model attempt at all, over GAP_SECONDS long.

    A gap ending at the live3 fresh window is the planned live2 to live3
    cutover (the openai arm was stopped for the cutover). Earlier gaps
    belong to the carried live2 records (live2's own pauses and its guard
    trip). A gap inside the fresh window is a live3 runner stoppage.
    """
    ordered = sorted(times)
    gaps: list[dict] = []
    for before, after in zip(ordered, ordered[1:]):
        seconds = (after - before).total_seconds()
        if seconds <= GAP_SECONDS:
            continue
        if fresh_start is not None and abs(
                (after - fresh_start).total_seconds()) <= 5:
            kind = "planned_cutover"
            description = ("No attempts between the live2 openai arm stop "
                           "and the live3 fresh window: the planned cutover, "
                           "not an incident.")
        elif fresh_start is not None and after < fresh_start:
            kind = "live2_pause"
            description = ("A gap in the carried live2 records (live2's own "
                           "pause or guard-trip stop, before the live3 "
                           "cutover); not a live3 incident.")
        else:
            kind = "runner_stopped"
            description = ("No model attempt was made in this window: the "
                           "runner was down and the watchdog restarted it. "
                           "Causes are in artifacts/W12/live3_cost_note.md "
                           "and the archived stderr (ARM STOPPED counts "
                           "below).")
        gaps.append({
            "kind": kind,
            "start_utc": before.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "end_utc": after.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "gap_seconds": int(seconds),
            "gap_minutes": round(seconds / 60, 1),
            "description": description,
        })
    return gaps


def _arm_stopped_counts(archive_paths: list[str | Path]) -> list[dict]:
    """Count ARM STOPPED lines in archived runner stderr files."""
    counts: list[dict] = []
    for path in archive_paths:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        stopped = sum(1 for line in text.splitlines() if "ARM STOPPED" in line)
        deepseek = sum(1 for line in text.splitlines()
                       if "ARM STOPPED" in line and "deepseek" in line)
        openai = sum(1 for line in text.splitlines()
                     if "ARM STOPPED" in line and "openai" in line)
        counts.append({
            "archive": str(path),
            "arm_stopped_lines": stopped,
            "deepseek_arm_stopped": deepseek,
            "openai_arm_stopped": openai,
        })
    return counts


def _build_trace(task: dict, records: list[dict]) -> dict:
    """Rebuild the trace task's offline payloads and re-score its answers.

    Uses the same deterministic code the runner used (bench.baselines,
    bench.control_ops, bench.live) with no model call and no spend.
    The import is local so this module stays importable without the bench
    package; the build script runs with the project root on sys.path.
    """
    from bench.baselines.strategies import build_payload, run_baseline
    from bench.control_ops import run_control_op
    from bench.live import build_user_evidence, prompt_hash, score_live_answer

    control = run_control_op(task["control_op"]["op"])
    detail_runs: list[dict] = []
    for record in sorted(records,
                         key=lambda r: (r["condition"], r["provider"], r["repeat"])):
        if record["repeat"] != 1:
            continue
        if record["condition"] not in ("B5_relaypatch", "B1_native_handoff"):
            continue
        payload, _material, _hit, _unmet = build_payload(
            record["condition"], task, {})
        evidence = build_user_evidence(task, payload)
        evidence_bytes = len(evidence.encode("utf-8"))
        rebuilt = run_baseline(record["condition"], task, {})
        rescored = score_live_answer(task, record["answer"], control)
        attempt = record["attempts"][0] if record.get("attempts") else {}
        excerpt = evidence
        truncated = 0
        if len(evidence) > EVIDENCE_EXCERPT_CHARS:
            excerpt = evidence[:EVIDENCE_EXCERPT_CHARS]
            truncated = len(evidence) - EVIDENCE_EXCERPT_CHARS
        detail_runs.append({
            "key": record["key"],
            "condition": record["condition"],
            "provider": record["provider"],
            "repeat": record["repeat"],
            "stratum": record.get("stratum"),
            "triggered_by": (
                "run_live3.py worker for condition "
                f"{record['condition']} (task {record['task_id']}, "
                f"repeat {record['repeat']}, provider {record['provider']}); "
                "the model was called only because this condition's offline "
                "payload was ready"),
            "material_delivered": {
                "offline_bytes_sent": record["offline_bytes_sent"],
                "offline_bytes_total": record["offline_bytes_total"],
                "offline_cache_hit_bytes": record["offline_cache_hit_bytes"],
                "completeness": record["offline_completeness"],
            },
            "request_structure": {
                "system_prompt_sha256": prompt_hash(),
                "prompt_version": "v2",
                "user_evidence_bytes": evidence_bytes,
                "user_evidence_excerpt": excerpt,
                "user_evidence_truncated_chars": truncated,
                "answer_fields": list(task["required_material"]),
            },
            "attempt": {
                "latency_seconds": attempt.get("latency_seconds"),
                "priced_usd": attempt.get("priced_usd"),
                "money_origin": attempt.get("money_origin"),
                "provider_request_id": attempt.get("provider_request_id"),
                "resolved_revision": attempt.get("resolved_revision"),
                "returned_model": record.get("returned_model"),
            },
            "answer": record["answer"],
            "score": record["score"],
            "task_passed": record["task_passed"],
            "replay": {
                # The recorded offline bytes are the material payload, not
                # the full user message: compare the rebuilt payload bytes
                # only. The user-evidence byte count is reported separately.
                "payload_bytes_match": (
                    rebuilt["bytes_sent"] == record["offline_bytes_sent"]),
                "score_match": (
                    rescored["passed"] == record["score"]["passed"]
                    and rescored["verifier"] == record["score"]["verifier"]),
                "control_match": control == record["control"],
                "rebuilt_bytes_sent": rebuilt["bytes_sent"],
                "recorded_bytes_sent": record["offline_bytes_sent"],
            },
        })
    per_condition: dict[str, dict] = {}
    for cond in sorted({r["condition"] for r in records}):
        rows = [r for r in records if r["condition"] == cond]
        passed = sum(1 for r in rows if r.get("task_passed"))
        per_condition[cond] = {
            "runs": len(rows),
            "passed": passed,
            "pass_rate_pct": _pct(passed, len(rows)),
        }
    # The mechanism is derived from the trace runs, not asserted: which
    # fields B1's answer omits, and what each arm's payload cost in bytes.
    # (For P07 the B1 strategy sends only required_fields and drops the
    # extra material field; if a future trace task has no such gap, the
    # text says so instead of claiming one.)
    b1_openai = next(
        (r for r in detail_runs
         if r["condition"] == "B1_native_handoff" and r["provider"] == "openai"),
        None)
    b5_openai = next(
        (r for r in detail_runs
         if r["condition"] == "B5_relaypatch" and r["provider"] == "openai"),
        None)
    if b1_openai is not None and b5_openai is not None:
        dropped = [f for f in task["required_material"]
                   if f not in b1_openai["answer"]]
        extra = [f for f in task["required_material"]
                 if f not in task["required_fields"]]
        b1_bytes = b1_openai["material_delivered"]["offline_bytes_sent"]
        b5_bytes = b5_openai["material_delivered"]["offline_bytes_sent"]
        if extra and dropped:
            mechanism = (
                "B1_native_handoff sends only required_fields "
                f"({', '.join(task['required_fields'])}: {b1_bytes} bytes) "
                f"and drops {', '.join(dropped)}, so the receiver cannot "
                "copy it and the verifier fails. B5_relaypatch (the W10 "
                "compiler) delivers the full required material "
                f"({b5_bytes} bytes) including {', '.join(dropped)}, so the "
                "receiver copies it and passes. The difference is material "
                "delivered, not model capability: the same two models were "
                "used on both arms.")
        else:
            mechanism = (
                f"B1_native_handoff delivered {b1_bytes} bytes and "
                f"B5_relaypatch {b5_bytes} bytes; the B1 receiver's answer "
                f"omits {', '.join(dropped) if dropped else 'no required field'}, "
                "so this task's B1 failure is not a material-delivery gap.")
    else:
        mechanism = ("No B1/B5 openai repeat-1 runs were found for this "
                     "task, so no delivery mechanism is claimed.")
    return {
        "task_id": task["task_id"],
        "cluster": task["cluster"],
        # R3: the split formerly called "holdout" is observed, not blind.
        "split": (task["split"] + " (observed, not a blind holdout)"
                  if task["split"] == "holdout" else task["split"]),
        "kind": task["kind"],
        "objective": task["objective"],
        "required_material": list(task["required_material"]),
        "runs_total": len(records),
        "mechanism": mechanism,
        "per_condition": per_condition,
        "runs": detail_runs,
        "replay_command": (
            "python3 artifacts/W13/validate_report.py  "
            "-- replays this trace offline (rebuilds the payloads and "
            "re-scores the recorded answers with the runner's own "
            "deterministic code; no model call, no spend)"),
    }


def build_report(*, run_path: str | Path, verdict_path: str | Path,
                 prereg_path: str | Path, tasks_path: str | Path,
                 runs_jsonl_path: str | Path,
                 trace_task_id: str = TRACE_TASK_ID,
                 stderr_archives: list[str | Path] | None = None) -> dict:
    """Build the W13 report dict, cross-checked against the raw records."""
    run = _load_json(run_path)
    verdict_file = _load_json(verdict_path)
    # The verdict record lives in full inside run.json; the standalone
    # verdict file carries the same verdict in a slimmer shape and must
    # agree with it (checked below), never override it.
    verdict = run["verdict"]
    prereg = _load_json(prereg_path)
    tasks = json.loads(Path(tasks_path).read_text(encoding="utf-8"))
    task_by_id = {t["task_id"]: t for t in tasks}
    if trace_task_id not in task_by_id:
        raise RelayError(f"trace task not in task list: {trace_task_id}")
    collected = _collect_runs(runs_jsonl_path, trace_task_id)

    # --- cross-checks: the JSONL must agree with the frozen aggregates.
    totals = run["totals"]
    checks: dict[str, bool] = {}
    checks["records_match"] = collected["records_n"] == totals["runs"]
    checks["passed_match"] = collected["passed_n"] == totals["passed"]
    checks["priced_match"] = collected["priced_usd"] == Decimal(
        str(totals["priced_cost_usd_list_price_estimate"]))
    per_condition_match = True
    for cond, slot in collected["per_condition"].items():
        frozen = run["by_condition"][cond]
        if (slot["runs"] != frozen["runs"]
                or slot["passed"] != frozen["passed"]
                or slot["cost_usd"] != Decimal(str(frozen["cost_usd"]))):
            per_condition_match = False
    checks["per_condition_match"] = per_condition_match
    checks["harness_match"] = (
        collected["harness_n"] == run["verdict"]["harness_errors"])
    checks["transport_match"] = (
        collected["transport_n"] == run["verdict"]["transport_failures"])
    # The system prompt is frozen; the hash the trace records must equal
    # the hash frozen in the aggregates. (bench import is local, as in the
    # trace builder, so this module stays importable without bench.)
    from bench.live import prompt_hash

    checks["prompt_hash_match"] = (
        prompt_hash() == run["frozen_references"]["prompt_sha256"])
    checks["verdict_file_match"] = (
        verdict_file.get("verdict") == verdict["verdict"]
        and verdict_file.get("formal_n_tasks") == verdict["formal_n_tasks"]
        and verdict_file.get("coverage_complete") == verdict["coverage_complete"]
        and verdict_file.get("strict_reading_verdict")
        == verdict["strict_reading_verdict"])
    if not all(checks.values()):
        raise RelayError(
            f"report cross-check failed against {run_path}: {checks}")

    # --- headline: one row per condition, value + unit + sample size.
    headline = []
    for cond in sorted(run["by_condition"]):
        row = run["by_condition"][cond]
        headline.append({
            "condition": cond,
            "label": CONDITION_LABELS.get(cond, cond),
            "calls": row["runs"],
            "calls_unit": "calls",
            "passed": row["passed"],
            "pass_rate_pct": round(100.0 * row["pass_rate"], 2),
            "pass_rate_display": (
                f"{round(100.0 * row['pass_rate'], 2)}% "
                f"({row['passed']:,} / {row['runs']:,} calls)"),
            "cost_usd": _money(row["cost_usd"]),
            "cost_unit": "USD (list-price estimate)",
            "cost_display": (
                f"${_money(row['cost_usd'])} USD "
                f"(list-price estimate, {row['runs']:,} calls)"),
            "cpao_usd": _money(row["cpao_usd"]),
            "cpao_unit": "USD per qualified result (partial: unknown-cost runs excluded)",
            "material_bytes_sent": row["bytes_sent_total"],
            "material_bytes_unit": "bytes of offline material sent",
            "tasks_covered": row["tasks_covered"],
            "tasks_total": row["tasks_total"],
        })
        if cond == "B2_native_cache":
            # R4 relabelling (GPT R3 §6.2): the condition name must not be
            # read as a measured live cache effect.
            headline[-1]["cache_effect"] = "NOT_ESTABLISHED"
            headline[-1]["offline_byte_accounting"] = "MEASURED"
            headline[-1]["note"] = (
                "B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED; "
                "B2_OFFLINE_BYTE_ACCOUNTING: MEASURED. B1/B2 model payloads "
                "byte-identical on all 6,805 tasks (0 mismatches); supplier "
                "cached_tokens identical per cell (OpenAI all 0; DeepSeek "
                "cold/hot 31,104 / 62,208 on both arms); B2 differs only "
                "in offline byte accounting (1,013,384 cache-hit bytes on "
                "hot runs). No live supplier-cache on/off effect measured.")

    comparisons = []
    for name, comp in sorted(run["primary_comparisons"].items()):
        comparisons.append({
            "name": name,
            "observed_difference_pp": round(comp["observed_mean_difference_pp"], 2),
            "one_sided_95_lower_bound_pp": round(
                comp["bootstrap_one_sided_95_lower_bound_pp"], 2),
            "non_inferiority_bound_pp": comp["non_inferiority_bound_pp"],
            "passes": bool(comp["non_inferiority_passes"]),
            "p_value_holm_adjusted": comp["p_value_holm_adjusted"],
            "paired_disagreement_tasks": comp["paired_disagreement_tasks"],
            "total_cost_ratio": round(comp["total_cost_ratio"], 2),
            "cpao_ratio": round(comp["cpao_ratio"], 2),
            "difference_display": (
                f"{round(comp['observed_mean_difference_pp'], 2)} pp "
                f"(one-sided 95% lower bound "
                f"{round(comp['bootstrap_one_sided_95_lower_bound_pp'], 2)} pp; "
                f"bound -2 pp; {comp['paired_disagreement_tasks']:,} "
                f"disagreement tasks of 6,805)"),
        })
        if name == "B2_native_cache_vs_B1_native_handoff":
            comparisons[-1]["cache_effect"] = "NOT_ESTABLISHED"
            comparisons[-1]["offline_byte_accounting"] = "MEASURED"
            comparisons[-1]["note"] = (
                "B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED; "
                "B2_OFFLINE_BYTE_ACCOUNTING: MEASURED. The −0.02pp "
                "difference does not measure a supplier-cache effect: "
                "B1/B2 payloads are byte-identical and cached_tokens are "
                "identical per cell; only offline byte accounting differs.")

    failed_total = sum(collected["failure_reasons"].values())
    failures = {
        "failed_runs": failed_total,
        "failed_runs_unit": "runs (of all runs)",
        "harness_errors": collected["harness_n"],
        "harness_errors_unit": "runs (FD-leak cluster; attempts: 0)",
        "transport_errors": collected["transport_n"],
        "transport_errors_unit": "runs (provider connection errors)",
        "other_failed_runs": sum(len(v) for v in collected["other_failed"].values()),
        "other_failed_by_reason": {
            reason: len(keys) for reason, keys in collected["other_failed"].items()},
        "by_reason": dict(sorted(
            collected["failure_reasons"].items(), key=lambda kv: -kv[1])),
        "note": ("Failed runs stay in the record and count in every "
                 "denominator; the 263 harness-error runs are listed in "
                 "excluded_samples and counted in the denominator as "
                 "failures (S0: harness-error counted as failure; S2a is "
                 "the from-denominator-excluded sensitivity recomputation, "
                 "which changes the three mean differences by at most "
                 "0.025pp)."),
    }

    fresh_start = _parse_utc(
        run["run_window"]["live3_fresh_attempts_window"]["first_attempt_utc"])
    events = _attempt_gaps(collected["attempt_times"], fresh_start)
    arm_counts = _arm_stopped_counts(list(stderr_archives or []))
    trace = _build_trace(task_by_id[trace_task_id], collected["trace_records"])

    report = {
        "schema_version": REPORT_SCHEMA,
        "generated_from": {
            "run_aggregates": str(run_path),
            "verdict": str(verdict_path),
            "preregistration": str(prereg_path),
            "task_list": str(tasks_path),
            "raw_records": str(runs_jsonl_path),
        },
        "experiment": {
            "experiment_id": run["experiment_id"],
            "models": {
                "openai": "gpt-6-luna (direct API)",
                "deepseek": "deepseek-flash (official API, live2 carried records only) "
                            "and deepseek-v4.1-flash (WorkBuddy relay, free, live3 fresh calls)",
            },
            "prompt_version": run["frozen_references"]["prompt_version"],
            "prompt_sha256": run["frozen_references"]["prompt_sha256"],
            "task_list_sha256": run["frozen_references"]["task_list_sha256"],
            "seed": run["frozen_references"]["bootstrap_seed"],
            "formal_n_tasks": verdict["formal_n_tasks"],
            "formal_n_required_conservative": verdict["formal_n_required_conservative"],
            "run_window": run["run_window"],
        },
        "verdict": {
            "verdict": verdict["verdict"],
            # R6: corrected wording (see CORRECTED_VERDICT_REASON).
            # The frozen verdict's own reason is NOT copied verbatim: it
            # still says "first-attempt costs of re-attempted jobs
            # 0.0226454", which attributes the whole $0.0226454 to
            # re-run first attempts, contradicting the fee limitation
            # and reconciled_unit in this same report ($0.0196632
            # re-run first attempts + $0.0029822 single-call orphans).
            "reason": CORRECTED_VERDICT_REASON,
            "formal_n_tasks": verdict["formal_n_tasks"],
            "formal_n_required_conservative": verdict["formal_n_required_conservative"],
            "strict_reading_verdict": verdict["strict_reading_verdict"],
            # R5: corrected wording (see CORRECTED_STRICT_READING_NOTE).
            # The frozen verdict's own note is NOT copied verbatim: it
            # still says "harness-error runs excluded and listed", which
            # contradicts the failures note in this same report.
            "strict_reading_note": CORRECTED_STRICT_READING_NOTE,
            "coverage_complete": verdict["coverage_complete"],
            "cost_complete": verdict["cost_complete"],
            "unknown_cost_runs": verdict["unknown_cost_runs"],
        },
        "headline": headline,
        "comparisons": comparisons,
        "costs": {
            "priced_usd": _money(totals["priced_cost_usd_list_price_estimate"]),
            "priced_unit": "USD (list-price estimate; invoice unknown)",
            "reconciled_usd": _money(totals["reconciled_total_cost_usd"]),
            "reconciled_unit": "USD (JSONL priced sum + re-run first-attempt costs "
            "$0.0196632 + single-call orphan settlements $0.0029822)",
            "invoice_usd": "unknown",
            "invoice_unit": "USD (no invoice received; never rendered as 0)",
            "reserved_usd": _money(totals["reserved_total_usd"]),
            "held_usd": _money(totals["held_total_usd"]),
            "held_unit": "USD (reservations held for the unknown-cost runs)",
            "unknown_cost_runs": totals["unknown_cost_runs"],
            "unknown_cost_runs_unit": "runs (of all runs)",
            "cpao_usd": _money(totals["cpao_usd"]),
            "cpao_partial": bool(totals["cpao_partial"]),
            "cpao_unit": "USD per qualified result (partial: unknown-cost runs excluded)",
            "input_tokens_total": totals["input_tokens_total"],
            "output_tokens_total": totals["output_tokens_total"],
            "cached_tokens_total": totals["cached_tokens_total"],
            "reasoning_tokens_total": totals["reasoning_tokens_total"],
            "tokens_unit": "tokens (provider-reported usage, all runs)",
            "note": totals["known_cost_only_note"],
        },
        "failures": failures,
        "events": events,
        "arm_stopped_counts": arm_counts,
        "trace": trace,
        "limitations": [
            "No savings conclusion: B5 RelayPatch costs 2.07x B1 in total "
            "and 1.55x per qualified result (CPAO ratio). Higher quality at "
            "higher cost is a diagnostic result (04_EVALUATION_PROTOCOL.md §9).",
            "Invoice cost is unknown: the $12.1531821 reconciled total is a "
            "list-price estimate and the reconciled total within the "
            "recoverable scope (a lower bound), not the true total: it is "
            "JSONL priced $12.1305367 + re-run first-attempt costs "
            "$0.0196632 + single-call orphan settlements $0.0029822. The "
            "true total was NOT fully measured, so no interval is presented "
            "as the true total cost interval. Three parts are reported "
            "separately: (1) known recoverable cost, lower bound "
            "$12.1531821; (2) the same-price re-run gap, a conditional "
            "estimate — lower bound $0, conditional time-window upper "
            "bound $0.4398532, best estimate about $0.0013 (the upper "
            "bound is conditional on undetected same-price re-runs' final "
            "attempts falling inside the three detected clusters' time "
            "windows, so it is not a strict hard upper bound); the "
            "structural upper bound is $8.5891717, which depends on A1/A2 "
            "(see artifacts/R4/cost_interval.md §2) and is NOT an "
            "unconditional strict hard upper bound; (3) a further "
            "unknown-cost gap: 410 runs never got usage, held reservations "
            "$0.9551872 (a reservation, not spend); (4) a live2-lineage "
            "unknown first-attempt gap: 85 runs, held reservations "
            "$2.0824064 in the live2 ledger (a reservation, not spend), "
            "split per GPT R4 §2 into 64 OpenAI runs, $1.1534336, counted "
            "in the live3 lineage (same model, official API, and the "
            "jobs' completed records are live3 fresh results), and 21 "
            "DeepSeek runs, $0.9289728, attributed to live2 (old "
            "official-API path, not the live3 relay arm) and reported in "
            "the live2 cost gap instead (see artifacts/R5/"
            "cost_interval_r5.md §1). Under those stated "
            "assumptions only, a conditional scenario upper bound is "
            "$14.7016561 (= 12.1531821 + 0.4398532 + 0.9551872 + 1.1534336); "
            "the strict structural upper bound is $22.8509746 (same-price "
            "gap at $8.5891717); the assumption-free upper bound is "
            "$26.3923396 (same-price gap at the assumption-free reference "
            "upper bound $12.1305367) — none is a proven true bound. If "
            "the G3 split attribution is overturned and all 85 G3 runs "
            "are excluded from live3, the bounds fall back to a "
            "conditional scenario upper bound of $13.5482225 and a strict "
            "structural upper bound of $21.6975410. Best estimate "
            "about $12.1545 (exploratory point estimate only). No invoice "
            "was received. (R5 fee restatement per GPT R4 §2; the R3 "
            "sentence 'the true total lies in [$12.1531821, $12.5930353]' "
            "is withdrawn.)",
            "410 runs have unknown cost (held reservations $0.9551872 bound "
            "the gap); CPAO is partial.",
            "Stratified limitation (R3-05, 2026-11-28; source: "
            "artifacts/W12/results/live3_runs.jsonl, sha256 "
            "3da20852700f7842b8d6583789b702727c4b8f4896edd32b7603569f04da0f08; "
            "recompute script artifacts/R3/recompute_stratified.py): the "
            "overall B5 - B1 difference of +18.82pp (95% CI [+17.93, "
            "+19.75]pp) must not be cited on its own. It comes almost "
            "entirely from the 2,430 tasks where B1/B2/B3 did not receive "
            "the scored-required material: on those 2,430 tasks B5 passed "
            "69.37% and B1 only 11.24%, a difference of +58.13pp (95% CI "
            "[+56.57, +59.71]pp). B1's failures there are by design — B1 "
            "sends only the contract required_fields, while the scorer "
            "requires 6 extra fields from required_material (currency on "
            "1,458 tasks, revision_note 243, audit_note 243, "
            "expected_currency 243, source and duplicate_source 243), and "
            "missing any one fails the run; the offline completeness of "
            "B1/B2/B3 fails on exactly those 2,430 tasks. On the 4,375 "
            "tasks where B1 had complete material, B5 passed 77.46% and B1 "
            "80.47%, so B5 is lower by 3.01pp (paired mean difference "
            "-3.013pp, 95% CI [-3.30, -2.73]pp, one-sided 95% lower bound "
            "-3.25pp). That interval is entirely below 0 and entirely below "
            "the -2pp non-inferiority bound: on the material-complete "
            "subset judged alone against the -2pp bound, B5 fails the "
            "non-inferiority test. Using result-based subset definitions "
            "(R2: 4,442 tasks, -2.96pp; R3: 3,980 tasks, -2.64pp) gives the "
            "same conclusion. live3 therefore proves only that completing "
            "the material substantially raises the pass rate when B1 is "
            "deprived of scored-required material; it does not prove "
            "RelayPatch itself beats a strong baseline given the same "
            "information. On tasks where both sides had the same "
            "information, B5 is about 3pp below B1, for a reason not yet "
            "established. Any 'B5 beats B1' statement must carry this "
            "stratified result alongside it and must not report only the "
            "overall +18.82pp. Weighted contribution decomposition (R3 "
            "independent recomputation, accepted): the material-incomplete "
            "subset contributes +20.76pp to the overall difference and the "
            "material-complete subset contributes −1.94pp, totalling "
            "+18.82pp — the overall advantage is entirely produced by the "
            "material-incomplete subset and partly offset by the regression "
            "on the material-complete subset. Also: "
            "B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED; "
            "B2_OFFLINE_BYTE_ACCOUNTING: MEASURED. "
            "The payloads B1 and B2 send to the model are byte-identical "
            "(all 6,805 tasks rebuilt offline, 0 mismatches, canonical "
            "payload bytes 273,903 each; build_payload returns the same "
            "transmitted dict for B1 and B2, B2 only adding offline "
            "cache-hit accounting), and the supplier-reported cached_tokens "
            "are identical cell by cell on both arms (OpenAI arm all 0 on "
            "every run, also in the W09 probe evidence; DeepSeek arm "
            "cold/hot 31,104 / 62,208 on both arms); B2's difference "
            "exists only in offline byte accounting (1,013,384 cache-hit "
            "bytes on hot runs; 628,372 vs 1,641,384 bytes sent). live3 "
            "never measured a real supplier-cache on/off effect, so no "
            "live cache effect may be claimed for B2. B3's "
            "partial recovery on material-incomplete tasks (+32.41pp) must "
            "not be read as completing the missing fields either — B3 "
            "drops the same extra fields; its passes come partly from the "
            "scorer checking echoed fields for presence only, not value, "
            "and partly from the fixed budget {\"currency\": \"USD\"} "
            "leaking a USD prior (B3 passes 78.5% on tasks whose true "
            "currency is USD, about 63%-67% on other currencies). "
            "Correction: there is no standalone 'timezone' field — "
            "timezone information is encoded in the ISO 8601 offsets of "
            "the three date_filter_tz deadline values, which B1 sends in "
            "full, so those 243 tasks belong to the material-complete "
            "4,375 subset.",
            "Holdout marking (R3): the 1,944-task split previously called "
            "'holdout' is observed, not a blind holdout — "
            "已观察（observed），非盲测 holdout. All 27 templates appear "
            "on both sides of the calibration / observed-holdout split; "
            "relative to the frozen 28 tasks, 0 template types are truly "
            "new. Formal conclusion: if the frozen protocol cannot be "
            "satisfied using only existing data, the formal experiment "
            "stays INCONCLUSIVE and the existing data are downgraded to "
            "exploratory evidence. Template-level heterogeneity (R3 "
            "template_split.md §5.3): the +18.82pp average advantage is "
            "driven by 7 templates (missing_base +98.56, numeric_unit_error "
            "+98.22, negative_amount +90.53, similar_ids +81.21, tax_gross "
            "+59.47, tax_missing +52.33, error_location +41.56 pp); the "
            "other 20 templates' B5−B1 differences are all between "
            "−25.45pp and 0. The template-cluster bootstrap 95% CI is "
            "[+5.54, +33.40]pp (one-sided lower bound +7.41pp, seed "
            "20261130) — far wider than the task-unit CI [+17.93, "
            "+19.75]pp — so +7.41pp is an exploratory lower bound only, "
            "not a formal conclusion.",
            "Judgment calls, R5 status (2026-11-29): (a) the harness-error "
            "coverage rule — ACCEPTED, closed (harness-error runs count in "
            "the denominator as failures; the from-denominator-excluded "
            "sensitivity is S2a only); (b) the ledger "
            "reconciliation by re-attempt accounting — attempt-level "
            "evidence in artifacts/R3/attempt_ledger.csv (249 true re-runs "
            "plus 51 single-call orphans) with a same-price gap, "
            "conditional time-window upper bound $0.4398532 (structural "
            "upper bound $8.5891717, which depends on A1/A2 and is not an "
            "unconditional strict hard upper bound), best estimate about "
            "$0.0013 — R3 verdict: known-cost recovery ACCEPTED, the "
            "complete interval NOT ACCEPTED AS COMPLETE; the fee wording "
            "was restated in R5 per GPT R4 §2 (recoverable lower bound "
            "$12.1531821 reported separately from the gap estimates and "
            "the 410 unknown-cost runs, held $0.9551872), plus a "
            "live2-lineage unknown first-attempt gap of 85 runs, held "
            "$2.0824064 (see artifacts/R4/cost_interval.md §3.2), split "
            "into 64 OpenAI runs ($1.1534336) counted in the live3 "
            "lineage and 21 DeepSeek runs ($0.9289728) attributed to "
            "live2 (see artifacts/R5/cost_interval_r5.md §1); the "
            "conditional scenario upper bound is $14.7016561 and the "
            "strict structural upper bound is $22.8509746 (the R4 figures "
            "$15.6306289 / $23.7799474 counted all 85 G3 runs in live3; "
            "the earlier $13.5482225 omitted the live2-lineage gap "
            "entirely, and is now only the fallback if the G3 split "
            "attribution is overturned); (c) cost completeness as "
            "a necessary condition for PASS — ACCEPTED; the adjudicator "
            "was fixed (make_live3_results.py SHA 77f48658…, decide_verdict "
            "added) and the verdict is INCONCLUSIVE on disk, but the R3 "
            "Drive copies were stale pre-fix versions (live3_verdict.json "
            "still PASS; make_live3_results.py SHA 275ef98a… without "
            "decide_verdict), so GPT could not verify the fix in R3 — see "
            "the R4 section of artifacts/R1/review_package.md for the leak "
            "cause and the re-upload record.",
            "Native channels (raw token IDs, same-model KV, heterogeneous "
            "latent) are unsupported research extensions, not measured here.",
            "The DeepSeek arm ran on the WorkBuddy relay's free bare id "
            "deepseek-v4.1-flash; the free window ends around 2026-11-30, "
            "so the DeepSeek arm is not reproducible on that path afterwards.",
        ],
        "cross_checks": checks,
    }
    return report


def _e(value: object) -> str:
    """HTML-escape one data-derived value (never trust data as markup)."""
    return html.escape(str(value), quote=True)


def render_html(report: dict) -> str:
    """Render the report as a self-contained offline HTML page.

    No <script> at all, no external references, all data escaped. Figures
    are rendered with their unit and sample size from the report dict.
    """
    headline_rows = "\n".join(
        "<tr><td>{label}</td><td>{calls:,d} calls</td>"
        "<td>{pass_rate_display}</td><td>{cost_display}</td>"
        "<td>${cpao} USD per qualified result</td>"
        "<td>{bytes:,d} bytes</td></tr>".format(
            label=_e(row["label"]),
            calls=row["calls"],
            pass_rate_display=_e(row["pass_rate_display"]),
            cost_display=_e(row["cost_display"]),
            cpao=row["cpao_usd"],
            bytes=row["material_bytes_sent"],
        )
        for row in report["headline"])
    comparison_rows = "\n".join(
        "<tr><td>{name}</td><td>{diff}</td><td>{passes}</td>"
        "<td>{cost_ratio}x total cost, {cpao_ratio}x per qualified result</td></tr>".format(
            name=_e(comp["name"].replace("_vs_", " vs ").replace("_", " ")),
            diff=_e(comp["difference_display"]),
            passes="PASS" if comp["passes"] else "FAIL",
            cost_ratio=comp["total_cost_ratio"],
            cpao_ratio=comp["cpao_ratio"],
        )
        for comp in report["comparisons"])
    headline_notes = "\n".join(
        "<p>" + _e(row["label"]) + ": " + _e(row["note"]) + "</p>"
        for row in report["headline"] if row.get("note"))
    comparison_notes = "\n".join(
        "<p>" + _e(comp["name"].replace("_vs_", " vs ").replace("_", " "))
        + ": " + _e(comp["note"]) + "</p>"
        for comp in report["comparisons"] if comp.get("note"))
    failure_rows = "\n".join(
        "<tr><td>{reason}</td><td>{count:,d} runs</td></tr>".format(
            reason=_e(reason), count=count)
        for reason, count in report["failures"]["by_reason"].items())
    event_rows = "\n".join(
        "<tr><td>{kind}</td><td>{start} to {end}</td>"
        "<td>{minutes} minutes</td><td>{desc}</td></tr>".format(
            kind=_e(event["kind"]),
            start=_e(event["start_utc"]),
            end=_e(event["end_utc"]),
            minutes=event["gap_minutes"],
            desc=_e(event["description"]),
        )
        for event in report["events"])
    arm_rows = "\n".join(
        "<tr><td>{archive}</td><td>{count:,d} lines</td>"
        "<td>{ds:,d} deepseek, {oai:,d} openai</td></tr>".format(
            archive=_e(row["archive"]),
            count=row["arm_stopped_lines"],
            ds=row["deepseek_arm_stopped"],
            oai=row["openai_arm_stopped"],
        )
        for row in report["arm_stopped_counts"])
    trace_rows = "\n".join(
        "<details><summary>{key} — {passed}</summary>"
        "<p>Triggered by: {triggered}</p>"
        "<p>Material delivered: {sent:,d} bytes sent of {total:,d} total, "
        "{hit:,d} bytes cache hit; completeness passed: {comp}</p>"
        "<p>Request: system prompt {sha}, prompt v2; full user message "
        "{ev_bytes:,d} bytes{trunc}</p>"
        "<pre>{excerpt}</pre>"
        "<p>Answer: <code>{answer}</code></p>"
        "<p>Score: passed {spassed}; verifier checked "
        "{checked} fields, missing {missing}, mismatches {mismatch}</p>"
        "<p>Attempt: {latency} s, ${priced} USD "
        "({origin}), request {reqid}, revision {rev}</p>"
        "<p>Replay: payload bytes match {pb}, score match {sm}, "
        "control match {cm}</p></details>".format(
            key=_e(run_["key"]),
            passed="PASS" if run_["task_passed"] else "FAIL",
            triggered=_e(run_["triggered_by"]),
            sent=run_["material_delivered"]["offline_bytes_sent"],
            total=run_["material_delivered"]["offline_bytes_total"],
            hit=run_["material_delivered"]["offline_cache_hit_bytes"],
            comp=run_["material_delivered"]["completeness"].get("passed"),
            sha=_e(run_["request_structure"]["system_prompt_sha256"]),
            ev_bytes=run_["request_structure"]["user_evidence_bytes"],
            trunc=(f" (excerpt, {run_['request_structure']['user_evidence_truncated_chars']:,} "
                   "characters omitted)" if run_["request_structure"]["user_evidence_truncated_chars"]
                   else " (full evidence shown)"),
            excerpt=_e(run_["request_structure"]["user_evidence_excerpt"]),
            answer=_e(json.dumps(run_["answer"], sort_keys=True)),
            spassed=run_["score"]["passed"],
            checked=(run_["score"].get("verifier") or {}).get("checked_fields", 0),
            missing=_e((run_["score"].get("verifier") or {}).get("missing", [])),
            mismatch=_e((run_["score"].get("verifier") or {}).get("mismatches", [])),
            latency=run_["attempt"]["latency_seconds"],
            priced=run_["attempt"]["priced_usd"],
            origin=_e(run_["attempt"]["money_origin"]),
            reqid=_e(run_["attempt"]["provider_request_id"]),
            rev=_e(run_["attempt"]["resolved_revision"]),
            pb=run_["replay"]["payload_bytes_match"],
            sm=run_["replay"]["score_match"],
            cm=run_["replay"]["control_match"],
        )
        for run_ in report["trace"]["runs"])
    limitations = "\n".join(
        f"<li>{_e(item)}</li>" for item in report["limitations"])
    costs = report["costs"]
    verdict = report["verdict"]
    experiment = report["experiment"]
    total_runs = sum(row["calls"] for row in report["headline"])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>RelayPatch live3 report — { _e(experiment["experiment_id"])}</title>
<style>
body {{ font-family: sans-serif; max-width: 900px; margin: 2em auto; padding: 0 1em; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #999; padding: 0.4em; text-align: left; vertical-align: top; }}
pre {{ white-space: pre-wrap; word-break: break-word; background: #f4f4f4; padding: 0.5em; }}
details {{ margin: 0.5em 0; border: 1px solid #ccc; padding: 0.5em; }}
</style>
</head>
<body>
<h1>RelayPatch live3 experiment report</h1>
<p>Experiment: {_e(experiment["experiment_id"])} — Verdict: <strong>{_e(verdict["verdict"])}</strong></p>
<p>{_e(verdict["reason"])}</p>
<p>Formal sample: {verdict["formal_n_tasks"]:,} tasks; conservative formal N required: {verdict["formal_n_required_conservative"]:,} tasks. Coverage complete: {verdict["coverage_complete"]}. Cost complete: {verdict["cost_complete"]} (invoice unknown; {verdict["unknown_cost_runs"]:,} runs of {total_runs:,d} have unknown cost).</p>
<p>Models: OpenAI {_e(experiment["models"]["openai"])}; DeepSeek {_e(experiment["models"]["deepseek"])}. Prompt {_e(experiment["prompt_version"])}, SHA {_e(experiment["prompt_sha256"])}. Task list SHA {_e(experiment["task_list_sha256"])}. Seed {experiment["seed"]:,}.</p>

<h2>Headline by condition ({total_runs:,d} runs; {verdict["formal_n_tasks"]:,} tasks; 3 repeats x 2 providers per task-condition)</h2>
<table>
<tr><th>Condition</th><th>Calls</th><th>Pass rate</th><th>Cost</th><th>Cost per qualified result</th><th>Material sent</th></tr>
{headline_rows}
</table>
{headline_notes}

<h2>Primary comparisons (non-inferiority bound −2 pp; paired bootstrap 10,000 resamples, task as unit, Holm-adjusted)</h2>
<table>
<tr><th>Comparison</th><th>Difference</th><th>Bound</th><th>Cost</th></tr>
{comparison_rows}
</table>
{comparison_notes}

<h2>Cost (three columns: provider raw usage, list-price estimate, invoice)</h2>
<p>Priced (list-price estimate): ${costs["priced_usd"]} USD over {total_runs:,d} runs. Reconciled total: ${costs["reconciled_usd"]} USD. Invoice: <strong>{_e(costs["invoice_usd"])}</strong> (no invoice received; never rendered as 0). Reserved total: ${costs["reserved_usd"]} USD. Held for unknown-cost runs: ${costs["held_usd"]} USD. Unknown-cost runs: {costs["unknown_cost_runs"]:,} runs of {total_runs:,d}. Cost per qualified result: ${costs["cpao_usd"]} USD (partial: unknown-cost runs excluded).</p>
<p>Provider-reported usage over {total_runs:,d} runs: {costs["input_tokens_total"]:,} input tokens, {costs["output_tokens_total"]:,} output tokens, {costs["cached_tokens_total"]:,} cached tokens, {costs["reasoning_tokens_total"]:,} reasoning tokens. {_e(costs["note"])}</p>

<h2>Failures ({report["failures"]["failed_runs"]:,} failed runs of {total_runs:,d})</h2>
<p>Harness errors: {report["failures"]["harness_errors"]:,} runs (FD-leak cluster; 0 attempts). Transport errors: {report["failures"]["transport_errors"]:,} runs. Other failed runs: {report["failures"]["other_failed_runs"]:,} runs. {_e(report["failures"]["note"])}</p>
<table>
<tr><th>Reason</th><th>Runs</th></tr>
{failure_rows}
</table>

<h2>Events (who triggered the model, what was delivered, why it fell back)</h2>
<p>Every model call was triggered by the run_live3.py worker for one (task, condition, repeat, provider); the material delivered was that condition's offline payload (see the trace). The runner stopped twice; the watchdog restarted it both times.</p>
<table>
<tr><th>Kind</th><th>Window (UTC)</th><th>Length</th><th>What happened</th></tr>
{event_rows}
</table>
<table>
<tr><th>Archived stderr</th><th>ARM STOPPED lines</th><th>Split</th></tr>
{arm_rows}
</table>

<h2>Replayable trace — task { _e(report["trace"]["task_id"])}</h2>
<p>{_e(report["trace"]["objective"])} Cluster: {_e(report["trace"]["cluster"])}; split: {_e(report["trace"]["split"])}; kind: {_e(report["trace"]["kind"])}. Required material: {_e(", ".join(report["trace"]["required_material"]))}.</p>
<p>{_e(report["trace"]["mechanism"])}</p>
<p>Per-condition over all {report["trace"]["runs_total"]:,} runs of this task: {"; ".join(f"{_e(c)}: {v['passed']}/{v['runs']} passed ({v['pass_rate_pct']}%)" for c, v in report["trace"]["per_condition"].items())}.</p>
<p>Replay: {_e(report["trace"]["replay_command"])}</p>
{trace_rows}

<h2>Limitations</h2>
<ul>
{limitations}
</ul>
<p>Strict-reading verdict: {_e(verdict["strict_reading_verdict"])}. {_e(verdict["strict_reading_note"])}</p>
<p>Cross-checks against the raw records: {", ".join(f"{_e(k)}={v}" for k, v in report["cross_checks"].items())}.</p>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    """CLI: build the report JSON and the HTML page.

    Usage: python -m relaypatch.report --run-json <path> --verdict-json <path>
    --preregistration <path> --tasks <path> --runs-jsonl <path>
    --output <report.json> --html <report.html> [--stderr-archive <path> ...]
    """
    import argparse

    parser = argparse.ArgumentParser(prog="relaypatch.report")
    parser.add_argument("--run-json", required=True)
    parser.add_argument("--verdict-json", required=True)
    parser.add_argument("--preregistration", required=True)
    parser.add_argument("--tasks", required=True)
    parser.add_argument("--runs-jsonl", required=True)
    parser.add_argument("--trace-task", default=TRACE_TASK_ID)
    parser.add_argument("--stderr-archive", action="append", default=[])
    parser.add_argument("--output", required=True)
    parser.add_argument("--html", required=True)
    args = parser.parse_args(argv)

    report = build_report(
        run_path=args.run_json,
        verdict_path=args.verdict_json,
        prereg_path=args.preregistration,
        tasks_path=args.tasks,
        runs_jsonl_path=args.runs_jsonl,
        trace_task_id=args.trace_task,
        stderr_archives=args.stderr_archive,
    )
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(
        json.dumps(report, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    Path(args.html).parent.mkdir(parents=True, exist_ok=True)
    Path(args.html).write_text(render_html(report), encoding="utf-8")
    print(json.dumps({
        "verdict": report["verdict"]["verdict"],
        "records": sum(row["calls"] for row in report["headline"]),
        "trace_replay_all_match": all(
            run_["replay"]["payload_bytes_match"]
            and run_["replay"]["score_match"]
            and run_["replay"]["control_match"]
            for run_ in report["trace"]["runs"]),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
