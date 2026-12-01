"""Re-probe OpenAI with gpt-6-luna (Sam, 2026-11-25: "openai 用 6luna 测试").

Same five steps as the W09 probe, OpenAI only, configured model
gpt-6-luna (verified live against /v1/models 2026-11-25; list prices
$0.10 in / $0.01 cached / $0.50 out per 1M tokens). Budget cap USD 1.00.
The key is read from the file Sam uploaded, held in memory only for
this run, and never written anywhere: the evidence JSON is checked for
the string "sk-" before it is written and the run fails closed if any
is found. Refuses to run twice: re-running would spend again without a
new instruction.

Run once from the handoff root with the probe venv:
    relaypatch/.venv-probe/bin/python artifacts/W09/run_live_probe_6luna.py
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
OUT = ROOT / "artifacts" / "W09" / "live_request_evidence_openai_6luna.json"
LEDGER_DB = ROOT / "artifacts" / "W09" / "probe_costs_6luna.sqlite3"
KEY_FILE = Path.home() / "workspace" / "user" / "files" / "openai_apikey.txt"


def read_key() -> str:
    """Read the OpenAI key file. Only shape is ever reported, never the key."""
    if not KEY_FILE.is_file():
        raise SystemExit("key file missing: " + str(KEY_FILE))
    key = KEY_FILE.read_text(encoding="utf-8").strip()
    if not key.startswith("sk-") or len(key.split()) != 1:
        raise SystemExit("key file is not a single sk- key")
    return key


def main() -> int:
    if OUT.exists():
        print("6-luna probe evidence already exists at " + str(OUT)
              + "; refusing to spend again without a new instruction")
        return 2
    if LEDGER_DB.exists():
        LEDGER_DB.unlink()
    store = Store(LEDGER_DB)
    ledger = CostLedger(store)
    try:
        reserve(ledger, "demo", "live-probe-6luna", "live-probe-6luna",
                BUDGET_USD, "USD")
        key = read_key()
        os.environ["RELAYPATCH_PROBE_API_KEY"] = key
        os.environ["RELAYPATCH_PROBE_AUTHORIZED"] = "1"
        os.environ["RELAYPATCH_PROBE_BUDGET_USD"] = BUDGET_USD
        try:
            result = run_probe("openai")
        finally:
            os.environ.pop("RELAYPATCH_PROBE_API_KEY", None)
            os.environ.pop("RELAYPATCH_PROBE_AUTHORIZED", None)
            os.environ.pop("RELAYPATCH_PROBE_BUDGET_USD", None)
        total = Decimal(result["estimated_cost_usd"])
        if total > Decimal(BUDGET_USD):
            raise SystemExit("probe estimate exceeds the budget cap")
        settlement = settle(ledger, "demo", "live-probe-6luna",
                            "live-probe-6luna", None)
        cost_ledger = ledger.report("demo", "live-probe-6luna")
        held_reservations = held(ledger, "demo", "live-probe-6luna")
    finally:
        store.close()
    report = {"schema_version": "relaypatch.handoff/0.1",
              "generated_by": "artifacts/W09/run_live_probe_6luna.py",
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
                       "provider bills it, so the reservation stays held. "
                       "Configured model gpt-6-luna per Sam's 2026-11-25 "
                       "instruction; the W09 probe used gpt-4o-mini."),
              "providers": {"openai": result}}
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if "sk-" in rendered:
        raise SystemExit("key material detected in the evidence; refusing to write it")
    OUT.write_text(rendered + "\n", encoding="utf-8")
    print(json.dumps({"status": "PROBED", "providers": ["openai"],
                      "configured_model": result["configured_model"],
                      "estimated_total_cost_usd": format(total, "f"),
                      "budget_usd": BUDGET_USD,
                      "settlement": settlement["status"],
                      "evidence": str(OUT)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
