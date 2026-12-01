"""Generate artifacts/W06/usage_mapping_contract.json from a real run.

Every figure is measured from the run itself: normalized quantities,
Decimal amounts, reservation lifecycle states and GPU line items. No
token count, no cost conversion beyond the price table in the file, no
model call. Run once from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W06/make_usage_contract.py
"""
from __future__ import annotations

import json
import platform
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from relaypatch import RelayError, Store  # noqa: E402
from relaypatch.costs import CostLedger  # noqa: E402
from relaypatch.usage import (  # noqa: E402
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

OUT = ROOT / "artifacts" / "W06" / "usage_mapping_contract.json"

TABLE = {"provider": "acme", "model": "model-2026-01", "currency": "USD",
         "effective_from": "2026-01-01", "source": "https://example.com/pricing",
         "unit": "token",
         "rates": {"input": "0.000001", "cached_input": "0.0000005",
                   "output": "0.000002", "reasoning": "0.000002"}}


def main() -> int:
    contract: dict = {"schema_version": "relaypatch.handoff/0.1",
                      "generated_by": "artifacts/W06/make_usage_contract.py",
                      "python": sys.version.split()[0],
                      "platform": platform.platform(),
                      "model_calls_performed": 0,
                      "note": "All amounts are Decimal strings computed in this run. Unknown stays unknown, never zero; a list-price computation is an estimate, never an invoice.",
                      "price_table": validate_price_table(TABLE),
                      "vendor_scope_mapping": [
                          {"vendor": "vendor-a", "input_tokens": "already includes cached_tokens",
                           "formula": "uncached = total_input - cached",
                           "reasoning_tokens": "already included in output_tokens",
                           "formula_output": "billable_output = output_total"},
                          {"vendor": "vendor-b", "input_tokens": "excludes cached_tokens",
                           "formula": "uncached = total_input",
                           "reasoning_tokens": "reported separately from output_tokens",
                           "formula_output": "billable_output = output_total + reasoning_tokens"}],
                      "steps": []}
    raw_a = {"input_tokens": 1000, "cached_tokens": 400, "output_tokens": 100,
             "reasoning_tokens": 50}
    raw_b = dict(raw_a)
    norm_a = normalize_usage(raw_a, cache_included=True, reasoning_included=True)
    norm_b = normalize_usage(raw_b, cache_included=False, reasoning_included=False)
    contract["steps"].append({"name": "vendor_scope_conversion",
                             "vendor_a_uncached_input": norm_a["uncached_input"],
                             "vendor_a_billable_output": norm_a["billable_output"],
                             "vendor_b_uncached_input": norm_b["uncached_input"],
                             "vendor_b_billable_output": norm_b["billable_output"],
                             "vendor_a_amount": price_usage(TABLE, norm_a, money_origin="list_price_estimate")["amount"],
                             "vendor_b_amount": price_usage(TABLE, norm_b, money_origin="list_price_estimate")["amount"]})
    missing = normalize_usage({}, cache_included=False, reasoning_included=False)
    priced_missing = price_usage(TABLE, missing, money_origin="list_price_estimate")
    estimate = estimate_tokens_from_chars("x" * 400)
    try:
        as_invoice(price_usage(TABLE, norm_a, money_origin="list_price_estimate"))
        invoice_check = "applied"
    except RelayError as exc:
        invoice_check = str(exc)
    contract["steps"].append({"name": "unknown_and_estimate_boundaries",
                             "missing_quantity_origin": missing["quantity_origin"],
                             "missing_amount": priced_missing["amount"],
                             "missing_money_origin": priced_missing["money_origin"],
                             "char_estimate": estimate,
                             "list_price_as_invoice": invoice_check})
    with tempfile.TemporaryDirectory() as tmp:
        store = Store()
        ledger = CostLedger(store)
        reserve(ledger, "demo", "review-change", "res-1", "10")
        unknown_settle = settle(ledger, "demo", "review-change", "res-1", None)
        held_after_timeout = held(ledger, "demo", "review-change")
        settled = settle(ledger, "demo", "review-change", "res-1", "6")
        held_after_settle = held(ledger, "demo", "review-change")
        report = ledger.report("demo", "review-change")
        store.close()
    contract["steps"].append({"name": "reservation_lifecycle",
                             "timeout_settlement": unknown_settle,
                             "held_after_timeout": held_after_timeout,
                             "settlement": settled,
                             "held_after_settlement": held_after_settle,
                             "complete_total": report["by_unit"]["USD"]["complete_total"],
                             "estimate_subtotal": report["by_unit"]["USD"]["estimate_known_subtotal"]})
    contract["steps"].append({"name": "gpu_accounting",
                             "hosted": hosted_gpu_cost("0.05"),
                             "self_hosted": self_hosted_gpu_cost(gpu_seconds="120",
                                                                 rental_seconds="300",
                                                                 rate_per_second="0.0005")})
    OUT.write_text(json.dumps(contract, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(contract, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
