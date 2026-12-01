"""Fill expected_canonical / expected_digest in contracts/test_vectors.json.

Standard library only, deliberately independent of relaypatch code: the
canonical bytes are computed from the documented restricted-JSON rules
(json.dumps with sort_keys, ensure_ascii=False, separators (',', ':')),
so an independent implementation can recompute the same values from the
inputs. Run once from the handoff root:
    python artifacts/W01/fill_vectors.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VECTORS = ROOT / "relaypatch" / "contracts" / "test_vectors.json"


def canonical_bytes(value) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def main() -> int:
    data = json.loads(VECTORS.read_text(encoding="utf-8"))
    filled = 0
    for vector in data["vectors"]:
        kind = vector["kind"]
        if kind in ("canonical", "record-ok"):
            raw = canonical_bytes(vector["input"])
            vector["expected_canonical"] = raw.decode("utf-8")
            vector["expected_digest"] = "sha256:" + hashlib.sha256(raw).hexdigest()
            filled += 1
        elif kind == "decode-error":
            assert isinstance(vector["raw"], str) and vector["raw"], vector["id"]
            if vector["id"] == "deep-nesting-reject":
                assert vector["raw"].count("[") == 33, vector["raw"].count("[")
                assert vector["raw"].count("]") == 33, vector["raw"].count("]")
    VECTORS.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"filled {filled} vectors in {VECTORS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
