"""Validate the portable work plan without network or provider calls."""
from __future__ import annotations
import argparse
import hashlib
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATES = {"READY", "RUNNING", "VERIFYING", "DONE", "WAITING_DEPENDENCY", "BLOCKED_EXTERNAL", "STOPPED_WITH_EVIDENCE"}

def validate() -> dict:
    errors = []
    plan = json.loads((ROOT / "tasks/work_packages.json").read_text(encoding="utf-8"))
    progress = json.loads((ROOT / "tasks/progress.json").read_text(encoding="utf-8"))
    config = json.loads((ROOT / "tasks/config.example.json").read_text(encoding="utf-8"))
    tasks = plan.get("tasks", [])
    ids = [task.get("id") for task in tasks]
    expected = [f"W{index:02d}" for index in range(28)]
    if len(ids) != 28 or set(ids) != set(expected):
        errors.append("Expected exactly W00-W27 once each")
    required = {"id", "owner_role", "inputs", "outputs", "acceptance", "dependencies", "phase", "resources"}
    by_id = {task.get("id"): task for task in tasks}
    for task in tasks:
        ident = task.get("id")
        if not required <= set(task):
            errors.append(f"{ident}: missing required fields")
        if task.get("owner_role") not in plan.get("roles", []):
            errors.append(f"{ident}: unknown owner role")
        for field in ("inputs", "outputs", "acceptance"):
            if not isinstance(task.get(field), list) or not task[field]:
                errors.append(f"{ident}: empty or invalid {field}")
        dependencies = task.get("dependencies", [])
        if not isinstance(dependencies, list) or len(set(dependencies)) != len(dependencies):
            errors.append(f"{ident}: invalid dependency list")
            continue
        if ident in dependencies or any(dep not in by_id for dep in dependencies):
            errors.append(f"{ident}: missing/self dependency")
        if not isinstance(task.get("resources"), dict):
            errors.append(f"{ident}: invalid resources")
    pending = {ident: set(task.get("dependencies", [])) for ident, task in by_id.items()}
    order = []
    while pending:
        ready = sorted(ident for ident, deps in pending.items() if not deps)
        if not ready:
            errors.append("Dependency graph contains a cycle or unresolved reference")
            break
        for ident in ready:
            order.append(ident)
            del pending[ident]
        for deps in pending.values():
            deps.difference_update(ready)
    import re
    in_plan = set(re.findall(r"^### (W\d{2})\b", (ROOT / "02_EXECUTION_PLAN.md").read_text(encoding="utf-8"), re.MULTILINE))
    if in_plan != set(expected):
        errors.append("Execution-plan headings do not match W00-W27")
    statuses = progress.get("tasks", {})
    if set(statuses) != set(expected):
        errors.append("Progress task IDs differ from plan")
    for ident, row in statuses.items():
        if row.get("status") not in STATES:
            errors.append(f"{ident}: unknown state")
        if row.get("status") in {"READY", "RUNNING", "VERIFYING", "DONE"}:
            for dep in by_id.get(ident, {}).get("dependencies", []):
                if statuses.get(dep, {}).get("status") != "DONE":
                    errors.append(f"{ident}: active/completed before dependency {dep}")
    if progress.get("handoff_initial_state"):
        for ident in expected:
            wanted = "READY" if ident == "W00" else "WAITING_DEPENDENCY"
            if statuses.get(ident, {}).get("status") != wanted:
                errors.append(f"{ident}: invalid initial status")
    try:
        if Decimal(str(config["live_provider_budget_usd"])) != 0 or config["gpu_budget_hours"] != 0:
            errors.append("Example budgets must remain zero")
    except (KeyError, InvalidOperation):
        errors.append("Invalid example budget")
    for key in ("publish_external", "send_messages_external", "telemetry_enabled"):
        if config.get(key) is not False:
            errors.append(f"Example {key} must be false")
    limits = config.get("runtime_limits", {})
    if limits.get("trusted_root_assignment") != "host_only" or limits.get("new_task_or_handoff_id_resets_budget") is not False:
        errors.append("Trusted root/lineage budget policy missing")
    if config.get("evaluation", {}).get("mock_can_satisfy_live_gate") is not False:
        errors.append("Mock/live evidence boundary missing")
    for path, expected_hash in progress.get("frozen_reference_sha256", {}).items():
        target = ROOT / path
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != expected_hash:
            errors.append(f"Frozen reference changed; review and update binding deliberately: {path}")
    return {"status": "PASS" if not errors else "FAIL", "scope": "task IDs, required fields, dependency DAG, initial state, defaults and frozen references",
            "work_package_count": len(tasks), "topological_order": order,
            "initial_ready": [ident for ident, row in statuses.items() if row.get("status") == "READY"], "errors": errors}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()
    try:
        result = validate()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result = {"status": "FAIL", "errors": [str(exc)]}
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        target = Path(args.output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if result["status"] == "PASS" else 2

if __name__ == "__main__":
    raise SystemExit(main())

