"""Verify the declared files of an unmodified handoff; new run outputs are ignored."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import re

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    manifest = ROOT / "MANIFEST.sha256"
    errors: list[str] = []
    seen: set[str] = set()
    if not manifest.is_file():
        print(json.dumps({"status": "FAIL", "reason": "MANIFEST.sha256 missing"}))
        return 2
    for number, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if match is None:
            errors.append(f"line {number}: invalid manifest entry")
            continue
        digest, relative = match.groups()
        parts = PurePosixPath(relative)
        if (parts.is_absolute() or ".." in parts.parts or "\\" in relative
                or str(parts) != relative or relative in seen
                or relative == "MANIFEST.sha256"):
            errors.append(f"line {number}: invalid or duplicate relative path")
            continue
        seen.add(relative)
        path = ROOT / relative
        if not path.is_file() or path.is_symlink() or ROOT not in path.resolve().parents:
            errors.append(f"missing or unsafe file: {relative}")
            continue
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            errors.append(f"hash mismatch: {relative}")
    if not seen:
        errors.append("empty manifest")
    print(json.dumps({"status": "FAIL" if errors else "PASS", "files_checked": len(seen),
                      "scope": "declared delivery files; not a digital signature", "errors": errors},
                     ensure_ascii=False, indent=2))
    return 2 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
