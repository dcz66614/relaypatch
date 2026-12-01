"""W06: cost ledger and unknown costs.

Every test is deterministic and offline: fixed values, no network, no
model calls, no GPU. Amounts are Decimal strings; no float ever enters
a price.
"""
from __future__ import annotations

import unittest
from decimal import Decimal

from relaypatch import RelayError, Store
from relaypatch.costs import CostLedger
from relaypatch.usage import (
    as_invoice,
    estimate_tokens_from_chars,
    held,
    hosted_gpu_cost,
    normalize_usage,
    price_usage,
    reserve,
    self_hosted_gpu_cost,
    settle,
    validate_price_table,
)

TABLE = {"provider": "acme", "model": "model-2026-01", "currency": "USD",
         "effective_from": "2026-01-01", "source": "https://example.com/pricing",
         "unit": "token",
         "rates": {"input": "0.000001", "cached_input": "0.0000005",
                   "output": "0.000002", "reasoning": "0.000002"}}


class PriceTableTests(unittest.TestCase):
    def test_table_requires_all_fields_and_decimal_rates(self):
        checked = validate_price_table(TABLE)
        self.assertEqual(checked["rates"]["input"], "0.000001")
        for missing in ("provider", "model", "currency", "effective_from", "source", "unit", "rates"):
            bad = {key: value for key, value in TABLE.items() if key != missing}
            with self.subTest(missing=missing), self.assertRaises(RelayError):
                validate_price_table(bad)
        with self.assertRaises(RelayError):
            validate_price_table({**TABLE, "rates": {"input": 0.000001}})

    def test_decimal_amounts_are_exact(self):
        # 0.1 + 0.2 in Decimal is 0.3, not the float 0.30000000000000004.
        raw = {"input_tokens": 100000, "output_tokens": 100000}
        normalized = normalize_usage(raw, cache_included=False, reasoning_included=True)
        priced = price_usage(TABLE, normalized, money_origin="list_price_estimate")
        self.assertEqual(priced["amount"], "0.3")
        self.assertEqual(Decimal(priced["amount"]), Decimal("0.3"))


class UsageScopeTests(unittest.TestCase):
    def test_cache_included_vendor_subtracts_cached(self):
        raw = {"input_tokens": 1000, "cached_tokens": 400, "output_tokens": 100}
        included = normalize_usage(raw, cache_included=True, reasoning_included=True)
        self.assertEqual(included["uncached_input"], 600)
        separate = normalize_usage(raw, cache_included=False, reasoning_included=True)
        self.assertEqual(separate["uncached_input"], 1000)
        # Same raw record, different vendor scope, different billable input:
        # applying one formula to both vendors would double-count.
        priced_included = price_usage(TABLE, included, money_origin="list_price_estimate")
        priced_separate = price_usage(TABLE, separate, money_origin="list_price_estimate")
        self.assertEqual(priced_included["amount"], "0.001")
        self.assertEqual(priced_separate["amount"], "0.0014")

    def test_reasoning_included_is_never_added_twice(self):
        raw = {"input_tokens": 100, "output_tokens": 500, "reasoning_tokens": 300}
        included = normalize_usage(raw, cache_included=False, reasoning_included=True)
        self.assertEqual(included["billable_output"], 500)
        separate = normalize_usage(raw, cache_included=False, reasoning_included=False)
        self.assertEqual(separate["billable_output"], 800)
        self.assertEqual(price_usage(TABLE, included, money_origin="list_price_estimate")["amount"],
                         "0.0011")
        self.assertEqual(price_usage(TABLE, separate, money_origin="list_price_estimate")["amount"],
                         "0.0017")

    def test_raw_usage_is_preserved_verbatim(self):
        raw = {"input_tokens": 1000, "cached_tokens": 400, "output_tokens": 100,
               "extra_vendor_field": "opaque-continuation"}
        normalized = normalize_usage(raw, cache_included=True, reasoning_included=True)
        self.assertEqual(normalized["raw_usage"], raw)
        self.assertEqual(normalized["raw_usage"]["extra_vendor_field"], "opaque-continuation")

    def test_missing_usage_is_unknown_not_zero(self):
        normalized = normalize_usage({}, cache_included=False, reasoning_included=False)
        self.assertEqual(normalized["quantity_origin"], "missing")
        self.assertIsNone(normalized["input_total"])
        priced = price_usage(TABLE, normalized, money_origin="list_price_estimate")
        self.assertIsNone(priced["amount"])
        self.assertEqual(priced["money_origin"], "missing")
        missing_price = price_usage({**TABLE, "rates": {"input": "0.000001"}},
                                    normalize_usage({"input_tokens": 10, "output_tokens": 10},
                                                    cache_included=False, reasoning_included=True),
                                    money_origin="list_price_estimate")
        self.assertIsNone(missing_price["amount"])

    def test_list_price_estimate_is_never_an_invoice(self):
        priced = price_usage(TABLE,
                             normalize_usage({"input_tokens": 1000, "output_tokens": 100},
                                             cache_included=False, reasoning_included=True),
                             money_origin="list_price_estimate")
        self.assertEqual(priced["money_origin"], "list_price_estimate")
        with self.assertRaises(RelayError):
            as_invoice(priced)
        invoiced = price_usage(TABLE,
                               normalize_usage({"input_tokens": 1000, "output_tokens": 100},
                                               cache_included=False, reasoning_included=True),
                               money_origin="invoice")
        self.assertEqual(as_invoice(invoiced), "0.0012")

    def test_char_estimate_never_poses_as_provider_usage(self):
        estimate = estimate_tokens_from_chars("x" * 400)
        self.assertEqual(estimate["tokens"], 100)
        self.assertEqual(estimate["quantity_origin"], "missing")
        self.assertEqual(estimate["method"], "chars_div_4_estimate")
        normalized = normalize_usage({"input_tokens": estimate["tokens"], "output_tokens": 0},
                                     cache_included=False, reasoning_included=True,
                                     quantity_origin="missing")
        priced = price_usage(TABLE, normalized, money_origin="list_price_estimate")
        self.assertIsNone(priced["amount"])


class ReservationTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.addCleanup(self.store.close)
        self.ledger = CostLedger(self.store)

    def test_reserve_and_settle_are_idempotent(self):
        first = reserve(self.ledger, "demo", "review-change", "res-1", "10")
        self.assertEqual(first["status"], "reserved")
        again = reserve(self.ledger, "demo", "review-change", "res-1", "10")
        self.assertEqual(again, first)
        with self.assertRaises(RelayError):
            reserve(self.ledger, "demo", "review-change", "res-1", "12")
        settled = settle(self.ledger, "demo", "review-change", "res-1", "6")
        self.assertEqual(settled, {"reservation_id": "res-1", "status": "settled",
                                   "actual": "6", "released": "4"})
        self.assertEqual(settle(self.ledger, "demo", "review-change", "res-1", "6"), settled)
        with self.assertRaises(RelayError):
            settle(self.ledger, "demo", "review-change", "res-1", "5")
        self.assertEqual(held(self.ledger, "demo", "review-change"),
                         {"res-1": {"held": "0", "outcome": "settled"}})

    def test_timeout_with_unknown_outcome_never_releases(self):
        reserve(self.ledger, "demo", "review-change", "res-1", "10")
        outcome = settle(self.ledger, "demo", "review-change", "res-1", None)
        self.assertEqual(outcome["status"], "unknown_outcome")
        self.assertEqual(outcome["held"], "10")
        self.assertEqual(held(self.ledger, "demo", "review-change"),
                         {"res-1": {"held": "10", "outcome": "unknown"}})
        # The reservation is still there, so a later known settlement can
        # still land against it.
        settled = settle(self.ledger, "demo", "review-change", "res-1", "7")
        self.assertEqual(settled["released"], "3")
        self.assertEqual(held(self.ledger, "demo", "review-change")["res-1"]["held"], "0")

    def test_actual_above_the_worst_case_fails_closed(self):
        reserve(self.ledger, "demo", "review-change", "res-1", "5")
        with self.assertRaises(RelayError):
            settle(self.ledger, "demo", "review-change", "res-1", "6")

    def test_report_keeps_unknown_visible(self):
        reserve(self.ledger, "demo", "review-change", "res-1", "10")
        self.ledger.record("demo", "review-change", "unknown-1", "tool",
                           None, "USD", "unmeasured")
        report = self.ledger.report("demo", "review-change")
        self.assertIn("tool", report["by_unit"]["USD"]["unmeasured_components"])
        self.assertIsNone(report["by_unit"]["USD"]["complete_total"])


class GpuTests(unittest.TestCase):
    def test_hosted_gpu_is_not_double_counted(self):
        result = hosted_gpu_cost("0.05")
        self.assertIsNone(result["amount"])
        self.assertIn("included in provider quote", result["reason"])

    def test_self_hosted_gpu_lists_seconds_rental_and_rate_apart(self):
        cost = self_hosted_gpu_cost(gpu_seconds="120", rental_seconds="300",
                                    rate_per_second="0.0005")
        self.assertEqual(cost["gpu_seconds"]["value"], "120")
        self.assertEqual(cost["rental_seconds"]["value"], "300")
        self.assertEqual(cost["rate_allocation"]["value"], "0.06")
        self.assertEqual(cost["rate_allocation"]["money_origin"], "contract_rate")
        with self.assertRaises(RelayError):
            self_hosted_gpu_cost(gpu_seconds="300", rental_seconds="120",
                                 rate_per_second="0.0005")


if __name__ == "__main__":
    unittest.main()
