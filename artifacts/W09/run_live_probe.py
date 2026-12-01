"""Run the W09 live probe for OpenAI + DeepSeek (Sam's choice, 2026-11-24).

Reads the two API keys from the files Sam uploaded, holds each only in
memory for its own provider run, and never writes a key anywhere: the
evidence JSON is checked for the string "sk-" before it is written and
the run fails closed if any is found. Budget cap is USD 1.00 for both
providers together; each probe call is a few tokens at list prices, so
the expected spend is a fraction of a cent. The invoice amount is not
known until the providers bill it, so the ledger reservation stays
held as unknown_outcome and the estimate is recorded as
list_price_estimate, never as an invoice.

Run once from the handoff root with the probe venv:
    relaypatch/.venv-probe/bin/python artifacts/W09/run_live_probe.py
Refuses to run twice: re-running would spend again without a new
instruction.
"""
from __future__ import annotations

import json
import os
import platform
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from relaypatch import Store  # noqa: E402
from relaypatch.adapters.probe import probe as run_probe  # noqa: E402
from relaypatch.costs import CostLedger  # noqa: E402
from relaypatch.usage import held, reserve, settle  # noqa: E402

BUDGET_USD = "1"
OUT = ROOT / "artifacts" / "W09" / "live_request_evidence.json"
LEDGER_DB = ROOT / "artifacts" / "W09" / "probe_costs.sqlite3"
KEY_FILES = {
    "openai": Path.home() / "workspace" / "user" / "files" / "openai_apikey.txt",
    "deepseek": Path.home() / "workspace" / "user" / "files" / "deepseek_apikey.txt",
}


def read_key(provider: str) -> str:
    """Read one key file. Only shape is ever reported, never the key."""
    path = KEY_FILES[provider]
    if not path.is_file():
        raise SystemExit("key file missing for " + provider + ": " + str(path))
    key = path.read_text(encoding="utf-8").strip()
    if not key.startswith("sk-") or len(key.split()) != 1:
        raise SystemExit("key file for " + provider + " is not a single sk- key")
    return key


def main() -> int:
    if OUT.exists():
        print("live probe evidence already exists at " + str(OUT)
              + "; refusing to spend again without a new instruction")
        return 2
    if LEDGER_DB.exists():
        LEDGER_DB.unlink()
    store = Store(LEDGER_DB)
    ledger = CostLedger(store)
    try:
        reserve(ledger, "demo", "live-probe", "live-probe", BUDGET_USD, "USD")
        results: dict = {}
        total = Decimal(0)
        for provider in ("openai", "deepseek"):
            key = read_key(provider)
            os.environ["RELAYPATCH_PROBE_API_KEY"] = key
            os.environ["RELAYPATCH_PROBE_AUTHORIZED"] = "1"
            os.environ["RELAYPATCH_PROBE_BUDGET_USD"] = BUDGET_USD
            try:
                results[provider] = run_probe(provider)
            finally:
                os.environ.pop("RELAYPATCH_PROBE_API_KEY", None)
                os.environ.pop("RELAYPATCH_PROBE_AUTHORIZED", None)
                os.environ.pop("RELAYPATCH_PROBE_BUDGET_USD", None)
            total += Decimal(results[provider]["estimated_cost_usd"])
        if total > Decimal(BUDGET_USD):
            raise SystemExit("probe estimate exceeds the budget cap")
        settlement = settle(ledger, "demo", "live-probe", "live-probe", None)
        cost_ledger = ledger.report("demo", "live-probe")
        held_reservations = held(ledger, "demo", "live-probe")
    finally:
        store.close()
    report = {"schema_version": "relaypatch.handoff/0.1",
              "generated_by": "artifacts/W09/run_live_probe.py",
              "checked_on": "2026-11-25",
              "python": sys.version.split()[0],
              "platform": platform.platform(),
              "budget_usd": BUDGET_USD,
              "estimated_total_cost_usd": format(total, "f"),
              "money_origin": "list_price_estimate",
              "cost_ledger": cost_ledger,
              "held_reservations": held_reservations,
              "settlement": settlement,
              "note": ("The estimate is priced from provider-reported usage at "
                       "list prices; the invoice amount is unknown until the "
                       "providers bill it, so the reservation stays held."),
              "providers": results}
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if "sk-" in rendered:
        raise SystemExit("key material detected in the evidence; refusing to write it")
    OUT.write_text(rendered + "\n", encoding="utf-8")
    print(json.dumps({"status": "PROBED", "providers": list(results),
                      "estimated_total_cost_usd": format(total, "f"),
                      "budget_usd": BUDGET_USD,
                      "settlement": settlement["status"],
                      "evidence": str(OUT)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
