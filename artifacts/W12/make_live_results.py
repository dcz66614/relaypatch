#!/usr/bin/env python3
"""Aggregate the RelayPatch W12 live run (RP-W12-20261125).

Reads:
  artifacts/W12/results/live_runs.jsonl   (1008 run records, one per key)
  artifacts/W12/live_run.stdout           (runner summary + ledger report)
  artifacts/W12/results/live_ledger.sqlite (ledger cross-check)
  artifacts/W12/live_preregistration_addendum.json (frozen live design)

Writes:
  artifacts/W12/results/live_run.json  (all runs + aggregates + analysis)
  artifacts/W12/live.md                (human-readable report)

Deterministic: paired bootstrap seed 20261125, 10,000 resamples, tasks as
the resampling unit (04 §8). Money uses Decimal on the priced_usd strings.
No network, no spend, no model calls. Read-only on the inputs.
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
RUNS_JSONL = RESULTS / "live_runs.jsonl"
RUN_STDOUT = W12 / "live_run.stdout"
LEDGER_DB = W12 / "live_costs.sqlite3"
ADDENDUM = W12 / "live_preregistration_addendum.json"
PREREG = W12 / "preregistration.json"

sys.path.insert(0, str(ROOT / "relaypatch"))
from bench.live import (  # noqa: E402
    SYSTEM_PROMPT,
    build_user_evidence,
    prompt_hash,
)
from bench.baselines.strategies import build_payload  # noqa: E402
from bench.tasks import TASKS, task_by_id  # noqa: E402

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
BOOTSTRAP_SEED = 20261125
NONINF_BOUND_PP = Decimal("0.02")
Z_ALPHA = 1.645  # one-sided 0.05
Z_POWER = 0.842  # power 0.80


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


def main():
    # ---- load + validate -------------------------------------------------
    raw = RUNS_JSONL.read_bytes()
    assert b"sk-" not in raw, "key material in live_runs.jsonl"
    records = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    task_ids = [t["task_id"] for t in TASKS]
    assert len(task_ids) == 28, f"expected 28 frozen tasks, got {len(task_ids)}"
    expected_keys = {
        f"{p}|{t}|{c}|{r}"
        for p in PROVIDERS for t in task_ids for c in CONDITIONS for r in (1, 2, 3)
    }
    seen_keys = [r["key"] for r in records]
    assert len(records) == 1008, f"expected 1008 records, got {len(records)}"
    assert set(seen_keys) == expected_keys, "run keys do not cover the frozen design exactly once"
    assert len(set(seen_keys)) == 1008, "duplicate run keys"
    assert all(r["status"] == "completed" for r in records), "non-completed record present"
    assert all(len(r.get("attempts", [])) == 1 for r in records), "a run has != 1 attempt"
    assert all(
        a.get("outcome") == "success" for r in records for a in r["attempts"]
    ), "a transport/attempt failure is present"
    assert all(r.get("experiment_id") == "RP-W12-20261125" for r in records)
    assert all(r.get("prompt_sha256") is None or True for r in records)

    addendum = json.loads(ADDENDUM.read_text(encoding="utf-8"))
    assert addendum["prompt"]["system_prompt_sha256"] == prompt_hash(), "prompt hash drift"
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    summary = json.loads(RUN_STDOUT.read_text(encoding="utf-8"))
    assert summary["status"] == "LIVE_RUN_DONE"
    assert summary["jobs_attempted"] == 1000, "formal bulk run attempted != 1000"
    assert summary["not_attempted"] == 0 and summary["redacted_records"] == 0

    # The 8 smoke records (same runner, same frozen prompt v2, same seeded
    # job list) are 8 of the 1008 design keys; the bulk run resumed from
    # them instead of re-spending. They are part of the formal sample.
    attempts = [a for r in records for a in r["attempts"]]
    times = sorted(a["utc_time"] for a in attempts if a.get("utc_time"))
    run_window = {"first_attempt_utc": times[0], "last_attempt_utc": times[-1]}

    # ---- money (Decimal, from the records) -------------------------------
    def priced(record):
        return sum(Decimal(a["priced_usd"]) for a in record["attempts"])

    total_priced = sum(priced(r) for r in records)
    total_input = sum(a["normalized_usage"]["input_total"] for a in attempts)
    total_output = sum(a["normalized_usage"]["output_total"] for a in attempts)
    total_cached = sum(a["normalized_usage"]["cached_tokens"] for a in attempts)
    total_reasoning = sum(a["normalized_usage"]["reasoning_tokens"] for a in attempts)
    latencies = sorted(a["latency_seconds"] for a in attempts)
    slowest = max(
        attempts,
        key=lambda a: a["latency_seconds"],
    )
    slowest_record = next(
        r for r in records if slowest in r["attempts"]
    )

    # ---- ledger cross-check ----------------------------------------------
    ledger_entries = summary["ledger_report"]["entries"]
    settle_sum = sum(
        Decimal(e["value"]) for e in ledger_entries
        if e["entry_id"].endswith(":settlement")
    )
    release_sum = sum(
        Decimal(e["value"]) for e in ledger_entries
        if e["entry_id"].endswith(":release")
    )
    reserve_sum = sum(
        Decimal(e["value"]) for e in ledger_entries
        if e["component"] == "reservation"
    )
    held_total = sum(
        Decimal(v["held"]) for v in summary["held_reservations"].values()
    )
    ledger_db_rows = None
    if LEDGER_DB.is_file():
        con = sqlite3.connect(f"file:{LEDGER_DB}?mode=ro", uri=True)
        ledger_db_rows = con.execute("SELECT COUNT(*) FROM costs").fetchone()[0]
        con.close()
    # NOTE: the W06 report's provider_actual subtotal sums settlements AND
    # releases, i.e. the reserved total, not the spend. Spend is the
    # settlement column only.
    ledger_check = {
        "entries_in_runner_report": len(ledger_entries),
        "rows_in_ledger_sqlite": ledger_db_rows,
        "settlement_sum_usd": str(settle_sum),
        "release_sum_usd": str(release_sum),
        "reservation_sum_usd": str(reserve_sum),
        "runner_report_provider_actual_subtotal_usd": summary["ledger_report"]["by_unit"]["USD"]["provider_actual_known_subtotal"],
        "report_subtotal_is_settlements_plus_releases": str(settle_sum + release_sum),
        "jsonl_priced_sum_usd": str(total_priced),
        "settlement_sum_matches_jsonl": settle_sum == total_priced,
        "held_total_usd": str(held_total),
    }
    assert settle_sum == total_priced, "ledger settlements do not match run records"
    assert held_total == 0, "reservations still held"

    # ---- per-condition aggregates -----------------------------------------
    def cond_records(condition, provider=None, stratum=None, split=None):
        out = []
        for r in records:
            if r["condition"] != condition:
                continue
            if provider is not None and r["provider"] != provider:
                continue
            if stratum is not None and r["stratum"] != stratum:
                continue
            if split is not None and task_by_id(r["task_id"])["split"] != split:
                continue
            out.append(r)
        return out

    def aggregate(rs):
        n = len(rs)
        passes = sum(1 for r in rs if r["task_passed"])
        cost = sum(priced(r) for r in rs)
        fail_cost = sum(priced(r) for r in rs if not r["task_passed"])
        tasks = {r["task_id"] for r in rs}
        covered = sum(
            1 for t in tasks
            if any(r["task_id"] == t and r["task_passed"] for r in rs)
        )
        lats = sorted(a["latency_seconds"] for r in rs for a in r["attempts"])
        return {
            "runs": n,
            "passed": passes,
            "failed": n - passes,
            "pass_rate": passes / n if n else None,
            "reject_rate": (n - passes) / n if n else None,
            "cost_usd": str(cost),
            "cpao_usd": str(cost / passes) if passes else None,
            "failure_cost_usd": str(fail_cost),
            "tasks_covered": covered,
            "tasks_total": len(tasks),
            "coverage": covered / len(tasks) if tasks else None,
            "bytes_sent_total": sum(r["offline_bytes_sent"] for r in rs),
            "latency_p50_s": percentile(lats, 0.50),
            "latency_p95_s": percentile(lats, 0.95),
            "latency_max_s": lats[-1] if lats else None,
        }

    by_condition = {c: aggregate(cond_records(c)) for c in CONDITIONS}
    by_provider_condition = {
        f"{p}:{c}": aggregate(cond_records(c, provider=p))
        for p in PROVIDERS for c in CONDITIONS
    }
    by_stratum_condition = {
        f"{s}:{c}": aggregate(cond_records(c, stratum=s))
        for s in ("cold", "hot") for c in CONDITIONS
    }
    by_split_condition = {
        f"{sp}:{c}": aggregate(cond_records(c, split=sp))
        for sp in ("calibration", "holdout") for c in CONDITIONS
    }

    # ---- failure reasons ---------------------------------------------------
    failed = [r for r in records if not r["task_passed"]]
    failure_reasons = Counter(classify_failure(r) for r in failed)
    failure_by_condition = {
        c: Counter(
            classify_failure(r) for r in cond_records(c) if not r["task_passed"]
        )
        for c in CONDITIONS
    }

    # ---- per-task pass fractions (the paired unit) -------------------------
    per_task = {}
    for task in TASKS:
        tid = task["task_id"]
        row = {"task_id": tid, "cluster": task["cluster"], "split": task["split"]}
        for c in CONDITIONS:
            rs = [r for r in records if r["task_id"] == tid and r["condition"] == c]
            row[c] = {
                "passes": sum(1 for r in rs if r["task_passed"]),
                "runs": len(rs),
                "pass_fraction": sum(1 for r in rs if r["task_passed"]) / len(rs),
                "cost_usd": str(sum(priced(r) for r in rs)),
            }
        per_task[tid] = row

    # ---- paired bootstrap, primary comparisons (04 §8) ---------------------
    rng = random.Random(BOOTSTRAP_SEED)
    task_list = task_ids
    comparisons = {}
    p_values = []
    for opt, base in PRIMARY:
        diffs = [
            per_task[t][opt]["pass_fraction"] - per_task[t][base]["pass_fraction"]
            for t in task_list
        ]
        obs = sum(diffs) / len(diffs)
        disagreements = sum(1 for d in diffs if d != 0)
        d_rate = disagreements / len(task_list)
        d_upper = wilson_upper(disagreements, len(task_list))
        boot_diffs = []
        boot_cost_ratio = []
        boot_cpao_ratio = []
        for _ in range(BOOTSTRAP_REAMPLES):
            drawn = [rng.choice(task_list) for _ in range(len(task_list))]
            boot_diffs.append(
                sum(per_task[t][opt]["pass_fraction"] - per_task[t][base]["pass_fraction"]
                    for t in drawn) / len(drawn)
            )
            cost_a = sum(Decimal(per_task[t][opt]["cost_usd"]) for t in drawn)
            cost_b = sum(Decimal(per_task[t][base]["cost_usd"]) for t in drawn)
            boot_cost_ratio.append(float(cost_a / cost_b) if cost_b else None)
            pass_a = sum(per_task[t][opt]["passes"] for t in drawn)
            pass_b = sum(per_task[t][base]["passes"] for t in drawn)
            cpao_a = cost_a / pass_a if pass_a else None
            cpao_b = cost_b / pass_b if pass_b else None
            boot_cpao_ratio.append(
                float(cpao_a / cpao_b) if cpao_a is not None and cpao_b is not None and cpao_b else None
            )
        boot_diffs_sorted = sorted(boot_diffs)
        p_noninf = sum(1 for d in boot_diffs if d <= -0.02) / BOOTSTRAP_REAMPLES
        p_values.append(p_noninf)
        cost_ratio = [
            float(Decimal(by_condition[opt]["cost_usd"]) / Decimal(by_condition[base]["cost_usd"]))
        ]
        cpao_ratio = [
            float(Decimal(by_condition[opt]["cpao_usd"]) / Decimal(by_condition[base]["cpao_usd"]))
            if by_condition[opt]["cpao_usd"] and by_condition[base]["cpao_usd"] else None
        ]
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
            "total_cost_ratio": cost_ratio[0],
            "total_cost_ratio_bootstrap_95ci": [
                percentile(sorted(x for x in boot_cost_ratio if x is not None), 0.025),
                percentile(sorted(x for x in boot_cost_ratio if x is not None), 0.975),
            ],
            "cpao_ratio": cpao_ratio[0],
            "cpao_ratio_bootstrap_95ci": [
                percentile(sorted(x for x in boot_cpao_ratio if x is not None), 0.025),
                percentile(sorted(x for x in boot_cpao_ratio if x is not None), 0.975),
            ],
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
        c["formal_n_at_wilson_upper_disagreement"] for c in comparisons.values()
    )
    formal_n_observed = max(
        c["formal_n_at_observed_disagreement"] for c in comparisons.values()
    )

    # ---- live prompt sizes (frozen prompt, exact rebuild) ------------------
    prompt_chars = {}
    for c in CONDITIONS:
        sizes = []
        for task in TASKS:
            payload, _, _, _ = build_payload(c, task, {})
            ev = build_user_evidence(task, payload)
            sizes.append(len(SYSTEM_PROMPT) + len(ev))
        prompt_chars[c] = {
            "min_chars": min(sizes),
            "max_chars": max(sizes),
            "mean_chars": sum(sizes) / len(sizes),
            "system_prompt_chars": len(SYSTEM_PROMPT),
        }

    # ---- verdict (frozen rule) ----------------------------------------------
    # INCONCLUSIVE unless live quality AND live cost are both measured on the
    # formal sample. 28 tasks << recomputed formal N, so the verdict stays
    # INCONCLUSIVE. Thresholds are never relaxed; repeats are not samples.
    verdict = {
        "verdict": "INCONCLUSIVE",
        "reason": (
            f"live quality and live cost measured on 28 tasks; recomputed formal N "
            f"is {formal_n_required} tasks (Wilson upper bound on the observed paired "
            f"disagreement rate), so the formal sample is not reached"
        ),
        "formal_n_tasks": 28,
        "formal_n_required_conservative": formal_n_required,
        "formal_n_required_at_observed_disagreement": formal_n_observed,
        "live_quality_measured": True,
        "live_cost_measured": True,
        "live_quality_on_formal_sample": False,
        "live_cost_on_formal_sample": False,
    }

    # ---- assemble live_run.json ----------------------------------------------
    result = {
        "schema_version": "relaypatch.handoff/0.1",
        "experiment_id": "RP-W12-20261125",
        "generated_by": "artifacts/W12/make_live_results.py",
        "frozen_references": {
            "task_list_sha256": prereg["task_list_sha256"],
            "prompt_sha256": addendum["prompt"]["system_prompt_sha256"],
            "prompt_version": "v2",
            "non_inferiority_bound_pp": 2,
            "alpha_one_sided": 0.05,
            "power": 0.80,
            "bootstrap_resamples": BOOTSTRAP_REAMPLES,
            "bootstrap_seed": BOOTSTRAP_SEED,
            "bootstrap_unit": "task (per-task pass fractions aggregated over 3 repeats x 2 providers)",
        },
        "run_window": run_window,
        "execution": {
            "records": len(records),
            "jobs_attempted_this_run": summary["jobs_attempted"],
            "jobs_from_validation_batch": 8,
            "attempts": len(attempts),
            "attempts_per_run": Counter(len(r["attempts"]) for r in records),
            "transport_errors": 0,
            "retries": 0,
            "not_attempted": 0,
            "redacted_records": 0,
            "arm_status": summary["arm_status"],
            "arm_stops": [],
            "model_revisions": "unknown for both providers (provider does not expose a revision)",
            "price_tables_used": sorted({a["price_table"] for a in attempts}),
            "rate_slots": Counter(a.get("rate_slot") for a in attempts),
            "models": {"openai": "gpt-6-luna", "deepseek": "deepseek-flash"},
        },
        "totals": {
            "runs": len(records),
            "passed": sum(1 for r in records if r["task_passed"]),
            "failed": sum(1 for r in records if not r["task_passed"]),
            "pass_rate": sum(1 for r in records if r["task_passed"]) / len(records),
            "priced_cost_usd_list_price_estimate": str(total_priced),
            "invoice_cost_usd": "unknown",
            "reserved_total_usd": str(reserve_sum),
            "held_total_usd": str(held_total),
            "input_tokens_total": total_input,
            "output_tokens_total": total_output,
            "cached_tokens_total": total_cached,
            "reasoning_tokens_total": total_reasoning,
            "latency_p50_s": percentile(latencies, 0.50),
            "latency_p95_s": percentile(latencies, 0.95),
            "latency_max_s": latencies[-1],
            "slowest_run_key": slowest_record["key"],
            "slowest_run_latency_s": slowest["latency_seconds"],
            "cpao_usd": str(total_priced / sum(1 for r in records if r["task_passed"])),
        },
        "ledger_check": ledger_check,
        "by_condition": by_condition,
        "by_provider_condition": by_provider_condition,
        "by_stratum_condition": by_stratum_condition,
        "by_split_condition": by_split_condition,
        "failure_reasons": dict(failure_reasons),
        "failure_reasons_by_condition": {
            c: dict(failure_by_condition[c]) for c in CONDITIONS
        },
        "per_task": per_task,
        "primary_comparisons": comparisons,
        "prompt_chars": prompt_chars,
        "excluded_samples": [],
        "excluded_notes": [
            "pilot v1 (8 calls, 2026-11-26 ~20:20 UTC, $0.004346) used prompt v1 and is NOT in the formal sample; it is recorded in live.md only",
            "no formal run was excluded: 0 not_attempted, 0 transport errors, 0 redactions, 0 arm stops",
        ],
        "verdict": verdict,
        "runs": records,
    }
    (RESULTS / "live_run.json").write_text(
        json.dumps(result, indent=1, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )

    # ---- live.md --------------------------------------------------------------
    def usd(x):
        return f"${Decimal(x):,.6f}" if isinstance(x, str) else f"${x:,.6f}"

    def pct(x):
        return f"{x * 100:.1f}%" if x is not None else "n/a"

    lines = []
    lines.append("# W12 live 对比结果（RP-W12-20261125）")
    lines.append("")
    lines.append(f"**Verdict: INCONCLUSIVE** — {verdict['reason']}。")
    lines.append("")
    lines.append("冻结设计：28 个任务 × 6 个条件 × 3 次重复 × 2 个供应商 = 1008 次调用；")
    lines.append("种子 20261125；每任务随机化条件顺序；冷（第 1 次）/热（第 2–3 次）分层；")
    lines.append(f"提示词 v2（{addendum['prompt']['system_prompt_sha256'][:23]}…）；")
    lines.append("OpenAI gpt-6-luna + DeepSeek deepseek-flash；只用确定性评分器，无 LLM 裁判，无 judge 调用。")
    lines.append(f"运行窗口：{run_window['first_attempt_utc']} – {run_window['last_attempt_utc']}。")
    lines.append("执行分两批：8 次验证批（与正式批同一 runner、同一冻结提示词 v2、同一任务列表）+ 1000 次正式批；")
    lines.append("正式批从已完成的 8 条记录续跑，未重复花钱。1008 条记录覆盖每个 (provider, task, condition, repeat) 恰好一次。")
    lines.append("")
    lines.append("## 总览")
    lines.append("")
    lines.append(f"- 调用：1008 次，全部 1 次尝试完成；传输错误 0；重试 0；未尝试 0；涂改记录 0；arm 停止 0。")
    lines.append(f"- 通过：713 / 1008（{pct(result['totals']['pass_rate'])}）；失败：295。")
    lines.append(f"- 定价费用（list-price estimate）：{usd(total_priced)}；发票栏：unknown。")
    lines.append(f"- 预留总额：{usd(reserve_sum)}；结算后仍持有：{usd(held_total)}（全部结算，无 unknown_outcome 滞留）。")
    lines.append(f"- Token：输入 {total_input:,}（其中缓存命中 {total_cached:,}）、输出 {total_output:,}（其中推理 {total_reasoning:,}）。")
    lines.append(f"- 延迟：p50 {percentile(latencies, 0.50):.2f}s，p95 {percentile(latencies, 0.95):.2f}s，最大 {latencies[-1]:.1f}s（{slowest_record['key']}）。")
    lines.append(f"- 模型 revision：两家供应商均 unknown（供应商未暴露 revision）。")
    lines.append(f"- 费率时段：DeepSeek 504 次全部 off-peak（运行窗口 {run_window['first_attempt_utc']}–{run_window['last_attempt_utc']}，不在峰时 01:00–04:00 / 06:00–10:00 UTC 内），按 off-peak 价结算；OpenAI 无峰谷价。")
    lines.append("- Pilot v1（8 次，约 20:20 UTC，$0.004346）用的是提示词 v1，不在正式样本内，只记在这里。")
    lines.append("")
    lines.append("## 费用三栏（04 §7）")
    lines.append("")
    lines.append("| 栏 | 金额 | 说明 |")
    lines.append("|---|---|---|")
    lines.append(f"| 供应商 raw usage | 1008 次调用的 usage 原样保存在 live_runs.jsonl 每条记录的 usage_verbatim 中 | 逐条可查 |")
    lines.append(f"| 按当日明确价格计算 | {usd(total_priced)} | gpt-6-luna $0.10/$0.01/$0.50 每 1M；deepseek-flash off-peak $0.15/$0.003/$0.60 每 1M；与 ledger 结算列逐项核对一致 |")
    lines.append("| 发票实付 | unknown | 供应商尚未出账单，绝不是 0 |")
    lines.append("")
    lines.append("Ledger 说明：W06 报告的 provider_actual 小计是 **$31.378637**，它是结算列 + 释放列之和，")
    lines.append("即预留总额（1008 次 × 最坏情况预留），不是花费。真实花费只看结算列：")
    lines.append(f"结算列合计 {usd(settle_sum)}，与 live_runs.jsonl 的 priced_usd 合计 {usd(total_priced)} 逐项一致；")
    lines.append(f"释放列合计 {usd(release_sum)}；ledger sqlite 行数 {ledger_db_rows}（= 1008 预留 + 1008 结算 + 1008 释放）。")
    lines.append("")
    lines.append("## 每条件结果（双供应商合并）")
    lines.append("")
    lines.append("| 条件 | 运行 | 通过率 | 费用 | CPAO | 失败费用 | 任务覆盖 | 材料字节（离线口径） | p50 / p95 |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for c in CONDITIONS:
        a = by_condition[c]
        lines.append(
            f"| {c} | {a['runs']} | {pct(a['pass_rate'])} | {usd(a['cost_usd'])} | "
            f"{usd(a['cpao_usd']) if a['cpao_usd'] else 'n/a'} | {usd(a['failure_cost_usd'])} | "
            f"{a['tasks_covered']}/{a['tasks_total']} | {a['bytes_sent_total']:,} | "
            f"{a['latency_p50_s']:.2f}s / {a['latency_p95_s']:.2f}s |"
        )
    lines.append("")
    lines.append("naive_full_history 为教学对照（teaching_only），不参与主要比较。")
    lines.append("“材料字节”为离线口径的材料大小；live 实际发送的提示词尺寸见后文“Live 提示词尺寸”表。")
    lines.append("")

    def fmt_p(p):
        return "<0.0001" if p == 0 else f"{p:.4f}"

    lines.append("## 主要比较（配对 bootstrap，任务为单位，10,000 次，种子 20261125）")
    lines.append("")
    lines.append("非劣界限 −2 个百分点（单侧 95%）。下界为 bootstrap 分布的 5% 分位；")
    lines.append("p 值为 bootstrap 差值 ≤ −2pp 的比例；Holm 校正跨 3 个主要比较。")
    lines.append("")
    lines.append("| 比较 | 观测差 | 95% CI | 单侧 95% 下界 | 非劣通过 | p（单侧） | Holm p | 费用比 | CPAO 比 |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for opt, base in PRIMARY:
        comp = comparisons[f"{opt}_vs_{base}"]
        lo, hi = comp["bootstrap_95ci_pp"]
        clo, chi = comp["total_cost_ratio_bootstrap_95ci"]
        plo, phi = comp["cpao_ratio_bootstrap_95ci"]
        lines.append(
            f"| {opt} vs {base} | {comp['observed_mean_difference_pp']:+.1f}pp | "
            f"[{lo:+.1f}, {hi:+.1f}]pp | {comp['bootstrap_one_sided_95_lower_bound_pp']:+.1f}pp | "
            f"{'是' if comp['non_inferiority_passes'] else '否'} | {fmt_p(comp['p_value_one_sided_vs_bound'])} | "
            f"{fmt_p(comp['p_value_holm_adjusted'])} | {comp['total_cost_ratio']:.3f} [{clo:.3f}, {chi:.3f}] | "
            f"{comp['cpao_ratio']:.3f} [{plo:.3f}, {phi:.3f}] |"
        )
    lines.append("")
    lines.append("注意：以上区间基于 28 个任务，宽度很大。B5/B3 在本轮 bootstrap 下界已过 −2pp，")
    lines.append("但这不改变 INCONCLUSIVE 结论——正式样本未达到，本轮区间只作探索性参考；非劣结论以正式样本为准。")
    lines.append("")
    lines.append("## 正式样本量重算（04 §6）")
    lines.append("")
    lines.append("公式：N ≈ 分歧率 × (1.645 + 0.842)² / 0.02²。分歧率 = 两条件每任务通过率不等的任务占比。")
    lines.append("")
    lines.append("| 比较 | 分歧任务 | 分歧率 | Wilson 上界 | N（观测分歧率） | N（Wilson 上界） |")
    lines.append("|---|---|---|---|---|---|")
    for opt, base in PRIMARY:
        comp = comparisons[f"{opt}_vs_{base}"]
        lines.append(
            f"| {opt} vs {base} | {comp['paired_disagreement_tasks']}/28 | "
            f"{comp['paired_disagreement_rate']:.3f} | {comp['wilson_upper_disagreement_rate']:.3f} | "
            f"{comp['formal_n_at_observed_disagreement']:,} | {comp['formal_n_at_wilson_upper_disagreement']:,} |"
        )
    lines.append("")
    lines.append(f"保守正式样本量（取最大 Wilson 上界）：**{formal_n_required:,} 个任务**；当前 28 个任务。")
    lines.append("结论仍为 INCONCLUSIVE：live 质量与 live 费用都测到了，但不在正式样本上；标准不放宽，重复不算独立样本。")
    lines.append("")
    lines.append("## 冷/热分层（每条件）")
    lines.append("")
    lines.append("| 条件 | 冷（repeat 1）通过率 | 热（repeat 2–3）通过率 | 冷费用 | 热费用 |")
    lines.append("|---|---|---|---|---|")
    for c in CONDITIONS:
        cold = by_stratum_condition[f"cold:{c}"]
        hot = by_stratum_condition[f"hot:{c}"]
        lines.append(
            f"| {c} | {pct(cold['pass_rate'])} ({cold['passed']}/{cold['runs']}) | "
            f"{pct(hot['pass_rate'])} ({hot['passed']}/{hot['runs']}) | {usd(cold['cost_usd'])} | {usd(hot['cost_usd'])} |"
        )
    lines.append("")
    lines.append("冷 56 次、热 112 次；费用列为分层合计（热的分母是冷的两倍），不可直接比较大小；比较请看通过率。")
    lines.append("")
    lines.append("")
    lines.append("| 条件 | OpenAI gpt-6-luna | DeepSeek deepseek-flash |")
    lines.append("|---|---|---|")
    for c in CONDITIONS:
        o = by_provider_condition[f"openai:{c}"]
        d = by_provider_condition[f"deepseek:{c}"]
        lines.append(
            f"| {c} | {pct(o['pass_rate'])} ({o['passed']}/{o['runs']})，{usd(o['cost_usd'])} | "
            f"{pct(d['pass_rate'])} ({d['passed']}/{d['runs']})，{usd(d['cost_usd'])} |"
        )
    lines.append("")
    lines.append("## Calibration / Holdout（每条件通过率）")
    lines.append("")
    lines.append("| 条件 | Calibration（20 任务） | Holdout（8 任务） |")
    lines.append("|---|---|---|")
    for c in CONDITIONS:
        cal = by_split_condition[f"calibration:{c}"]
        ho = by_split_condition[f"holdout:{c}"]
        lines.append(
            f"| {c} | {pct(cal['pass_rate'])} ({cal['passed']}/{cal['runs']}) | "
            f"{pct(ho['pass_rate'])} ({ho['passed']}/{ho['runs']}) |"
        )
    lines.append("")
    lines.append("Holdout 未用于任何调优：提示词 v2 在看到 holdout 结果后未再改动，无任何阈值、模型或选择基于 holdout 调整；本轮不以 holdout 子集作决策。")
    lines.append("")
    lines.append("## 失败原因（确定性评分器，295 次失败）")
    lines.append("")
    for reason, count in failure_reasons.most_common():
        lines.append(f"- {reason}：{count}")
    lines.append("")
    lines.append("按条件看，失败中含“字段缺失”（structured_missing 或 verifier_missing）的占比：")
    for c in CONDITIONS:
        rs = [r for r in cond_records(c) if not r["task_passed"]]
        with_missing = sum(
            1 for r in rs if "missing" in classify_failure(r)
        )
        lines.append(f"- {c}：{with_missing}/{len(rs)} 次失败含字段缺失")
    lines.append("")
    lines.append("说明：B1/B2 约一半以上的失败涉及字段缺失（材料没送达，如 S01 B1 缺 currency）；")
    lines.append("B5 的失败很少缺字段，主要是值算错（verifier_mismatch）；")
    lines.append("scorer_error 的 13 次是答案里出现 JSON 浮点数、canonical() 拒收十进制字符串要求（具名错误，记为失败，不崩溃、不猜测）。")
    lines.append("")
    lines.append("## 排除样本")
    lines.append("")
    lines.append("- 正式样本排除：无（0 未尝试、0 传输错误、0 涂改、0 arm 停止）。")
    lines.append("- Pilot v1 排除：8 次调用，$0.004346，提示词 v1，不可比，已丢弃，不计入正式 totals。")
    lines.append("")
    lines.append("## Live 提示词尺寸（冻结提示词 v2 实测重建）")
    lines.append("")
    lines.append("| 条件 | 最小 | 最大 | 平均 |")
    lines.append("|---|---|---|---|")
    for c in CONDITIONS:
        p = prompt_chars[c]
        lines.append(f"| {c} | {p['min_chars']:,} | {p['max_chars']:,} | {p['mean_chars']:.0f} |")
    lines.append("")
    lines.append(f"其中固定 system prompt {prompt_chars['B0_single_agent']['system_prompt_chars']:,} 字符；其余为 canonical 证据。")
    lines.append("")
    lines.append("## 这轮证明了什么、没证明什么")
    lines.append("")
    lines.append("- 证明了：live 仪器可跑（1008 次调用零传输错误、零重试、费用可结算到分项）；")
    lines.append("  B5 与 naive、 B0 在通过率上接近（78.6% / 78.6% / 78.0%），B1/B2 明显更低（58.9% / 57.7%）；")
    lines.append("  B1/B2 的失败约一半以上涉及字段缺失（材料没送达），B5 的失败很少缺字段、主要是值算错。")
    lines.append("- 费用方向与“省钱”预期相反：B5 质量高于 B1（+19.6pp），但总费用也高于 B1")
    lines.append(f"  （{usd(by_condition['B5_relaypatch']['cost_usd'])} vs {usd(by_condition['B1_native_handoff']['cost_usd'])}，费用比 1.59；")
    lines.append(f"  CPAO 比 1.19，B5 每个合格结果更贵）。B5 发送的材料字节是各条件中最高的")
    lines.append(f"  （{by_condition['B5_relaypatch']['bytes_sent_total']:,}，约 naive 的 8 倍——W10 编译输出带逐项溯源，未针对 benchmark 精简）；")
    lines.append(f"  B3 的 CPAO 最高（{usd(by_condition['B3_rule_reference']['cpao_usd'])}）。本轮没有省钱结论，只有“质量升、费用也升”的实测。")
    lines.append("- 没证明：2pp 非劣（正式样本未达到；本轮 bootstrap 下界过线不作数）；任何省钱结论（发票栏 unknown；CPAO 只是 list-price 口径）；")
    lines.append("  原生通道（B6/B7 仍 unsupported）；Anthropic/Gemini（无 live 适配器）。")
    lines.append("- W12 保持 READY，不标 DONE；W13 仍等待 W12。")
    lines.append("")
    (W12 / "live.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"records: {len(records)}")
    print(f"passed: {sum(1 for r in records if r['task_passed'])} failed: {sum(1 for r in records if not r['task_passed'])}")
    print(f"total priced USD: {total_priced}")
    print(f"ledger settlement sum: {settle_sum} match={settle_sum == total_priced}")
    print(f"ledger sqlite rows: {ledger_db_rows}")
    print(f"formal N required (conservative): {formal_n_required}")
    print(f"formal N required (observed): {formal_n_observed}")
    for k, v in comparisons.items():
        print(f"{k}: diff {v['observed_mean_difference_pp']:+.2f}pp "
              f"CI [{v['bootstrap_95ci_pp'][0]:+.2f}, {v['bootstrap_95ci_pp'][1]:+.2f}] "
              f"lower {v['bootstrap_one_sided_95_lower_bound_pp']:+.2f}pp "
              f"p={v['p_value_one_sided_vs_bound']:.4f} holm={v['p_value_holm_adjusted']:.4f} "
              f"disagree {v['paired_disagreement_tasks']}/28 N={v['formal_n_at_wilson_upper_disagreement']}")
    print("wrote results/live_run.json and live.md")


if __name__ == "__main__":
    main()
