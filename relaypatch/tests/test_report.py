"""W13: report builder and HTML renderer.

Offline tests only: no network, no model calls, no spend. The fixture is
built with the same deterministic bench code the runner used, so the
trace replay in the report is checked against independently rebuilt
payloads and scores.
"""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from bench.baselines.strategies import run_baseline
from bench.control_ops import run_control_op
from bench.live import prompt_hash, score_live_answer
from bench.tasks import task_by_id
from relaypatch import RelayError
from relaypatch.report import (
    CORRECTED_STRICT_READING_NOTE,
    CORRECTED_VERDICT_REASON,
    _attempt_gaps,
    build_report,
    render_html,
)


def _load_validate_report():
    """Load artifacts/W13/validate_report.py as a module (it is a
    script, not a package module). Importing it only defines helpers;
    main() runs only under __main__."""
    path = (Path(__file__).resolve().parents[2] / "artifacts" / "W13"
            / "validate_report.py")
    spec = importlib.util.spec_from_file_location("validate_report_r7", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_VALIDATE_REPORT = _load_validate_report()


def _fixture(tmp: Path) -> dict[str, str]:
    """Write a minimal but internally consistent W13 input set.

    Two records for task P01_repeat_ack (B5 passes, B1 fails), built with
    the real bench functions so the trace replay matches by construction.
    """
    task = task_by_id("P01_repeat_ack")
    control = run_control_op(task["control_op"]["op"])
    records = []
    priced_total = Decimal("0")
    for condition, drop_last in (("B5_relaypatch", False), ("B1_native_handoff", True)):
        baseline = run_baseline(condition, task, {})
        required = list(task["required_material"])
        answer = {f: task["object"][f] for f in required}
        if drop_last:
            answer.pop(required[-1])
        score = score_live_answer(task, answer, control)
        priced = "0.0000100"
        priced_total += Decimal(priced)
        records.append({
            "key": f"openai|P01_repeat_ack|{condition}|1",
            "task_id": "P01_repeat_ack",
            "condition": condition,
            "provider": "openai",
            "repeat": 1,
            "stratum": "cold",
            "status": "completed",
            "task_passed": score["passed"],
            "reason": "",
            "attempts": [{
                "attempt": 1,
                "latency_seconds": 1.5,
                "priced_usd": priced,
                "money_origin": "list_price_estimate",
                "provider_request_id": "chatcmpl-test",
                "resolved_revision": "unknown",
                "utc_time": "2026-11-28T16:33:31Z",
                "normalized_usage": {"input_total": 100, "output_total": 10},
            }],
            "offline_bytes_sent": baseline["bytes_sent"],
            "offline_bytes_total": baseline["bytes_total"],
            "offline_cache_hit_bytes": baseline["cache_hit_bytes"],
            "offline_completeness": baseline["completeness"],
            "answer": answer,
            "score": score,
            "control": control,
            "configured_model": "gpt-6-luna",
            "returned_model": "gpt-6-luna",
            "experiment_id": "RP-W12-20261128-live3",
            "schema_version": "relaypatch.handoff/0.1",
        })
    runs_jsonl = tmp / "runs.jsonl"
    runs_jsonl.write_text(
        "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    run = {
        "schema_version": "relaypatch.handoff/0.1",
        "experiment_id": "RP-W12-20261128-live3",
        "frozen_references": {
            "task_list_sha256": "sha256:fixture",
            "prompt_sha256": prompt_hash(),
            "prompt_version": "v2",
            "non_inferiority_bound_pp": 2,
            "alpha_one_sided": 0.05,
            "power": 0.8,
            "bootstrap_resamples": 10000,
            "bootstrap_seed": 20261129,
            "bootstrap_unit": "task",
        },
        "run_window": {
            "first_attempt_utc": "2026-11-28T16:33:31Z",
            "last_attempt_utc": "2026-11-28T16:33:35Z",
            "live3_fresh_attempts_window": {
                "first_attempt_utc": "2026-11-28T16:33:31Z",
                "last_attempt_utc": "2026-11-28T16:33:35Z",
            },
        },
        "totals": {
            "runs": 2,
            "passed": 1,
            "failed": 1,
            "pass_rate": 0.5,
            "priced_cost_usd_list_price_estimate": str(priced_total),
            "reconciled_total_cost_usd": str(priced_total),
            "invoice_cost_usd": "unknown",
            "reserved_total_usd": "0.1000000",
            "held_total_usd": "0.0000000",
            "input_tokens_total": 200,
            "output_tokens_total": 20,
            "cached_tokens_total": 0,
            "reasoning_tokens_total": 5,
            "cpao_usd": "0.0000200",
            "cpao_partial": False,
            "unknown_cost_runs": 0,
            "known_cost_only_note": "fixture",
        },
        "by_condition": {
            "B5_relaypatch": {
                "runs": 1, "passed": 1, "failed": 0, "pass_rate": 1.0,
                "cost_usd": "0.0000100", "cpao_usd": "0.0000100",
                "bytes_sent_total": records[0]["offline_bytes_sent"],
                "tasks_covered": 1, "tasks_total": 1,
            },
            "B1_native_handoff": {
                "runs": 1, "passed": 0, "failed": 1, "pass_rate": 0.0,
                "cost_usd": "0.0000100", "cpao_usd": "0.0000200",
                "bytes_sent_total": records[1]["offline_bytes_sent"],
                "tasks_covered": 1, "tasks_total": 1,
            },
        },
        "primary_comparisons": {
            "B5_relaypatch_vs_B1_native_handoff": {
                "observed_mean_difference_pp": 100.0,
                "bootstrap_one_sided_95_lower_bound_pp": 90.0,
                "non_inferiority_bound_pp": -2.0,
                "non_inferiority_passes": True,
                "p_value_holm_adjusted": 0.0,
                "paired_disagreement_tasks": 1,
                "total_cost_ratio": 1.0,
                "cpao_ratio": 0.5,
            },
        },
        "verdict": {
            "verdict": "PASS",
            "reason": "fixture",
            "formal_n_tasks": 1,
            "formal_n_required_conservative": 1,
            "strict_reading_verdict": "PASS",
            "strict_reading_note": "fixture",
            "coverage_complete": True,
            "cost_complete": True,
            "unknown_cost_runs": 0,
            "harness_errors": 0,
            "transport_failures": 0,
        },
    }
    run_path = tmp / "run.json"
    run_path.write_text(json.dumps(run), encoding="utf-8")
    verdict_path = tmp / "verdict.json"
    verdict_path.write_text(json.dumps(run["verdict"]), encoding="utf-8")
    prereg_path = tmp / "prereg.json"
    prereg_path.write_text(json.dumps({"experiment_id": "fixture"}), encoding="utf-8")
    tasks_path = tmp / "tasks.json"
    tasks_path.write_text(json.dumps([task]), encoding="utf-8")
    empty_stderr = tmp / "empty.stderr"
    empty_stderr.write_text("", encoding="utf-8")
    return {
        "run": str(run_path),
        "verdict": str(verdict_path),
        "prereg": str(prereg_path),
        "tasks": str(tasks_path),
        "runs_jsonl": str(runs_jsonl),
        "stderr": str(empty_stderr),
    }


class TestReportBuild(unittest.TestCase):
    def test_fixture_report_builds_and_replays(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = _fixture(Path(tmp))
            report = build_report(
                run_path=paths["run"], verdict_path=paths["verdict"],
                prereg_path=paths["prereg"], tasks_path=paths["tasks"],
                runs_jsonl_path=paths["runs_jsonl"],
                trace_task_id="P01_repeat_ack",
                stderr_archives=[paths["stderr"]])
            self.assertEqual(report["schema_version"], "relaypatch.report/0.1")
            self.assertTrue(all(report["cross_checks"].values()))
            self.assertEqual(len(report["headline"]), 2)
            self.assertEqual(report["costs"]["invoice_usd"], "unknown")
            self.assertEqual(len(report["trace"]["runs"]), 2)
            for run_ in report["trace"]["runs"]:
                self.assertTrue(run_["replay"]["payload_bytes_match"])
                self.assertTrue(run_["replay"]["score_match"])
                self.assertTrue(run_["replay"]["control_match"])
            self.assertEqual(report["trace"]["per_condition"]["B5_relaypatch"]["passed"], 1)
            self.assertEqual(report["trace"]["per_condition"]["B1_native_handoff"]["passed"], 0)

    def test_tampered_totals_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = _fixture(Path(tmp))
            run = json.loads(Path(paths["run"]).read_text(encoding="utf-8"))
            run["totals"]["passed"] = 2  # the JSONL has only 1 pass
            Path(paths["run"]).write_text(json.dumps(run), encoding="utf-8")
            with self.assertRaises(RelayError):
                build_report(
                    run_path=paths["run"], verdict_path=paths["verdict"],
                    prereg_path=paths["prereg"], tasks_path=paths["tasks"],
                    runs_jsonl_path=paths["runs_jsonl"],
                    trace_task_id="P01_repeat_ack",
                    stderr_archives=[paths["stderr"]])


class TestAttemptGaps(unittest.TestCase):
    def test_gap_classification(self):
        fresh = datetime(2026, 11, 28, 16, 33, 31, tzinfo=timezone.utc)
        base = datetime(2026, 11, 28, 16, 0, 0, tzinfo=timezone.utc)
        times = [
            base,
            base + timedelta(seconds=100),  # 100 s lull: ignored
            base + timedelta(minutes=10),  # 500 s gap before fresh: live2_pause
            fresh,  # 1,411 s gap ending at fresh: planned_cutover
            fresh + timedelta(seconds=60),  # 60 s lull: ignored
            fresh + timedelta(minutes=10),  # 540 s gap after fresh: runner_stopped
        ]
        gaps = _attempt_gaps(times, fresh)
        self.assertEqual(
            [g["kind"] for g in gaps],
            ["live2_pause", "planned_cutover", "runner_stopped"])


class TestReportHtml(unittest.TestCase):
    def _report(self) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            paths = _fixture(Path(tmp))
            return build_report(
                run_path=paths["run"], verdict_path=paths["verdict"],
                prereg_path=paths["prereg"], tasks_path=paths["tasks"],
                runs_jsonl_path=paths["runs_jsonl"],
                trace_task_id="P01_repeat_ack",
                stderr_archives=[paths["stderr"]])

    def test_html_has_no_script_and_no_external_refs(self):
        report = self._report()
        report["trace"]["mechanism"] = "<script>alert(1)</script> see https://evil.example/x"
        report["limitations"] = ["<img src=x onerror=alert(1)>"]
        page = render_html(report)
        self.assertNotIn("<script", page)
        self.assertNotIn("<img src=x", page)
        # A bare URL in text is inert (no link is built from it); what must
        # never appear is a live reference that loads or links out.
        self.assertNotIn('href="https://evil.example', page)
        self.assertNotIn('src="https://evil.example', page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertIn("&lt;img src=x", page)

    def test_html_figures_carry_units_and_samples(self):
        report = self._report()
        page = render_html(report)
        for row in report["headline"]:
            self.assertIn(row["pass_rate_display"], page)
            self.assertIn(row["cost_display"], page)
            self.assertIn("%", row["pass_rate_display"])
            self.assertIn("calls", row["pass_rate_display"])
            self.assertIn("USD", row["cost_display"])
        self.assertIn("Invoice: <strong>unknown</strong>", page)
        self.assertIn("Unknown-cost runs: 0 runs of 2", page)

    def test_html_is_self_contained(self):
        page = render_html(self._report())
        self.assertNotIn("http://", page)
        self.assertNotIn("https://", page)
        self.assertNotIn("<link", page)


class TestR5Fixes(unittest.TestCase):
    """P2-R4-01 regressions (R5): the strict-reading note must agree with
    the failures note, and the fee limitations must carry the R5 G3-split
    upper bounds, never the R4 all-85-runs figures as live3 totals."""

    def _report(self) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            paths = _fixture(Path(tmp))
            return build_report(
                run_path=paths["run"], verdict_path=paths["verdict"],
                prereg_path=paths["prereg"], tasks_path=paths["tasks"],
                runs_jsonl_path=paths["runs_jsonl"],
                trace_task_id="P01_repeat_ack",
                stderr_archives=[paths["stderr"]])

    def test_strict_reading_note_is_corrected_not_copied(self):
        # The fixture's frozen note is the placeholder "fixture"; the
        # real frozen record carries the old "excluded and listed"
        # wording. Either way the built report must carry the corrected
        # wording, not a verbatim copy of the frozen note.
        report = self._report()
        self.assertEqual(report["verdict"]["strict_reading_note"],
                         CORRECTED_STRICT_READING_NOTE)
        self.assertIn("counted in the denominator as failures",
                      report["verdict"]["strict_reading_note"])
        self.assertIn("S2a", report["verdict"]["strict_reading_note"])
        self.assertNotIn("harness-error runs excluded and listed",
                         report["verdict"]["strict_reading_note"])
        self.assertIn("counted in the denominator as failures",
                      report["failures"]["note"])
        self.assertIn("S2a", report["failures"]["note"])
        page = render_html(report)
        self.assertNotIn("harness-error runs excluded and listed", page)
        # The cpao wording is a different, correct statement and stays.
        self.assertIn("unknown-cost runs excluded", page)

    def test_fee_limitations_carry_r5_bounds(self):
        report = self._report()
        fee = report["limitations"][1]
        for bound in ("$14.7016561", "$22.8509746", "$26.3923396",
                      "$1.1534336", "$0.9289728"):
            self.assertIn(bound, fee)
        for stale in ("$15.6306289", "$23.7799474", "$27.3213124"):
            self.assertNotIn(stale, fee)
        self.assertIn("fall back to a conditional scenario upper bound "
                      "of $13.5482225", fee)
        self.assertIn("depends on A1/A2", fee)
        judgment = report["limitations"][5]
        self.assertIn("$14.7016561", judgment)
        self.assertIn("$22.8509746", judgment)


class TestR6Fixes(unittest.TestCase):
    """P2-R5-01 regressions (R6): the verdict.reason fee composition must
    split $0.0226454 into the 249 re-runs' first-attempt costs
    ($0.0196632) and the 51 single-call orphan settlements ($0.0029822),
    never attributing the whole sum to re-run first attempts."""

    def _report(self) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            paths = _fixture(Path(tmp))
            return build_report(
                run_path=paths["run"], verdict_path=paths["verdict"],
                prereg_path=paths["prereg"], tasks_path=paths["tasks"],
                runs_jsonl_path=paths["runs_jsonl"],
                trace_task_id="P01_repeat_ack",
                stderr_archives=[paths["stderr"]])

    def test_verdict_reason_is_corrected_not_copied(self):
        # The fixture's frozen reason is the placeholder "fixture"; the
        # real frozen record carries the old "first-attempt costs of
        # re-attempted jobs 0.0226454" wording. Either way the built
        # report must carry the corrected composition, not a verbatim
        # copy of the frozen reason.
        report = self._report()
        self.assertEqual(report["verdict"]["reason"],
                         CORRECTED_VERDICT_REASON)
        reason = report["verdict"]["reason"]
        self.assertIn("first-attempt costs of 249 re-attempted jobs 0.0196632",
                      reason)
        self.assertIn("single-call orphan settlements of 51 jobs 0.0029822",
                      reason)
        self.assertIn("the two sum to 0.0226454", reason)
        self.assertEqual(Decimal("0.0196632") + Decimal("0.0029822"),
                         Decimal("0.0226454"))
        self.assertNotIn("first-attempt costs of re-attempted jobs 0.0226454",
                         reason)
        # The rest of the frozen sentence is preserved: verdict value,
        # sample, cost-completeness wording and INCONCLUSIVE close.
        self.assertIn("6805 tasks", reason)
        self.assertIn("reconciled total 12.1531821 USD", reason)
        self.assertIn("verdict INCONCLUSIVE.", reason)
        page = render_html(report)
        self.assertIn("first-attempt costs of 249 re-attempted jobs 0.0196632",
                      page)
        self.assertIn("single-call orphan settlements of 51 jobs 0.0029822",
                      page)
        self.assertNotIn("first-attempt costs of re-attempted jobs 0.0226454",
                         page)

    def test_verdict_reason_agrees_with_fee_limitation(self):
        report = self._report()
        fee = report["limitations"][1]
        self.assertIn("re-run first-attempt costs $0.0196632", fee)
        self.assertIn("single-call orphan settlements $0.0029822", fee)
        self.assertEqual(report["costs"]["reconciled_unit"],
                         "USD (JSONL priced sum + re-run first-attempt costs "
                         "$0.0196632 + single-call orphan settlements $0.0029822)")


class TestR7Check20(unittest.TestCase):
    """P2-R6-02 regressions (R7): check 20 must judge W11 status by
    cross-checking Worker A's evidence file against
    release_decision.md (plus verifiers.py wording), never by matching
    fixed text in one file. Fixtures are minimal decision/evidence/
    verifiers texts with the section structure the check relies on.
    The R5 history block deliberately keeps the stale "三项均已实现"
    wording: the check must ignore history and judge only the current
    sections (R7 section + everything from "## 决定" onward).
    Since R15 the decision fixture also carries a "## R15 补记" section
    (W11 CLOSED, limited restricted-execution-environment scope) and
    the check takes the R15 verdict text as a fourth input; the
    fixtures supply a verdict stating the same PASS / CLOSED verdict."""

    _VERDICT_OK = ("FINAL_VERDICT: PASS\n"
                   "P1-R8-02 CLOSED\n"
                   "W11 整体执行安全合同 CLOSED\n")

    def _decision(self, path_paragraph: str, decide_extra: str = "") -> str:
        return (
            "# W14 发行决定\n\n"
            "## R15 补记（2026-11-30）：R15 终审 PASS\n\n"
            "- **W11 状态（R15）**：**W11 整体执行安全合同 CLOSED**。"
            "P1-R8-02 CLOSED。FINAL_VERDICT: PASS。"
            "定位为具有内核网络隔离的受限执行环境。\n"
            "## R7 更新（2026-11-29）：R6 终审 FAIL，P2-R6-02 更正 W11 状态声明\n\n"
            "- **W11 状态更正（R7，P2-R6-02）**：**W11 全部执行安全性质 NOT CLOSED**。"
            "进程树终止仅在以下边界内成立：超时 killpg + 本 run netns sweep 可清除同 netns 内的"
            "setsid 逃逸进程；但进入子 netns 的后代进程不受 sweep 覆盖，run 结束后仍可存活。\n"
            "- **保留限制（与路径无关，R7 明确保留）**：/tmp 外部工作树可读；"
            "/etc/crontab 未行使；degraded 宿主拒绝全部验证。\n"
            + path_paragraph +
            "## R5 更新（2026-11-29）：R4 终审 FAIL\n\n"
            "- **W11 状态（R5）**：**文件访问限制、资源限制、进程树终止三项均已实现**；"
            "进程树整体终止；W11 安全合同三项已关闭不再构成发行阻断。\n"
            "## 决定（R4 改写，2026-11-29）\n\n"
            "**W11 安全合同未全部关闭（R6 终审 P1-R6-01 OPEN；见 R7 更新）**："
            "网络命名空间隔离已实现；文件访问限制与资源限制仍按 R5 实测成立；"
            "进程树终止仅在以下边界内成立。" + decide_extra + "\n"
            "## 局限与待办\n\n"
            "- W11 安全合同未全部关闭：剩余局限：具名路径遮盖非完整文件系统"
            "（/tmp 外部工作树可读）、degraded 宿主拒绝全部验证、"
            "/etc/crontab 未行使、无 seccomp/cgroups。\n")

    _PATH_A = ("- **P1-R6-01 W11 结果（路径 (a)，已关闭）**：已建立覆盖全部后代进程的 "
               "PID namespace 终止机制，nested-netns + setsid 回归测试证明 run 正常结束与超时后均无残留。\n")
    _PATH_B = ("- **P1-R6-01 W11 结果（路径 (b)，正式撤回）**：正式撤回进程树完整终止的承诺——"
               "本实现不保证覆盖全部后代进程；子 netns 后代进程可在 run 结束后存活。\n")
    _EVIDENCE_A = ("P1-R6-01 PATH: (a)\n"
                   "P1-R6-01 OUTCOME: pid-namespace mechanism built; "
                   "nested-netns + setsid regression passes with no residual.\n")
    _EVIDENCE_B = ("P1-R6-01 PATH: (b)\n"
                   "P1-R6-01 OUTCOME: contract formally narrowed; "
                   "sub-netns survival recorded as a known limitation.\n")
    _VERIFIERS_CLEAN = (
        "process-group plus network-namespace termination, so a timeout "
        "kills the run's process group and a namespace sweep then kills "
        "anything left in the run's own network namespace.\n")
    _VERIFIERS_OLD = (
        "process-group plus network-namespace termination, so a timeout "
        "kills the whole process tree and no detached daemon outlives "
        "its run, with whole-tree termination on timeout.\n")

    def _check(self, decision: str, evidence, verifiers: str,
               verdict: str | None = None):
        if verdict is None:
            verdict = self._VERDICT_OK
        return _VALIDATE_REPORT.check_w11_status_consistent_with_evidence(
            decision, evidence, verifiers, verdict)

    def test_path_a_consistent_passes(self):
        ok, detail = self._check(self._decision(self._PATH_A),
                                 self._EVIDENCE_A, self._VERIFIERS_CLEAN)
        self.assertTrue(ok, detail)

    def test_path_b_consistent_passes(self):
        ok, detail = self._check(self._decision(self._PATH_B),
                                 self._EVIDENCE_B, self._VERIFIERS_CLEAN)
        self.assertTrue(ok, detail)

    def test_missing_evidence_fails(self):
        ok, detail = self._check(self._decision(self._PATH_A),
                                 None, self._VERIFIERS_CLEAN)
        self.assertFalse(ok, detail)
        self.assertIn("missing", detail)

    def test_missing_path_marker_fails(self):
        ok, detail = self._check(
            self._decision(self._PATH_A),
            "P1-R6-01 OUTCOME: something happened.\n",
            self._VERIFIERS_CLEAN)
        self.assertFalse(ok, detail)
        self.assertIn("PATH marker", detail)

    def test_missing_outcome_fails(self):
        ok, detail = self._check(self._decision(self._PATH_A),
                                 "P1-R6-01 PATH: (a)\n",
                                 self._VERIFIERS_CLEAN)
        self.assertFalse(ok, detail)
        self.assertIn("OUTCOME", detail)

    def test_ambiguous_path_markers_fail(self):
        ok, detail = self._check(
            self._decision(self._PATH_A),
            "P1-R6-01 PATH: (a)\nP1-R6-01 PATH: (b)\n"
            "P1-R6-01 OUTCOME: both paths claimed.\n",
            self._VERIFIERS_CLEAN)
        self.assertFalse(ok, detail)
        self.assertIn("ambiguous", detail)

    def test_path_a_with_withdrawal_wording_fails(self):
        # Evidence says (a) but the decision withdraws the promise.
        ok, detail = self._check(self._decision(self._PATH_B),
                                 self._EVIDENCE_A, self._VERIFIERS_CLEAN)
        self.assertFalse(ok, detail)
        self.assertIn("path (a)", detail)

    def test_path_b_with_whole_tree_promise_fails(self):
        # Evidence says (b) but the decision still promises
        # whole-tree termination in a current section.
        decision = self._decision(self._PATH_B,
                                  decide_extra="进程树整体终止；")
        ok, detail = self._check(decision, self._EVIDENCE_B,
                                 self._VERIFIERS_CLEAN)
        self.assertFalse(ok, detail)
        self.assertIn("outdated W11 wording", detail)

    def test_verifiers_with_old_wording_fails(self):
        ok, detail = self._check(self._decision(self._PATH_A),
                                 self._EVIDENCE_A, self._VERIFIERS_OLD)
        self.assertFalse(ok, detail)
        self.assertIn("verifiers.py", detail)

    def test_missing_retained_limitation_fails(self):
        decision = self._decision(self._PATH_A).replace(
            "/etc/crontab 未行使", "/etc/crontab（本轮未述）")
        ok, detail = self._check(decision, self._EVIDENCE_A,
                                 self._VERIFIERS_CLEAN)
        self.assertFalse(ok, detail)
        self.assertIn("retained limitations", detail)

    def test_backticked_limitations_still_pass(self):
        # Backticks are formatting, not content: the same limitations
        # written as `/tmp` / `/etc/crontab` must still match.
        decision = self._decision(self._PATH_A).replace(
            "/tmp 外部工作树可读", "`/tmp` 外部工作树可读").replace(
            "/etc/crontab 未行使", "`/etc/crontab` 未行使")
        ok, detail = self._check(decision, self._EVIDENCE_A,
                                 self._VERIFIERS_CLEAN)
        self.assertTrue(ok, detail)

    def test_history_stale_wording_is_ignored(self):
        # The R5 history block keeps "三项均已实现" verbatim; the
        # current-section split must exclude it from the check.
        current = _VALIDATE_REPORT._current_decision_text(
            self._decision(self._PATH_A))
        self.assertIsNotNone(current)
        self.assertNotIn("三项均已实现", current)
        self.assertNotIn("进程树整体终止", current)
        self.assertIn("## R7 更新", current)
        self.assertIn("## 决定", current)


if __name__ == "__main__":
    unittest.main()
