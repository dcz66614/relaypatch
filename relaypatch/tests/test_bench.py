"""W12: bench baselines, compare harness, and frozen tasks.

Offline tests only: no network, no model calls, no spend. The harness
measures transmission (bytes, calls, cache, deterministic
completeness); it never claims quality or savings.
"""
from __future__ import annotations

import unittest

from bench.compare import (
    paired_bootstrap,
    run_comparison,
    score_structured,
)
from bench.control_ops import OPS, run_control_op
from bench.tasks import TASKS, task_by_id
from bench.baselines.strategies import (
    CONDITIONS,
    run_baseline,
)
from relaypatch import RelayError
from relaypatch.canonical import canonical, digest


def strip_latencies(result):
    stripped = []
    for run in result["runs"]:
        copy = dict(run)
        copy.pop("harness_latency_seconds", None)
        copy.pop("control", None)
        stripped.append(copy)
    return stripped


class TaskSetTests(unittest.TestCase):
    def test_28_tasks_unique_and_canonical(self):
        self.assertEqual(len(TASKS), 28)
        self.assertEqual(len({t["task_id"] for t in TASKS}), 28)
        for task in TASKS:
            canonical(task)
        clusters = {t["cluster"] for t in TASKS}
        self.assertEqual(clusters, {"protocol", "structured"})
        splits = {t["split"] for t in TASKS}
        self.assertEqual(splits, {"calibration", "holdout"})
        protocol = [t for t in TASKS if t["cluster"] == "protocol"]
        structured = [t for t in TASKS if t["cluster"] == "structured"]
        self.assertEqual(len(protocol), 16)
        self.assertEqual(len(structured), 12)

    def test_task_list_hash_is_stable(self):
        self.assertEqual(digest(TASKS), digest(TASKS))


class BaselineTests(unittest.TestCase):
    def test_b0_sends_more_than_b1(self):
        for task in TASKS:
            b0 = run_baseline("B0_single_agent", task, {})
            b1 = run_baseline("B1_native_handoff", task, {})
            self.assertGreaterEqual(b0["bytes_sent"], b1["bytes_sent"],
                                    task["task_id"])

    def test_b2_cold_equals_b1_and_hot_is_cheaper(self):
        for task in TASKS:
            cache: dict[str, int] = {}
            cold = run_baseline("B2_native_cache", task, cache)
            b1 = run_baseline("B1_native_handoff", task, {})
            self.assertEqual(cold["bytes_sent"], b1["bytes_sent"],
                             task["task_id"])
            hot = run_baseline("B2_native_cache", task, cache)
            self.assertLessEqual(hot["bytes_sent"], cold["bytes_sent"],
                                 task["task_id"])
            self.assertGreaterEqual(hot["cache_hit_bytes"], 0)

    def test_b3_selects_the_fixed_rule_set(self):
        task = task_by_id("S01_tax_gbp")
        record = run_baseline("B3_rule_reference", task, {})
        self.assertEqual(record["transmitted_fields"],
                         sorted(["id", "net", "tax_rate", "objective",
                                 "budget", "deadline"]))

    def test_b5_never_drops_an_available_required_field(self):
        for task in TASKS:
            record = run_baseline("B5_relaypatch", task, {})
            available = [f for f in task["required_material"]
                         if f in task["object"]]
            for field in available:
                self.assertIn(field, record["transmitted_fields"],
                              task["task_id"])

    def test_naive_is_teaching_only_and_largest(self):
        task = task_by_id("P01_repeat_ack")
        naive = run_baseline("naive_full_history", task, {})
        b0 = run_baseline("B0_single_agent", task, {})
        self.assertTrue(naive["teaching_only"])
        self.assertGreaterEqual(naive["bytes_sent"], b0["bytes_sent"])

    def test_native_conditions_are_unsupported_not_faked(self):
        task = task_by_id("P01_repeat_ack")
        for condition in ("B6_native_token_kv", "B7_heterogeneous"):
            with self.assertRaises(RelayError):
                run_baseline(condition, task, {})
        with self.assertRaises(RelayError):
            run_baseline("B4_leanctx", task, {})
        with self.assertRaises(RelayError):
            run_baseline("B9_nope", task, {})

    def test_no_baseline_reports_a_money_cost(self):
        for condition in CONDITIONS:
            record = run_baseline(condition, task_by_id("P01_repeat_ack"), {})
            self.assertIsNone(record["cost"]["known_usd"])
            self.assertIn("model_input", record["cost"]["unknown"])


class ControlOpTests(unittest.TestCase):
    def test_all_sixteen_control_ops_pass(self):
        self.assertEqual(len(OPS), 16)
        for name in sorted(OPS):
            result = run_control_op(name)
            self.assertTrue(result["passed"], name)

    def test_unknown_control_op_is_refused(self):
        with self.assertRaises(RelayError):
            run_control_op("nope")


class ScorerTests(unittest.TestCase):
    def _material(self, task, condition="B0_single_agent"):
        record = run_baseline(condition, task, {})
        material = dict(task["object"])
        return material

    def test_tax_gross_is_exact_decimal(self):
        task = task_by_id("S01_tax_gbp")
        score = score_structured(task, self._material(task))
        self.assertTrue(score["passed"])
        self.assertEqual(score["computed"]["gross"], "144.00")

    def test_missing_value_is_reported_not_zeroed(self):
        task = task_by_id("S02_tax_usd_missing")
        score = score_structured(task, self._material(task))
        self.assertTrue(score["passed"])
        self.assertEqual(score["computed"]["missing"], ["tax_rate"])

    def test_timezone_filter_uses_utc(self):
        task = task_by_id("S05_date_filter_tz")
        score = score_structured(task, self._material(task))
        self.assertTrue(score["passed"])
        self.assertEqual(score["computed"]["included"], ["deadline_a"])

    def test_error_field_is_located(self):
        task = task_by_id("S06_error_location")
        score = score_structured(task, self._material(task))
        self.assertTrue(score["passed"])
        self.assertEqual(score["computed"]["error_field"], "tax_rate")

    def test_currency_mismatch_is_a_mismatch(self):
        task = task_by_id("S09_currency_mismatch")
        score = score_structured(task, self._material(task))
        self.assertTrue(score["passed"])
        self.assertEqual(score["computed"]["mismatch"], ["currency"])

    def test_empty_table_cpao_is_undefined(self):
        task = task_by_id("S12_empty_table")
        score = score_structured(task, self._material(task))
        self.assertTrue(score["passed"])
        self.assertEqual(score["computed"]["cpao"], "undefined")


class CompareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = run_comparison(TASKS, seed=20261125, repeats=3)
        cls.second = run_comparison(TASKS, seed=20261125, repeats=3)

    def test_same_seed_is_deterministic(self):
        self.assertEqual(strip_latencies(self.first),
                         strip_latencies(self.second))
        self.assertEqual(self.first["task_list_sha256"],
                         self.second["task_list_sha256"])

    def test_different_seed_changes_condition_order(self):
        other = run_comparison(TASKS, seed=7, repeats=1)
        changed = [t for t in TASKS
                   if other["condition_orders"][t["task_id"]]
                   != self.first["condition_orders"][t["task_id"]]]
        self.assertGreater(len(changed), 0)

    def test_504_runs_and_strata_separated(self):
        self.assertEqual(len(self.first["runs"]), 28 * 6 * 3)
        strata = {(r["stratum"], r["repeat"]) for r in self.first["runs"]}
        self.assertEqual(strata, {("cold", 1), ("hot", 2), ("hot", 3)})

    def test_aggregates_sum_from_runs(self):
        for condition in CONDITIONS:
            mine = [r for r in self.first["runs"]
                    if r["condition"] == condition]
            agg = self.first["aggregates"]["by_condition"][condition]
            self.assertEqual(agg["bytes_sent_total"],
                             sum(r["bytes_sent"] for r in mine))
            self.assertEqual(agg["runs"], len(mine))

    def test_no_money_is_claimed_and_cpao_undefined(self):
        self.assertEqual(self.first["cost"]["known_usd"], "0")
        self.assertIn("model_input", self.first["cost"]["unknown"])
        self.assertEqual(self.first["cpao"], "undefined")

    def test_verdict_is_inconclusive(self):
        self.assertEqual(self.first["verdict"], "INCONCLUSIVE")
        self.assertIn("live_quality_unmeasured",
                      self.first["verdict_reasons"])
        self.assertIn("formal_n_not_reached",
                      self.first["verdict_reasons"])
        self.assertEqual(self.first["formal_n_target"], 1546)
        self.assertEqual(self.first["model_calls_performed"], 0)

    def test_b1_completeness_failures_are_named(self):
        agg = self.first["aggregates"]["by_condition"]["B1_native_handoff"]
        self.assertEqual(agg["completeness_failures"], 30)
        self.assertIn("P07_missing_base", agg["failed_tasks"])
        self.assertIn("S06_error_location", agg["failed_tasks"])

    def test_bootstrap_on_noisy_data_has_width(self):
        result = paired_bootstrap([1.0, 2.0, 3.0, 4.0, 5.0], seed=1, n=2000)
        self.assertAlmostEqual(result["mean"], 3.0)
        self.assertLess(result["ci_low"], result["mean"])
        self.assertGreater(result["ci_high"], result["mean"])

    def test_bootstrap_on_identical_values_is_a_point(self):
        result = paired_bootstrap([7.0] * 5, seed=1, n=100)
        self.assertEqual(result["ci_low"], 7.0)
        self.assertEqual(result["ci_high"], 7.0)


if __name__ == "__main__":
    unittest.main()
