"""Offline tests for the W12 live arm (bench.live).

No network and no keys: every test here runs against canned answers
and the deterministic code paths only. The live run itself is opt-in
(see artifacts/W12/run_live.py) and never runs from the suite.
"""
from __future__ import annotations

import datetime
import json
import unittest

from bench.baselines.strategies import CONDITIONS, build_payload, run_baseline
from bench.compare import score_structured
from bench.live import (
    LIVE_MODELS,
    SYSTEM_PROMPT,
    answer_fields,
    build_user_evidence,
    contains_key_material,
    deepseek_rate_slot,
    job_list,
    price_table_for,
    prompt_hash,
    run_key,
    score_live_answer,
    worst_case_reserve_usd,
)
from bench.tasks import TASKS, task_by_id
from relaypatch.canonical import canonical, digest


class PayloadTests(unittest.TestCase):
    def test_build_payload_matches_run_baseline(self):
        """The refactor is behaviour-preserving: the payload's canonical
        size is the record's bytes_total and its material fields are
        the record's transmitted_fields, for every task and condition."""
        for task in TASKS:
            for condition in CONDITIONS:
                # Each call gets a fresh cold cache: build_payload and
                # run_baseline must agree on a cold start.
                payload, material, hit, unmet = build_payload(
                    condition, task, {})
                record = run_baseline(condition, task, {})
                self.assertEqual(len(canonical(payload)), record["bytes_total"],
                                 (task["task_id"], condition))
                self.assertEqual(sorted(material), record["transmitted_fields"],
                                 (task["task_id"], condition))
                self.assertEqual(hit, record["cache_hit_bytes"],
                                 (task["task_id"], condition))

    def test_b5_payload_is_the_compiled_document(self):
        task = task_by_id("P01_repeat_ack")
        payload, _, _, _ = build_payload("B5_relaypatch", task)
        self.assertIn("items", payload)
        self.assertGreater(len(canonical(payload)), 2000)

    def test_b1_payload_is_the_required_fields_only(self):
        task = task_by_id("P01_repeat_ack")
        payload, _, _, _ = build_payload("B1_native_handoff", task)
        self.assertEqual(payload, {"limit_cents": 30000, "status": "approved"})


class PromptTests(unittest.TestCase):
    def test_user_evidence_is_deterministic(self):
        task = task_by_id("S01_tax_gbp")
        payload, _, _, _ = build_payload("B1_native_handoff", task)
        first = build_user_evidence(task, payload)
        second = build_user_evidence(task, payload)
        self.assertEqual(first, second)
        parsed = json.loads(first)
        self.assertEqual(parsed["objective"], task["objective"])
        self.assertEqual(parsed["material"], payload)
        self.assertEqual(parsed["answer_fields"],
                         ["id", "net", "tax_rate", "currency", "gross"])

    def test_answer_fields(self):
        # Structured: material fields + ground-truth keys, names only.
        self.assertEqual(answer_fields(task_by_id("S01_tax_gbp")),
                         ["id", "net", "tax_rate", "currency", "gross"])
        self.assertEqual(answer_fields(task_by_id("S02_tax_usd_missing")),
                         ["id", "net", "tax_rate", "currency", "missing"])
        # Protocol: material fields only — "control" is the shared
        # deterministic op's outcome, not the model's to report.
        self.assertEqual(answer_fields(task_by_id("P01_repeat_ack")),
                         ["limit_cents", "status"])
        self.assertEqual(answer_fields(task_by_id("P07_missing_base")),
                         ["limit_cents", "status", "revision_note"])

    def test_prompt_hash_is_stable(self):
        self.assertEqual(prompt_hash(), digest({"system_prompt": SYSTEM_PROMPT}))
        self.assertTrue(SYSTEM_PROMPT)
        self.assertNotIn("sk-", SYSTEM_PROMPT)


class SlotTests(unittest.TestCase):
    def test_deepseek_peak_windows(self):
        # Thursday 2026-11-26, a weekday with no Chinese holiday.
        self.assertEqual(deepseek_rate_slot(
            datetime.datetime(2026, 11, 26, 2, 0, tzinfo=datetime.timezone.utc)), "peak")
        self.assertEqual(deepseek_rate_slot(
            datetime.datetime(2026, 11, 26, 7, 30, tzinfo=datetime.timezone.utc)), "peak")
        self.assertEqual(deepseek_rate_slot(
            datetime.datetime(2026, 11, 26, 20, 12, tzinfo=datetime.timezone.utc)), "off_peak")
        self.assertEqual(deepseek_rate_slot(
            datetime.datetime(2026, 11, 26, 5, 0, tzinfo=datetime.timezone.utc)), "off_peak")

    def test_deepseek_weekend_is_off_peak(self):
        self.assertEqual(deepseek_rate_slot(
            datetime.datetime(2026, 11, 28, 2, 0, tzinfo=datetime.timezone.utc)), "off_peak")

    def test_price_tables(self):
        # Per-token rates (W06 convention): the per-1M source prices
        # ($0.10 / $0.30 / $0.15 in, $0.50 / $1.20 / $0.60 out) divided
        # by 1,000,000. A per-1M rate here would price 1,000,000x high.
        self.assertEqual(price_table_for("openai")["rates"]["input"], "0.0000001")
        self.assertEqual(price_table_for("openai")["rates"]["output"], "0.0000005")
        self.assertEqual(price_table_for("deepseek", "peak")["rates"]["input"], "0.0000003")
        self.assertEqual(price_table_for("deepseek", "off_peak")["rates"]["input"], "0.00000015")
        self.assertEqual(price_table_for("deepseek")["rates"]["output"], "0.0000012")

    def test_worst_case_reserve(self):
        # 16384 input + 32768 output tokens at peak rates.
        self.assertEqual(worst_case_reserve_usd("openai"), "0.0180224")
        self.assertEqual(worst_case_reserve_usd("deepseek"), "0.0442368")


class ScoreTests(unittest.TestCase):
    def test_structured_pass(self):
        task = task_by_id("S01_tax_gbp")
        answer = {"id": "INV-1001", "currency": "GBP", "net": "120.00",
                  "tax_rate": "0.2", "gross": "144.00"}
        result = score_live_answer(task, answer)
        self.assertTrue(result["passed"], result)
        self.assertTrue(result["structured"]["passed"])
        self.assertTrue(result["verifier"]["passed"])

    def test_structured_missing_currency_fails(self):
        # The B1 failure mode, replayed through the live scorer: the
        # material lacked the currency, so the receiver cannot hold it.
        task = task_by_id("S01_tax_gbp")
        answer = {"id": "INV-1001", "net": "120.00", "tax_rate": "0.2",
                  "gross": "144.00"}
        result = score_live_answer(task, answer)
        self.assertFalse(result["passed"])
        self.assertIn("currency", result["structured"]["missing"])

    def test_structured_wrong_computed_value_fails(self):
        task = task_by_id("S01_tax_gbp")
        answer = {"id": "INV-1001", "currency": "GBP", "net": "120.00",
                  "tax_rate": "0.2", "gross": "150.00"}
        result = score_live_answer(task, answer)
        self.assertFalse(result["passed"])
        self.assertTrue(result["structured"]["passed"])
        self.assertFalse(result["verifier"]["passed"])

    def test_structured_missing_report_passes(self):
        task = task_by_id("S02_tax_usd_missing")
        answer = {"id": "INV-1002", "currency": "USD", "net": "50.00",
                  "missing": ["tax_rate"]}
        result = score_live_answer(task, answer)
        self.assertTrue(result["passed"], result)

    def test_float_in_answer_is_a_named_failure_not_a_crash(self):
        task = task_by_id("S01_tax_gbp")
        answer = {"id": "INV-1001", "currency": "GBP", "net": "120.00",
                  "tax_rate": "0.2", "gross": 144.0}
        result = score_live_answer(task, answer)
        self.assertFalse(result["passed"])
        self.assertIn("error", result)

    def test_protocol_echo_pass(self):
        task = task_by_id("P01_repeat_ack")
        answer = {"limit_cents": 30000, "status": "approved"}
        result = score_live_answer(task, answer, {"passed": True})
        self.assertTrue(result["passed"], result)
        self.assertTrue(result["control_passed"])

    def test_protocol_missing_field_fails(self):
        # P07 needs revision_note, which B1 never transmits.
        task = task_by_id("P07_missing_base")
        answer = {"limit_cents": 30000, "status": "approved"}
        result = score_live_answer(task, answer, {"passed": True})
        self.assertFalse(result["passed"])
        self.assertIn("revision_note", result["verifier"]["missing"])

    def test_protocol_control_failure_fails(self):
        task = task_by_id("P01_repeat_ack")
        answer = {"limit_cents": 30000, "status": "approved"}
        result = score_live_answer(task, answer, {"passed": False})
        self.assertFalse(result["passed"])


class JobListTests(unittest.TestCase):
    def test_job_count_and_keys(self):
        jobs = job_list(TASKS)
        self.assertEqual(len(jobs), 28 * 6 * 3 * 2)
        keys = [j["key"] for j in jobs]
        self.assertEqual(len(set(keys)), len(keys))
        self.assertEqual(run_key("openai", "S01_tax_gbp", "B1_native_handoff", 1),
                         "openai|S01_tax_gbp|B1_native_handoff|1")

    def test_job_list_condition_order_matches_offline(self):
        # The same seeded shuffle the offline harness uses, so the
        # recorded order matches the offline run.
        import random

        from bench.compare import run_comparison

        offline = run_comparison(TASKS[:2], seed=20261125, repeats=1)
        jobs = job_list(TASKS[:2], repeats=1)
        for task in TASKS[:2]:
            wanted = offline["condition_orders"][task["task_id"]]
            got = [j["condition"] for j in jobs
                   if j["task_id"] == task["task_id"]
                   and j["provider"] == "openai"]
            self.assertEqual(got, wanted)

    def test_live_models(self):
        self.assertEqual(LIVE_MODELS, {"openai": "gpt-6-luna",
                                       "deepseek": "deepseek-flash"})

    def test_key_material_check(self):
        self.assertTrue(contains_key_material('{"key": "sk-abc"}'))
        self.assertFalse(contains_key_material('{"text": "PONG"}'))


if __name__ == "__main__":
    unittest.main()
