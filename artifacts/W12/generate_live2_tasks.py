"""Generate the live2 task list for RP-W12-20261128-live2 (pure offline).

Expands the frozen 28 tasks to 6,805 tasks (28 frozen + 6,777 new),
programmatically templated and isomorphic to the frozen set:

- protocol: 3,889 total (16 frozen + 3,873 new), cycling the 16 frozen
  control ops in their frozen order. The extra-material field follows
  the op, exactly as in the frozen set: missing_base adds
  revision_note, numeric_unit_error adds currency; the other 14 ops
  add none. That gives 484/3,873 = 12.50% extra in the new protocol
  tasks.
- structured: 2,916 total (12 frozen + 2,904 new), cycling the 12
  frozen structured slots in their frozen order (tax_gross twice, once
  as the GBP-style invoice and once as the CNY invoice). The
  extra-material field follows the template, exactly as in the frozen
  set: tax_gross / tax_missing / error_location / similar_ids /
  negative_amount / currency_mismatch / duplicate_rows carry one (or
  for duplicate_rows, two) extra fields; version_delta /
  unit_convert / date_filter_tz / empty_table carry none. That gives
  1,936/2,904 = 66.67% extra in the new structured tasks.
- splits: exact counts, labels shuffled with a dedicated seeded RNG
  (protocol new: holdout 968 / calibration 2,905; structured new:
  holdout 968 / calibration 1,936). Totals: holdout 1,944,
  calibration 4,861. The frozen 28 keep their original splits.
- every extra field is a field the task object actually has (per
  strategies._record, a field absent from the object is the scorer's
  business, not a transmission failure).
- task_id: P017_repeat_ack ... (protocol, numbered from P017 in
  generation order + op name) and S013_tax_gross ... (structured,
  numbered from S013 + template name). New tasks carry a "template"
  field; the frozen 28 are copied verbatim (no template field).

Seed 20261128, fixed. Re-running this script reproduces the same
list byte for byte. No network, no model calls, no spend.

Run from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W12/generate_live2_tasks.py
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from bench.compare import _FROZEN_TEMPLATE  # noqa: E402
from bench.tasks import TASKS  # noqa: E402
from relaypatch.canonical import canonical, digest  # noqa: E402

SEED = 20261128
OUT = ROOT / "artifacts" / "W12" / "live2_tasks.json"

PROTOCOL_OPS = [
    "repeat_ack", "idempotent_same", "idempotent_diff", "blocked_401",
    "wrong_scope", "wrong_digest", "missing_base", "concurrent_cas",
    "epoch_restart", "model_switch", "missing_usage", "budget_termination",
    "oversize_payload", "unknown_schema", "numeric_unit_error",
    "native_unimplemented",
]
# op -> extra required_material field (None = no extra field).
PROTOCOL_EXTRA: dict[str, str | None] = {
    "missing_base": "revision_note",
    "numeric_unit_error": "currency",
}

# The 12 frozen structured slots, in frozen order. tax_gross appears
# twice (S01 GBP-style, S10 CNY invoice); both use the tax_gross
# generator, which emits a CNY invoice id when it picks CNY.
STRUCTURED_SLOTS = [
    "tax_gross", "tax_missing", "version_delta", "unit_convert",
    "date_filter_tz", "error_location", "similar_ids", "negative_amount",
    "currency_mismatch", "tax_gross", "duplicate_rows", "empty_table",
]

CURRENCIES = ["USD", "GBP", "EUR", "CNY", "JPY"]
TAX_RATES = ["0.05", "0.08", "0.1", "0.13", "0.15", "0.2", "0.25"]
REVISION_NOTES = ["draft", "final", "v2", "reviewed"]
STATUSES = ["approved", "pending", "rejected"]
BAD_RATES = ["bad", "n/a", "12%", ""]
TIMEZONES = ["+08:00", "+00:00", "-05:00", "+05:30"]
LEDGERS = ["ledger-a", "ledger-b", "ledger-c", "ledger-d"]

HISTORY = [
    {"turn": 1, "note": "Earlier context, first turn."},
    {"turn": 2, "note": "Earlier context, second turn."},
    {"turn": 3, "note": "Earlier context, third turn."},
]


def _money(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def list_sha256(tasks: list[dict]) -> str:
    """Hash of the whole task list.

    relaypatch.canonical.digest cannot hash this list: canonical()
    caps a single JSON value at 1,048,576 bytes and 4,096 items, and
    the 6,805-task list is ~4 MB. This uses the same byte
    serialization canonical() uses (sorted keys, compact separators,
    UTF-8, no floats) via hashlib directly, so on any list small
    enough for canonical() the two hashes agree.
    """
    data = json.dumps(tasks, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _effective_template(task: dict) -> str | None:
    """The template a task belongs to, for dedup purposes.

    New tasks carry "template". Frozen protocol tasks carry no
    template field, so their control-op name is their template;
    frozen structured tasks resolve through the scorer's frozen map.
    Without this, the 14 frozen protocol tasks without an extra field
    would share one digest key: they have identical objects,
    required fields/material and expected values, and differ only in
    the control op they exercise.
    """
    if task.get("template"):
        return task["template"]
    if task.get("control_op"):
        return task["control_op"]["op"]
    return _FROZEN_TEMPLATE.get(task["task_id"])


def _digest_key(task: dict) -> str:
    return digest({
        "cluster": task["cluster"],
        "template": _effective_template(task),
        "object": task["object"],
        "required_fields": task["required_fields"],
        "required_material": task["required_material"],
        "expected": task["expected"],
    })


def _protocol_task(rng: random.Random, index: int, op: str) -> dict:
    limit_cents = rng.randrange(1000, 1_000_000, 100)
    obj = {
        "limit_cents": limit_cents,
        "status": rng.choice(STATUSES),
        "revision_note": rng.choice(REVISION_NOTES),
        "amount": _money(rng.randrange(100, 1_000_000)),
        "currency": rng.choice(CURRENCIES),
    }
    if op == "numeric_unit_error":
        required = ["amount"]
    else:
        required = ["limit_cents", "status"]
    material = list(required)
    extra = PROTOCOL_EXTRA.get(op)
    if extra is not None:
        material.append(extra)
    return {
        "task_id": f"P{17 + index:03d}_{op}",
        "cluster": "protocol",
        "split": "calibration",  # placeholder; assigned after generation
        "kind": "protocol",
        "objective": "Check the deterministic protocol behaviour for "
                     f"P{17 + index:03d}_{op}.",
        "object": obj,
        "history": [dict(h) for h in HISTORY],
        "required_fields": required,
        "required_material": material,
        "expected": {"control": "pass"},
        "control_op": {"op": op, "params": {}},
        "template": op,
    }


def _tax_gross(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    currency = rng.choice(CURRENCIES)
    if currency == "CNY":
        task_id_part = f"发票-{rng.randrange(2024, 2027)}-{rng.randrange(1, 1000):03d}"
    else:
        task_id_part = f"INV-{rng.randrange(1000, 10000)}"
    net = _money(rng.randrange(1000, 1_000_000))
    rate = rng.choice(TAX_RATES)
    gross = format((Decimal(net) * (Decimal(1) + Decimal(rate))).quantize(
        Decimal("0.01")), "f")
    obj = {"id": task_id_part, "currency": currency, "net": net,
           "tax_rate": rate}
    return obj, ["id", "net", "tax_rate"], \
        ["id", "net", "tax_rate", "currency"], {"gross": gross}


def _tax_missing(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    obj = {"id": f"INV-{rng.randrange(1000, 10000)}",
           "currency": rng.choice(CURRENCIES),
           "net": _money(rng.randrange(1000, 1_000_000))}
    return obj, ["id", "net", "tax_rate"], \
        ["id", "net", "tax_rate", "currency"], {"missing": ["tax_rate"]}


def _version_delta(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    def semver() -> list[int]:
        return [rng.randrange(0, 10), rng.randrange(0, 30),
                rng.randrange(0, 30)]

    a, b = semver(), semver()
    obj = {"id": f"REL-{rng.randrange(1, 1000)}",
           "from": ".".join(str(p) for p in a),
           "to": ".".join(str(p) for p in b)}
    # Scorer quirk, kept verbatim: major is the target major, minor
    # is target minor minus source minor (patch ignored, major delta
    # ignored).
    expected = {"major": b[0], "minor": b[1] - a[1]}
    return obj, ["from", "to"], ["from", "to"], expected


def _unit_convert(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    kg = _money(rng.randrange(50, 100_000))
    lb = format((Decimal(kg) * Decimal("2.20462")).quantize(
        Decimal("0.0001")), "f")
    obj = {"id": f"W-{rng.randrange(1, 1000)}", "kg": kg, "unit": "kg"}
    return obj, ["kg", "unit"], ["kg", "unit"], {"lb": lb}


def _date_filter_tz(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    def aware(day: int, hour: int, minute: int, tz: str) -> datetime:
        if tz == "+00:00":
            offset = timezone.utc
        else:
            sign = 1 if tz[0] == "+" else -1
            hh, mm = int(tz[1:3]), int(tz[4:6])
            offset = timezone(sign * timedelta(hours=hh, minutes=mm))
        return datetime(2026, 11, day, hour, minute, tzinfo=offset)

    def fmt(dt: datetime) -> str:
        text = dt.isoformat()
        return text[:-6] + "Z" if text.endswith("+00:00") else text

    def parse(value: str) -> datetime:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    day = rng.randrange(20, 31)
    cutoff = aware(day, rng.randrange(0, 24), rng.choice([0, 15, 30, 45]),
                   rng.choice(TIMEZONES))
    deadlines = {}
    for key in ("deadline_a", "deadline_b"):
        delta = timedelta(hours=rng.randrange(-12, 13),
                          minutes=rng.choice([0, 15, 30, 45]))
        deadlines[key] = aware(day, 0, 0, "+00:00") + delta
        # Re-attach a random timezone by re-expressing the same instant.
        tz = rng.choice(TIMEZONES)
        deadlines[key] = deadlines[key].astimezone(
            timezone.utc if tz == "+00:00" else timezone(
                timedelta(hours=int(tz[1:3]) * (1 if tz[0] == "+" else -1),
                          minutes=int(tz[4:6]) * (1 if tz[0] == "+" else -1))))
    obj = {"id": f"DL-{rng.randrange(1, 1000)}",
           "deadline_a": fmt(deadlines["deadline_a"]),
           "deadline_b": fmt(deadlines["deadline_b"]),
           "cutoff": fmt(cutoff)}
    included = [k for k in ("deadline_a", "deadline_b")
                if parse(obj[k]) < parse(obj["cutoff"])]
    return obj, ["deadline_a", "deadline_b", "cutoff"], \
        ["deadline_a", "deadline_b", "cutoff"], {"included": included}


def _error_location(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    obj = {"id": f"ERR-{rng.randrange(1, 1000)}",
           "amount": _money(rng.randrange(100, 1_000_000)),
           "tax_rate": rng.choice(BAD_RATES),
           "audit_note": "tax_rate is not a decimal"}
    return obj, ["amount", "tax_rate"], \
        ["amount", "tax_rate", "audit_note"], {"error_field": "tax_rate"}


def _similar_ids(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    num = rng.randrange(1000, 10000)
    digits = list(str(num))
    pos = rng.randrange(len(digits))
    replacement = rng.choice([d for d in "0123456789" if d != digits[pos]])
    digits[pos] = replacement
    other = int("".join(digits))
    obj = {"id": f"INV-{num}", "other_id": f"INV-{other}",
           "amount": _money(rng.randrange(100, 1_000_000)),
           "currency": rng.choice(CURRENCIES)}
    return obj, ["id", "amount"], ["id", "amount", "currency"], \
        {"id": f"INV-{num}"}


def _negative_amount(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    amount = "-" + _money(rng.randrange(100, 1_000_000))
    obj = {"id": f"REF-{rng.randrange(1, 1000)}", "amount": amount,
           "currency": rng.choice(CURRENCIES)}
    return obj, ["amount"], ["amount", "currency"], {"amount": amount}


def _currency_mismatch(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    currency, expected_currency = rng.sample(CURRENCIES, 2)
    obj = {"id": f"FX-{rng.randrange(1, 1000)}",
           "amount": _money(rng.randrange(100, 1_000_000)),
           "currency": currency, "expected_currency": expected_currency}
    return obj, ["amount", "currency"], \
        ["amount", "currency", "expected_currency"], \
        {"mismatch": ["currency"]}


def _duplicate_rows(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    num = rng.randrange(1, 1000)
    source, duplicate_source = rng.sample(LEDGERS, 2)
    obj = {"id": f"ROW-{num}", "row_id": f"ROW-{num}", "source": source,
           "duplicate_source": duplicate_source}
    return obj, ["row_id"], ["row_id", "source", "duplicate_source"], \
        {"conflict": ["row_id"]}


def _empty_table(rng: random.Random) -> tuple[dict, list[str], list[str], dict]:
    k = rng.randrange(0, 4)
    obj = {"id": f"T-{rng.randrange(1, 1000)}",
           "rows": [{"n": i + 1} for i in range(k)]}
    return obj, ["rows"], ["rows"], {"rows": k, "cpao": "undefined"}


_STRUCTURED_BUILDERS = {
    "tax_gross": _tax_gross,
    "tax_missing": _tax_missing,
    "version_delta": _version_delta,
    "unit_convert": _unit_convert,
    "date_filter_tz": _date_filter_tz,
    "error_location": _error_location,
    "similar_ids": _similar_ids,
    "negative_amount": _negative_amount,
    "currency_mismatch": _currency_mismatch,
    "duplicate_rows": _duplicate_rows,
    "empty_table": _empty_table,
}


def _structured_task(rng: random.Random, index: int,
                     template: str) -> dict:
    obj, required, material, expected = _STRUCTURED_BUILDERS[template](rng)
    task_id = f"S{13 + index:03d}_{template}"
    return {
        "task_id": task_id,
        "cluster": "structured",
        "split": "calibration",  # placeholder; assigned after generation
        "kind": "structured",
        "objective": f"Compute the ground-truth values for {task_id}.",
        "object": obj,
        "history": [dict(h) for h in HISTORY],
        "required_fields": required,
        "required_material": material,
        "expected": expected,
        "control_op": None,
        "template": template,
    }


def generate_tasks() -> tuple[list[dict], dict]:
    """Build the full 6,805-task list. Returns (tasks, stats)."""
    rng = random.Random(SEED)
    frozen = json.loads(json.dumps(TASKS, ensure_ascii=False))
    seen = {_digest_key(t) for t in frozen}
    stats = {"rejected_duplicates": 0, "rejected": []}

    new_protocol: list[dict] = []
    for i in range(3873):
        op = PROTOCOL_OPS[i % len(PROTOCOL_OPS)]
        while True:
            task = _protocol_task(rng, i, op)
            key = _digest_key(task)
            if key not in seen:
                seen.add(key)
                break
            stats["rejected_duplicates"] += 1
            stats["rejected"].append(
                {"task_id": task["task_id"], "template": op,
                 "reason": "canonical digest collision with an existing task"})
        new_protocol.append(task)

    new_structured: list[dict] = []
    for i in range(2904):
        template = STRUCTURED_SLOTS[i % len(STRUCTURED_SLOTS)]
        while True:
            task = _structured_task(rng, i, template)
            key = _digest_key(task)
            if key not in seen:
                seen.add(key)
                break
            stats["rejected_duplicates"] += 1
            stats["rejected"].append(
                {"task_id": task["task_id"], "template": template,
                 "reason": "canonical digest collision with an existing task"})
        new_structured.append(task)

    # Exact split counts; labels shuffled with dedicated seeded RNGs so
    # the split is random, not correlated with template or task order.
    split_rng = random.Random(SEED + 101)
    labels = ["holdout"] * 968 + ["calibration"] * 2905
    split_rng.shuffle(labels)
    for task, split in zip(new_protocol, labels):
        task["split"] = split
    split_rng = random.Random(SEED + 102)
    labels = ["holdout"] * 968 + ["calibration"] * 1936
    split_rng.shuffle(labels)
    for task, split in zip(new_structured, labels):
        task["split"] = split

    tasks = frozen + new_protocol + new_structured
    for task in tasks:
        canonical(task)
    stats["total"] = len(tasks)
    stats["task_list_sha256"] = list_sha256(tasks)
    return tasks, stats


def main() -> int:
    tasks, stats = generate_tasks()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(tasks, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({"output": str(OUT), "tasks": len(tasks),
                      "seed": SEED,
                      "task_list_sha256": stats["task_list_sha256"],
                      "rejected_duplicates": stats["rejected_duplicates"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
