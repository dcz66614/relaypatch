"""Frozen task set for the W12 bench (04_EVALUATION_PROTOCOL.md §4-§5).

28 distinct tasks: 16 deterministic protocol tasks (4A) and 12
structured-data tasks with ground truth (4C). Every task is pure data
(canonical JSON); the task list hash is frozen in the preregistration
before any run, and no task is tuned after seeing results.

Clusters: "protocol" vs "structured" (the split key, §5). Within each
cluster the tasks are divided into calibration (used to check the
harness) and holdout (kept frozen; nothing is tuned on either — there
is no live model in the offline run, so the split is recorded and
reported separately rather than used to select a winner).

Each task carries:
- object: the input object the baselines transmit.
- history: three prior turns; B0 sends the object + the latest turn,
  the naive baseline sends the object + all three.
- required_fields: the contract's field selection.
- required_material: the fields the receiver must actually get. Some
  tasks deliberately require a field outside required_fields (a unit,
  a timezone, an audit note, a source) — a concise or rule-based
  selection that misses it fails deterministically, instead of
  silently dropping it.
- expected: the ground truth the deterministic scorer checks.
- control_op: the shared deterministic operation the harness runs once
  per task through the real library code (not per baseline — the
  control plane is shared infrastructure; baselines differ in
  transmission, not in the state machine).
"""
from __future__ import annotations

from typing import Any

TASKS: list[dict[str, Any]] = []

# --- Protocol tasks (§4A) -------------------------------------------------
_PROTOCOL = [
    ("P01_repeat_ack", "calibration", "repeat_ack", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P02_duplicate_key_same", "calibration", "idempotent_same", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P03_duplicate_key_diff", "calibration", "idempotent_diff", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P04_auth_401_loop", "calibration", "blocked_401", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P05_wrong_scope", "calibration", "wrong_scope", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P06_wrong_digest", "calibration", "wrong_digest", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P07_missing_base", "holdout", "missing_base", {},
     ["limit_cents", "status"], ["limit_cents", "status", "revision_note"]),
    ("P08_concurrent_cas", "calibration", "concurrent_cas", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P09_epoch_restart", "calibration", "epoch_restart", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P10_model_switch", "holdout", "model_switch", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P11_missing_usage", "calibration", "missing_usage", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P12_budget_termination", "calibration", "budget_termination", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P13_oversize_payload", "holdout", "oversize_payload", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P14_unknown_schema", "calibration", "unknown_schema", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
    ("P15_numeric_unit_error", "holdout", "numeric_unit_error", {},
     ["amount"], ["amount", "currency"]),
    ("P16_native_unimplemented", "calibration", "native_unimplemented", {},
     ["limit_cents", "status"], ["limit_cents", "status"]),
]
for task_id, split, op, params, required, material in _PROTOCOL:
    TASKS.append({
        "task_id": task_id, "cluster": "protocol", "split": split,
        "kind": "protocol",
        "objective": "Check the deterministic protocol behaviour for " + task_id + ".",
        "object": {"limit_cents": 30000, "status": "approved",
                   "revision_note": "draft", "amount": "300.00",
                   "currency": "USD"},
        "history": [
            {"turn": 1, "note": "Earlier context, first turn."},
            {"turn": 2, "note": "Earlier context, second turn."},
            {"turn": 3, "note": "Earlier context, third turn."},
        ],
        "required_fields": required, "required_material": material,
        "expected": {"control": "pass"},
        "control_op": {"op": op, "params": params},
    })

# --- Structured-data tasks (§4C) ------------------------------------------
_STRUCTURED: list[tuple[str, str, dict[str, Any], list[str], list[str], dict[str, Any]]] = [
    ("S01_tax_gbp", "calibration",
     {"id": "INV-1001", "currency": "GBP", "net": "120.00", "tax_rate": "0.2"},
     ["id", "net", "tax_rate"], ["id", "net", "tax_rate", "currency"],
     {"gross": "144.00"}),
    ("S02_tax_usd_missing", "calibration",
     {"id": "INV-1002", "currency": "USD", "net": "50.00"},
     ["id", "net", "tax_rate"], ["id", "net", "tax_rate", "currency"],
     {"missing": ["tax_rate"]}),
    ("S03_version_delta", "calibration",
     {"id": "REL-9", "from": "1.2.3", "to": "1.4.0"},
     ["from", "to"], ["from", "to"],
     {"major": 1, "minor": 2}),
    ("S04_unit_convert", "holdout",
     {"id": "W-7", "kg": "5", "unit": "kg"},
     ["kg", "unit"], ["kg", "unit"],
     {"lb": "11.0231"}),
    ("S05_date_filter_tz", "calibration",
     {"id": "DL-3", "deadline_a": "2026-11-25T18:00:00+08:00",
      "deadline_b": "2026-11-25T12:00:00Z", "cutoff": "2026-11-25T12:00:00Z"},
     ["deadline_a", "deadline_b", "cutoff"],
     ["deadline_a", "deadline_b", "cutoff"],
     {"included": ["deadline_a"]}),
    ("S06_error_location", "holdout",
     {"id": "ERR-2", "amount": "100.00", "tax_rate": "bad",
      "audit_note": "tax_rate is not a decimal"},
     ["amount", "tax_rate"], ["amount", "tax_rate", "audit_note"],
     {"error_field": "tax_rate"}),
    ("S07_similar_ids", "calibration",
     {"id": "INV-1007", "other_id": "INV-1001", "amount": "10.00",
      "currency": "EUR"},
     ["id", "amount"], ["id", "amount", "currency"],
     {"id": "INV-1007"}),
    ("S08_negative_amount", "calibration",
     {"id": "REF-4", "amount": "-50.00", "currency": "EUR"},
     ["amount"], ["amount", "currency"],
     {"amount": "-50.00"}),
    ("S09_currency_mismatch", "holdout",
     {"id": "FX-1", "amount": "20.00", "currency": "EUR",
      "expected_currency": "USD"},
     ["amount", "currency"], ["amount", "currency", "expected_currency"],
     {"mismatch": ["currency"]}),
    ("S10_chinese_invoice", "calibration",
     {"id": "发票-2026-001", "currency": "CNY", "net": "1000.00",
      "tax_rate": "0.13"},
     ["id", "net", "tax_rate"], ["id", "net", "tax_rate", "currency"],
     {"gross": "1130.00"}),
    ("S11_duplicate_rows", "holdout",
     {"id": "ROW-5", "row_id": "ROW-5", "source": "ledger-a",
      "duplicate_source": "ledger-b"},
     ["row_id"], ["row_id", "source", "duplicate_source"],
     {"conflict": ["row_id"]}),
    ("S12_empty_table", "calibration",
     {"id": "T-0", "rows": []},
     ["rows"], ["rows"],
     {"rows": 0, "cpao": "undefined"}),
]
for task_id, split, obj, required, material, expected in _STRUCTURED:
    TASKS.append({
        "task_id": task_id, "cluster": "structured", "split": split,
        "kind": "structured",
        "objective": "Compute the ground-truth values for " + task_id + ".",
        "object": obj,
        "history": [
            {"turn": 1, "note": "Earlier context, first turn."},
            {"turn": 2, "note": "Earlier context, second turn."},
            {"turn": 3, "note": "Earlier context, third turn."},
        ],
        "required_fields": required, "required_material": material,
        "expected": expected,
        "control_op": None,
    })


def task_by_id(task_id: str) -> dict[str, Any]:
    for task in TASKS:
        if task["task_id"] == task_id:
            return task
    raise KeyError("unknown task: " + task_id)
