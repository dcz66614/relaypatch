"""Regression tests for the live3 adjudicator (R3 fix).

R3: cost_complete is a NECESSARY condition for PASS. Before the fix,
artifacts/W12/make_live3_results.py decided the verdict text from
coverage_complete (quality coverage) alone and computed cost_complete
afterwards, so a run with 410 unknown-cost runs and $0.9551872 held
could still come out PASS while its own record said
live_cost_measured: false / cost_complete: false.

These tests call the pure decide_verdict() extracted from the
aggregator (no 244,980-run re-aggregation, no model calls, no disk
state except the optional consistency check on the published verdict
record). Runnable directly: python3 -m unittest discover -s tests
(from relaypatch/) or python3 tests/test_live3_adjudicator.py.
"""

import importlib.util
import json
import unittest
from decimal import Decimal
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
ROOT = TESTS_DIR.parents[1]
AGGREGATOR = ROOT / "artifacts" / "W12" / "make_live3_results.py"
VERDICT_JSON = ROOT / "artifacts" / "W12" / "results" / "live3_verdict.json"

_spec = importlib.util.spec_from_file_location(
    "make_live3_results", AGGREGATOR)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
decide_verdict = _mod.decide_verdict


def _comparisons(all_pass=True, failed=()):
    out = {}
    for name in ("B5_relaypatch_vs_B1_native_handoff",
                 "B2_native_cache_vs_B1_native_handoff",
                 "B3_rule_reference_vs_B1_native_handoff"):
        out[name] = {"non_inferiority_passes": all_pass and name not in failed}
    return out


def _call(*, coverage_complete=True, cost_complete=True,
          comparisons=None, unknown_cost_runs=0,
          held_total=Decimal("0"), coverage_reasons=None):
    comparisons = comparisons if comparisons is not None else _comparisons()
    all_noninf_pass = all(c["non_inferiority_passes"]
                          for c in comparisons.values())
    return decide_verdict(
        coverage_complete=coverage_complete,
        cost_complete=cost_complete,
        all_noninf_pass=all_noninf_pass,
        comparisons=comparisons,
        n_tasks=6805,
        reconciled_total=Decimal("12.1531821"),
        total_priced=Decimal("12.1305367"),
        first_attempt_costs=Decimal("0.0226454"),
        unknown_cost_runs=unknown_cost_runs,
        held_total=held_total,
        coverage_reasons=coverage_reasons or [],
    )


class TestAdjudicatorCostGate(unittest.TestCase):
    def test_quality_pass_cost_incomplete_is_not_pass(self):
        """The R3 regression: quality passes but cost incomplete -> never PASS."""
        verdict, reason = _call(
            cost_complete=False, unknown_cost_runs=410,
            held_total=Decimal("0.9551872"))
        self.assertEqual(verdict, "INCONCLUSIVE")
        self.assertIn("410", reason)
        self.assertIn("0.9551872", reason)
        self.assertIn("CPAO partial", reason)
        self.assertIn("invoice unknown", reason)
        self.assertIn("Cost completeness is a necessary condition for PASS",
                      reason)

    def test_quality_pass_cost_complete_still_passes(self):
        verdict, reason = _call(cost_complete=True)
        self.assertEqual(verdict, "PASS")
        self.assertIn("live cost measured", reason)

    def test_quality_fail_cost_complete_still_fails(self):
        """FAIL branch unchanged when the measurement is complete."""
        verdict, reason = _call(
            cost_complete=True,
            comparisons=_comparisons(
                all_pass=False,
                failed=("B5_relaypatch_vs_B1_native_handoff",)))
        self.assertEqual(verdict, "FAIL")
        self.assertIn("B5_relaypatch_vs_B1_native_handoff", reason)

    def test_quality_fail_cost_incomplete_is_inconclusive(self):
        """Preregistration literal reading: unmeasured cost voids the
        verdict even when quality also fails; the reason names both."""
        verdict, reason = _call(
            cost_complete=False, unknown_cost_runs=410,
            held_total=Decimal("0.9551872"),
            comparisons=_comparisons(
                all_pass=False,
                failed=("B5_relaypatch_vs_B1_native_handoff",)))
        self.assertEqual(verdict, "INCONCLUSIVE")
        self.assertIn("B5_relaypatch_vs_B1_native_handoff", reason)
        self.assertIn("410", reason)

    def test_coverage_incomplete_is_inconclusive_regardless_of_cost(self):
        verdict, reason = _call(
            coverage_complete=False, cost_complete=True,
            coverage_reasons=["3 runs missing from the formal sample"])
        self.assertEqual(verdict, "INCONCLUSIVE")
        self.assertIn("3 runs missing from the formal sample", reason)

    def test_coverage_incomplete_beats_cost_complete(self):
        # Coverage failure dominates: even a complete cost axis cannot
        # rescue an unmeasured quality sample.
        verdict, _ = _call(
            coverage_complete=False, cost_complete=False,
            unknown_cost_runs=410, held_total=Decimal("0.9551872"),
            coverage_reasons=["1 task-condition with no scored run"])
        self.assertEqual(verdict, "INCONCLUSIVE")


class TestPublishedVerdictConsistent(unittest.TestCase):
    def test_published_verdict_never_pass_with_incomplete_cost(self):
        """Durable invariant on the published record: whenever the
        verdict file says cost_complete is false, its verdict text
        must not be PASS."""
        record = json.loads(VERDICT_JSON.read_text(encoding="utf-8"))
        if record.get("cost_complete") is False:
            self.assertNotEqual(record["verdict"], "PASS")
            self.assertEqual(record["verdict"], "INCONCLUSIVE")


if __name__ == "__main__":
    unittest.main()
