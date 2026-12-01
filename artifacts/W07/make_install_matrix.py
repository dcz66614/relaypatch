"""Generate artifacts/W07/install_matrix.json from a real run.

Builds the wheel, installs it into a fresh virtual environment with no
network access, and runs every documented command there. Windows is
recorded as NOT_RUN: no Windows machine is available in this
environment, and its commands are listed but never claimed as verified.
Run once from the handoff root:
    python3 artifacts/W07/make_install_matrix.py
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "relaypatch"
OUT = ROOT / "artifacts" / "W07" / "install_matrix.json"


def run(cmd: list[str], **kwargs) -> dict:
    proc = subprocess.run(cmd, capture_output=True, text=True, **kwargs)
    parsed_status = None
    try:
        parsed = json.loads(proc.stdout)
        if isinstance(parsed, dict):
            parsed_status = parsed.get("status")
    except ValueError:
        parsed = None
    return {"command": " ".join(cmd), "exit_code": proc.returncode,
            "parsed_status": parsed_status,
            "stdout_tail": proc.stdout[-1500:], "stderr_tail": proc.stderr[-500:]}


def main() -> int:
    matrix: dict = {"schema_version": "relaypatch.handoff/0.1",
                    "generated_by": "artifacts/W07/make_install_matrix.py",
                    "python": sys.version.split()[0],
                    "platform": platform.platform(),
                    "model_calls_performed": 0,
                    "note": "Windows entries are NOT_RUN, not guessed as compatible.",
                    "linux": {}, "windows": {}}
    with tempfile.TemporaryDirectory(prefix="relaypatch-install-") as tmp:
        tmp_path = Path(tmp)
        dist = PROJECT / "dist"
        # 1. Build the wheel (offline: local setuptools, no build isolation).
        build = run([sys.executable, "-m", "pip", "wheel", ".", "--no-deps",
                     "--no-build-isolation", "-w", "dist"], cwd=PROJECT)
        wheels = sorted(dist.glob("relaypatch-*.whl"))
        matrix["linux"]["wheel_build"] = build
        matrix["linux"]["wheel"] = ([{"name": w.name, "size_bytes": w.stat().st_size}
                                     for w in wheels] if wheels else [])
        if build["exit_code"] != 0 or not wheels:
            OUT.write_text(json.dumps(matrix, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
            print(json.dumps(matrix, ensure_ascii=False, indent=2))
            return 1
        wheel = wheels[-1]
        # 2. Fresh virtual environment, install from the wheel, no index.
        venv = tmp_path / "venv"
        matrix["linux"]["venv_create"] = run([sys.executable, "-m", "venv", str(venv)])
        venv_python = venv / "bin" / "python"
        venv_relaypatch = venv / "bin" / "relaypatch"
        matrix["linux"]["wheel_install"] = run(
            [str(venv_python), "-m", "pip", "install", "--no-index", str(wheel)])
        # 3. Every documented command, from the installed wheel.
        checks: dict = {}
        checks["help"] = run([str(venv_relaypatch), "--help"])
        checks["demo"] = run([str(venv_relaypatch), "demo"])
        checks["verify"] = run([str(venv_relaypatch), "verify"])
        db = tmp_path / "full.sqlite3"
        checks["demo_full"] = run([str(venv_relaypatch), "demo-full", "--db", str(db)])
        checks["verify_db"] = run([str(venv_relaypatch), "verify", "--db", str(db)])
        checks["module_demo_full"] = run(
            [str(venv_python), "-m", "relaypatch", "demo-full"])
        matrix["linux"]["commands"] = checks
        # 4. Packaged schema and examples are present in the install.
        share = venv / "share" / "relaypatch"
        matrix["linux"]["packaged_data"] = {
            "contracts": sorted(p.name for p in (share / "contracts").glob("*.json"))
            if (share / "contracts").is_dir() else [],
            "examples": sorted(p.name for p in (share / "examples").glob("*.json"))
            if (share / "examples").is_dir() else [],
            "location": str(share)}
        matrix["linux"]["package_import"] = run(
            [str(venv_python), "-c",
             "import relaypatch; print(relaypatch.__file__)"])
        # 5. Windows: not available here; list the commands, verify none.
        matrix["windows"] = {
            "status": "NOT_RUN",
            "reason": "No Windows machine is available in this environment.",
            "commands_would_be": [
                "py -m venv %TEMP%\\relaypatch-venv",
                "%TEMP%\\relaypatch-venv\\Scripts\\pip install --no-index dist\\relaypatch-*.whl",
                "%TEMP%\\relaypatch-venv\\Scripts\\relaypatch --help",
                "%TEMP%\\relaypatch-venv\\Scripts\\relaypatch demo",
                "%TEMP%\\relaypatch-venv\\Scripts\\relaypatch verify",
                "%TEMP%\\relaypatch-venv\\Scripts\\relaypatch demo-full",
            ]}
        OUT.write_text(json.dumps(matrix, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
        print(json.dumps(matrix, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
