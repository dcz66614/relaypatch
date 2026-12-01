"""Provider usage normalization, price tables and cost reservations (W06).

Built on ``CostLedger`` (``costs.py``), which already records Decimal
amounts per entry with an evidence basis and keeps unmeasured values
null. This module adds the usage layer the spec requires
(``03_TECHNICAL_SPEC.md`` §13, ``04_EVALUATION_PROTOCOL.md`` §80/§122):

- The raw provider usage is preserved verbatim; standardized fields
  carry their origin and their scope separately.
- Vendor scope differences are converted explicitly, per vendor, never
  by one formula: a vendor whose ``input_tokens`` already includes
  cached tokens reports ``uncached = total_input - cached``; a vendor
  whose cache read/write are separate never has the cached tokens
  subtracted from a total that never contained them. Reasoning tokens
  already included in output are never added twice.
- Money has three layers that must not be confused: observed provider
  usage, a price-table computation, and an external invoice amount.
  Only the invoice layer is an invoice. A list-price computation is an
  estimate; a character-count estimate is not provider usage.
- Missing usage is never zero. An unknown total stays unknown.
- Before a request, the worst-case cost is reserved; a timeout whose
  outcome is unknown never releases a potentially-spent budget.
"""
from __future__ import annotations

import re
from decimal import Decimal, localcontext
from typing import Any

from .canonical import RelayError, canonical, digest, identifier
from .costs import CostLedger, decimal_text

QUANTITY_ORIGINS = {"provider_reported", "measured", "missing"}
MONEY_ORIGINS = {"invoice", "contract_rate", "list_price_estimate", "missing"}
COST_CATEGORIES = {"sender", "receiver", "selector", "compressor", "verifier",
                   "tool", "retry", "fallback", "cache_storage", "cpu", "gpu", "network"}
RATE_KINDS = {"input", "cached_input", "output", "reasoning", "gpu_second"}
PRICE_TABLE_KEYS = {"provider", "model", "currency", "effective_from", "source",
                    "unit", "rates"}


def _count(value: Any, name: str) -> int:
    if type(value) is not int or value < 0:
        raise RelayError(f"{name} must be a non-negative integer")
    return value


def validate_price_table(table: Any) -> dict[str, Any]:
    """Validate a price table: provider, model, currency, effective date,
    source and unit are all required, and every rate is a Decimal string.
    A table that cannot name its source or its effective date cannot
    price anything."""
    if not isinstance(table, dict) or set(table) != PRICE_TABLE_KEYS:
        raise RelayError("price table must carry provider, model, currency, effective_from, source, unit and rates")
    for key in ("provider", "model", "currency", "unit"):
        identifier(table[key])
    # The source is a URL or a document reference, not an identifier: it
    # may contain slashes. It must still be a bounded, single-line string.
    source = table["source"]
    if (type(source) is not str or not source or len(source) > 512
            or any(ch.isspace() for ch in source)):
        raise RelayError("price table source must be a bounded reference string")
    effective_from = table["effective_from"]
    if (type(effective_from) is not str
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", effective_from)):
        raise RelayError("price table effective_from must be a YYYY-MM-DD date")
    rates = table["rates"]
    if not isinstance(rates, dict) or not rates or any(kind not in RATE_KINDS for kind in rates):
        raise RelayError("price table rates must name known token or GPU kinds")
    checked = {kind: decimal_text(rate) for kind, rate in rates.items()}
    return {**table, "rates": checked}


def normalize_usage(raw_usage: Any, *, cache_included: bool, reasoning_included: bool,
                    quantity_origin: str = "provider_reported") -> dict[str, Any]:
    """Normalize one raw provider usage record, keeping the raw record
    verbatim. ``cache_included`` says whether this vendor's
    ``input_tokens`` already contains the cached tokens;
    ``reasoning_included`` says whether its ``output_tokens`` already
    contains the reasoning tokens. The two scopes are independent and
    are never conflated. A record missing its counts has quantity
    origin ``missing`` and no quantities at all."""
    if type(cache_included) is not bool or type(reasoning_included) is not bool:
        raise RelayError("usage scopes must be booleans")
    if quantity_origin not in QUANTITY_ORIGINS:
        raise RelayError("unknown quantity origin")
    canonical(raw_usage)
    missing = {"raw_usage": raw_usage, "quantity_origin": "missing",
               "input_total": None, "cached_tokens": None, "uncached_input": None,
               "output_total": None, "reasoning_tokens": None, "billable_output": None,
               "cache_included": cache_included, "reasoning_included": reasoning_included}
    if not isinstance(raw_usage, dict) or quantity_origin == "missing":
        return missing
    if "input_tokens" not in raw_usage or "output_tokens" not in raw_usage:
        # Missing counts are missing, not zero and not an error: the
        # record stays unknown and prices to None.
        return missing
    input_total = _count(raw_usage["input_tokens"], "input_tokens")
    output_total = _count(raw_usage["output_tokens"], "output_tokens")
    cached = _count(raw_usage.get("cached_tokens", 0), "cached_tokens")
    reasoning = _count(raw_usage.get("reasoning_tokens", 0), "reasoning_tokens")
    if cache_included and cached > input_total:
        raise RelayError("cached tokens exceed the reported input total")
    uncached = input_total - cached if cache_included else input_total
    billable = output_total if reasoning_included else output_total + reasoning
    return {"raw_usage": raw_usage, "quantity_origin": quantity_origin,
            "input_total": input_total, "cached_tokens": cached, "uncached_input": uncached,
            "output_total": output_total, "reasoning_tokens": reasoning,
            "billable_output": billable,
            "cache_included": cache_included, "reasoning_included": reasoning_included}


def price_usage(price_table: Any, normalized: dict[str, Any], *,
                money_origin: str) -> dict[str, Any]:
    """Price a normalized usage record against a price table. The amount
    is a Decimal string or None; an unknown quantity, a missing price
    table or a missing rate yields None, never zero. The money origin
    is carried with the amount: a ``list_price_estimate`` computation
    is an estimate and must never be presented as an invoice."""
    table = validate_price_table(price_table)
    if money_origin not in MONEY_ORIGINS:
        raise RelayError("unknown money origin")
    if not isinstance(normalized, dict) or normalized.get("quantity_origin") == "missing":
        return {"amount": None, "money_origin": "missing",
                "quantity_origin": "missing", "currency": table["currency"]}
    rates = table["rates"]
    for kind in ("input", "output"):
        if kind not in rates:
            return {"amount": None, "money_origin": "missing",
                    "quantity_origin": normalized["quantity_origin"],
                    "currency": table["currency"]}
    if normalized["cached_tokens"] and "cached_input" not in rates:
        return {"amount": None, "money_origin": "missing",
                "quantity_origin": normalized["quantity_origin"],
                "currency": table["currency"]}
    if normalized["reasoning_tokens"] and not normalized["reasoning_included"] and "reasoning" not in rates:
        return {"amount": None, "money_origin": "missing",
                "quantity_origin": normalized["quantity_origin"],
                "currency": table["currency"]}
    with localcontext() as ctx:
        ctx.prec = 100
        amount = (Decimal(normalized["uncached_input"]) * Decimal(rates["input"])
                  + Decimal(normalized["cached_tokens"]) * Decimal(rates.get("cached_input", "0"))
                  + Decimal(normalized["output_total"]) * Decimal(rates["output"])
                  + (Decimal(0) if normalized["reasoning_included"]
                     else Decimal(normalized["reasoning_tokens"]) * Decimal(rates.get("reasoning", "0"))))
    return {"amount": decimal_text(format(amount, "f")),
            "money_origin": money_origin,
            "quantity_origin": normalized["quantity_origin"],
            "currency": table["currency"]}


def estimate_tokens_from_chars(text: str) -> dict[str, Any]:
    """A character-count estimate. It is an estimate of last resort: its
    quantity origin is ``missing``, never ``provider_reported`` and
    never ``measured``. Priced at best as a list-price estimate, it can
    never become provider usage or an invoice."""
    if type(text) is not str:
        raise RelayError("text must be a string")
    return {"tokens": len(text) // 4, "quantity_origin": "missing",
            "method": "chars_div_4_estimate"}


def as_invoice(priced: dict[str, Any]) -> str:
    """Return the amount only when its money origin is an invoice.
    Anything else is not an invoice and must not be presented as one."""
    if not isinstance(priced, dict) or priced.get("money_origin") != "invoice":
        raise RelayError("amount is not an invoice amount")
    if priced.get("amount") is None:
        raise RelayError("invoice amount is unknown")
    return priced["amount"]


def reserve(ledger: CostLedger, tenant: str, task: str, reservation_id: str,
            worst_case: str, unit: str = "USD") -> dict[str, Any]:
    """Reserve the worst-case cost before a request is sent. The
    reservation is an estimate entry in the ledger, idempotent by
    reservation id; reserving the same id with a different worst case
    is a conflict. A request with no known upper bound must not be
    sent; this function cannot invent one."""
    identifier(reservation_id)
    entry = ledger.record(tenant, task, reservation_id + ":reservation",
                          "reservation", worst_case, unit, "estimate")
    return {"reservation_id": reservation_id, "worst_case": entry["value"],
            "unit": unit, "status": "reserved"}


def _reservation_entries(ledger: CostLedger, tenant: str, task: str) -> list[dict[str, Any]]:
    return ledger.report(tenant, task)["entries"]


def _reserved_amount(ledger: CostLedger, tenant: str, task: str, reservation_id: str) -> Decimal:
    for entry in _reservation_entries(ledger, tenant, task):
        if entry["entry_id"] == reservation_id + ":reservation":
            return Decimal(entry["value"])
    raise RelayError("no such reservation")


def settle(ledger: CostLedger, tenant: str, task: str, reservation_id: str,
           actual: str | None) -> dict[str, Any]:
    """Settle a reservation against the actual usage. With a known
    actual cost, the settlement and any release of the unused remainder
    are recorded; settling twice with the same actual is a no-op and
    with a different actual is a conflict. With an unknown actual
    (timeout, lost response) nothing is written and nothing is
    released: the whole reservation stays held, because the call may
    already have been billed."""
    identifier(reservation_id)
    if actual is not None:
        decimal_text(actual)
    reserved = _reserved_amount(ledger, tenant, task, reservation_id)
    if actual is None:
        return {"reservation_id": reservation_id, "status": "unknown_outcome",
                "held": decimal_text(format(reserved, "f")),
                "reason": "outcome unknown; reservation stays held"}
    actual_amount = Decimal(actual)
    if actual_amount > reserved:
        raise RelayError("actual cost exceeds the reserved worst case")
    ledger.record(tenant, task, reservation_id + ":settlement",
                  "settlement", actual, "USD", "provider_actual")
    released = reserved - actual_amount
    if released > 0:
        ledger.record(tenant, task, reservation_id + ":release",
                      "reservation_release", decimal_text(format(released, "f")),
                      "USD", "provider_actual")
    return {"reservation_id": reservation_id, "status": "settled",
            "actual": decimal_text(actual),
            "released": decimal_text(format(released, "f"))}


def held(ledger: CostLedger, tenant: str, task: str) -> dict[str, Any]:
    """How much is still held per reservation: reserved minus settled
    minus released. Reservations with no settlement are listed as
    unknown outcomes, not as zero."""
    by_reservation: dict[str, dict[str, Any]] = {}
    for entry in _reservation_entries(ledger, tenant, task):
        entry_id = entry["entry_id"]
        if entry_id.endswith(":reservation"):
            key = entry_id[: -len(":reservation")]
            by_reservation.setdefault(key, {"reserved": Decimal(0), "settled": None,
                                            "released": Decimal(0)})
            by_reservation[key]["reserved"] += Decimal(entry["value"])
        elif entry_id.endswith(":settlement"):
            key = entry_id[: -len(":settlement")]
            by_reservation.setdefault(key, {"reserved": Decimal(0), "settled": None,
                                            "released": Decimal(0)})
            by_reservation[key]["settled"] = Decimal(entry["value"])
        elif entry_id.endswith(":release"):
            key = entry_id[: -len(":release")]
            by_reservation.setdefault(key, {"reserved": Decimal(0), "settled": None,
                                            "released": Decimal(0)})
            by_reservation[key]["released"] += Decimal(entry["value"])
    out: dict[str, Any] = {}
    for key, amounts in sorted(by_reservation.items()):
        settled = amounts["settled"] if amounts["settled"] is not None else Decimal(0)
        held_amount = amounts["reserved"] - settled - amounts["released"]
        out[key] = {"held": decimal_text(format(held_amount, "f")),
                    "outcome": "settled" if amounts["settled"] is not None else "unknown"}
    return out


def hosted_gpu_cost(provider_amount: str) -> dict[str, Any]:
    """A hosted API quote already includes its compute. The GPU cost
    is therefore zero additional: adding a separate GPU line would
    double-count it. Returns no amount, with the reason attached."""
    decimal_text(provider_amount)
    return {"amount": None, "reason": "included in provider quote; no separate GPU charge"}


def self_hosted_gpu_cost(*, gpu_seconds: str, rental_seconds: str,
                         rate_per_second: str) -> dict[str, Any]:
    """Self-hosted GPU cost as three separate line items: actual GPU
    seconds (measured), rental duration and the rate allocation. They
    are listed apart, not merged into one number, so the rental
    overhead is visible instead of hidden inside a compute total."""
    seconds = Decimal(decimal_text(gpu_seconds))
    rental = Decimal(decimal_text(rental_seconds))
    rate = Decimal(decimal_text(rate_per_second))
    if rental < seconds:
        raise RelayError("rental duration cannot be shorter than GPU seconds used")
    with localcontext() as ctx:
        ctx.prec = 100
        allocation = seconds * rate
    return {"gpu_seconds": {"value": decimal_text(format(seconds, "f")),
                            "unit": "second", "quantity_origin": "measured"},
            "rental_seconds": {"value": decimal_text(format(rental, "f")),
                               "unit": "second", "quantity_origin": "measured"},
            "rate_allocation": {"value": decimal_text(format(allocation, "f")),
                                "unit": "USD", "quantity_origin": "measured",
                                "money_origin": "contract_rate"}}
