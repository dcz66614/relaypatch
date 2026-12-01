#!/usr/bin/env python3
"""Build the live3 dataset: carry the live2 openai records into live3.

Reads artifacts/W12/results/live2_runs.jsonl, takes every record whose
provider is "openai" (48,876 at the 2026-11-28 ~16:15 GMT stop), and
writes it to artifacts/W12/results/live3_runs.jsonl with one field
added: provenance.carried_from == "live2" (plus the source experiment
id and the carry timestamp). The record's own experiment_id stays
"RP-W12-20261128-live2" — the call was made under live2; the
provenance field is what says the record was carried into live3.
The live3 dataset is self-contained: the live3 runner resumes from
it and the live3 verdict aggregates from it.

The deepseek records are NOT carried (live2's 41,990 deepseek records
were official-API calls; live3's deepseek arm is a different serving
path and re-runs all 122,490 jobs fresh). They stay in live2's
partial-sample record.

Verifies after writing: the carried count, key uniqueness, all-openai,
every record carries provenance, and every carried record is
byte-identical to its live2 original except the added provenance
field. Run once from the handoff root:
    relaypatch/.venv-probe/bin/python artifacts/W12/make_live3_dataset.py
"""
from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "artifacts" / "W12" / "results" / "live2_runs.jsonl"
OUT = ROOT / "artifacts" / "W12" / "results" / "live3_runs.jsonl"
SOURCE_EXPERIMENT = "RP-W12-20261128-live2"


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    carried_at = _utc_now()
    carried: list[dict] = []
    originals: dict[str, dict] = {}
    n_deepseek = 0
    for line in SRC.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        if record.get("provider") == "deepseek":
            n_deepseek += 1
            continue
        assert record.get("provider") == "openai", record.get("provider")
        assert record.get("experiment_id") == SOURCE_EXPERIMENT
        originals[record["key"]] = record
        carried.append(record)
    print(f"live2 openai records: {len(carried)}; "
          f"live2 deepseek records left behind: {n_deepseek}")
    assert len(carried) == 48876, len(carried)
    assert n_deepseek == 41990, n_deepseek
    assert len(originals) == len(carried), "duplicate openai keys in live2"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as target:
        for record in carried:
            copied = dict(record)
            copied["provenance"] = {
                "carried_from": "live2",
                "experiment_id": SOURCE_EXPERIMENT,
                "carried_at_utc": carried_at,
            }
            target.write(json.dumps(copied, ensure_ascii=False) + "\n")
    # -- verify the written file -----------------------------------------
    seen: set[str] = set()
    n = 0
    for line in OUT.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        n += 1
        assert record.get("provider") == "openai"
        assert record.get("provenance", {}).get("carried_from") == "live2"
        assert record["provenance"]["experiment_id"] == SOURCE_EXPERIMENT
        assert record["key"] not in seen, "duplicate key in live3 dataset"
        seen.add(record["key"])
        original = originals[record["key"]]
        stripped = {k: v for k, v in record.items() if k != "provenance"}
        assert stripped == original, f"record changed beyond provenance: {record['key']}"
    assert n == 48876, n
    assert seen == set(originals), "key set differs from live2 openai keys"
    print(f"wrote {OUT}: {n} records, all openai, all with provenance, "
          f"keys unique, byte-identical to live2 except provenance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
