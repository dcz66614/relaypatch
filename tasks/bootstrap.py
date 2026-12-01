"""One real, offline takeover command. It never marks work packages DONE."""
from __future__ import annotations
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]

def main() -> int:
    if sys.version_info < (3, 11):
        print(json.dumps({"status": "ERROR", "reason": "Python 3.11+ required"}))
        return 2
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    output = ROOT / "artifacts/bootstrap" / run_id
    output.mkdir(parents=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "relaypatch")
    commands = [
        ("plan", [sys.executable, str(ROOT / "tasks/validate_plan.py")], ROOT),
        ("core_tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], ROOT / "relaypatch"),
        ("demo", [sys.executable, "-m", "relaypatch", "demo"], ROOT / "relaypatch"),
        ("verify", [sys.executable, "-m", "relaypatch", "verify"], ROOT / "relaypatch"),
        ("independent_contracts", [sys.executable, str(ROOT / "reviews/evidence/check_contracts.py")], ROOT),
    ]
    if (ROOT / "MANIFEST.sha256").is_file():
        commands.insert(0, ("bundle_manifest", [sys.executable, str(ROOT / "tools/verify_bundle.py")], ROOT))
    records = []
    for label, command, cwd in commands:
        print(f"[bootstrap] {label}", flush=True)
        try:
            result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
            code, stdout, stderr = result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired as exc:
            code = 124
            stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            stderr += "\nBootstrap timeout after 120 seconds."
        (output / f"{label}.stdout").write_text(stdout, encoding="utf-8")
        (output / f"{label}.stderr").write_text(stderr, encoding="utf-8")
        records.append({"label": label, "command": command, "cwd": str(cwd.relative_to(ROOT)) or ".",
                        "exit_code": code, "stdout": str((output / f"{label}.stdout").relative_to(ROOT)),
                        "stderr": str((output / f"{label}.stderr").relative_to(ROOT))})
        if code:
            break
    source_files = sorted((ROOT / "relaypatch/relaypatch").glob("*.py"))
    source_files += sorted((ROOT / "relaypatch/tests").glob("*.py"))
    package_manifests = [str(path.relative_to(ROOT)) for name in ("MANIFEST.sha256", "MANIFEST.json", "SHA256SUMS") if (path := ROOT / name).is_file()]
    manifest = {
        "run_id": run_id, "status": "PASS" if len(records) == len(commands) and all(row["exit_code"] == 0 for row in records) else "FAIL",
        "scope": "offline bootstrap checks only; no automatic work-package completion",
        "python": sys.version, "platform": platform.platform(), "commands": records,
        "source_sha256": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in source_files},
        "bundle_manifest": {"status": "VERIFIED" if any(row["label"] == "bundle_manifest" and row["exit_code"] == 0 for row in records) else ("FAILED" if package_manifests else "PENDING_PACKAGING"),
                            "paths": package_manifests, "note": "Whole-package verification checks declared delivery files; it is not a digital signature. New run outputs are not part of the delivery manifest."},
        "work_package_status_changed": False, "provider_calls": 0, "gpu_experiments": 0, "external_publication": False,
    }
    serialized = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    (output / "manifest.json").write_text(serialized, encoding="utf-8")
    (ROOT / "artifacts/bootstrap/manifest.json").write_text(serialized, encoding="utf-8")
    print(json.dumps({"status": manifest["status"], "manifest": "artifacts/bootstrap/manifest.json",
                      "run_directory": str(output.relative_to(ROOT)), "package_manifest": manifest["bundle_manifest"]["status"],
                      "next": "Read logs and implementation gaps; only then evaluate W00. No task was marked DONE."}, ensure_ascii=False, indent=2))
    return 0 if manifest["status"] == "PASS" else 2

if __name__ == "__main__":
    raise SystemExit(main())

