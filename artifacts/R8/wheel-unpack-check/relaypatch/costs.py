"""Decimal accounting with units and evidence tiers kept separate."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, localcontext
from typing import Any

from .canonical import RelayError, canonical, decode, digest, identifier
from .store import Store

BASES = {"provider_actual", "local_measured", "estimate", "unmeasured"}


def decimal_text(value: str) -> str:
    if type(value) is not str or len(value) > 100:
        raise RelayError("amount must be a bounded decimal string, not float")
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise RelayError("invalid decimal amount") from exc
    if not amount.is_finite() or amount < 0 or len(amount.as_tuple().digits) > 30 or abs(amount.as_tuple().exponent) > 30:
        raise RelayError("invalid or oversized decimal amount")
    if amount == 0:
        return "0"
    text = format(amount, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


class CostLedger:
    def __init__(self, store: Store) -> None:
        self.store = store

    def record(self, tenant: str, task: str, entry_id: str, component: str,
               value: str | None, unit: str, basis: str) -> dict[str, Any]:
        self.store.scope(tenant, task)
        for item in (entry_id, component, unit):
            identifier(item)
        if basis not in BASES or (basis == "unmeasured") != (value is None):
            raise RelayError("unknown values must be null with an unmeasured basis")
        body = {"entry_id": entry_id, "component": component, "value": decimal_text(value) if value is not None else None, "unit": unit, "basis": basis}
        ref = digest(body)
        with self.store.transaction():
            old = self.store.db.execute("SELECT digest FROM costs WHERE tenant=? AND task=? AND entry_id=?", (tenant, task, entry_id)).fetchone()
            if old and old["digest"] != ref:
                raise RelayError("cost entry idempotency conflict")
            self.store.db.execute("INSERT OR IGNORE INTO costs VALUES (?, ?, ?, ?, ?)", (tenant, task, entry_id, ref, canonical(body)))
        return body

    def report(self, tenant: str, task: str) -> dict[str, Any]:
        self.store.scope(tenant, task)
        entries = []
        for row in self.store.db.execute("SELECT digest,payload FROM costs WHERE tenant=? AND task=? ORDER BY entry_id", (tenant, task)):
            body = decode(row["payload"])
            if digest(body) != row["digest"] or canonical(body) != row["payload"]:
                raise RelayError("cost ledger integrity failure")
            entries.append(body)
        units: dict[str, Any] = {}
        for unit in sorted({entry["unit"] for entry in entries}):
            groups = {basis: [entry for entry in entries if entry["unit"] == unit and entry["basis"] == basis] for basis in BASES}
            summary: dict[str, Any] = {}
            for basis in sorted(BASES - {"unmeasured"}):
                with localcontext() as ctx:
                    ctx.prec = 100
                    total = sum((Decimal(entry["value"]) for entry in groups[basis]), Decimal(0))
                summary[basis + "_known_subtotal"] = format(total, "f") if groups[basis] else None
            summary["unmeasured_components"] = [entry["component"] for entry in groups["unmeasured"]]
            summary["complete_total"] = None if groups["unmeasured"] or groups["estimate"] else summary["provider_actual_known_subtotal"] if not groups["local_measured"] else None
            units[unit] = summary
        return {"entries": entries, "by_unit": units,
            "note": "known subtotals are not a complete invoice; estimates and local measurements stay separate"}
