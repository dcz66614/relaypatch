"""Generate artifacts/W10/coverage_cases.json.

Runs compile_handoff over one fixture case per W10 acceptance item and
records the measured result (items kept, unmet with reasons, bytes).
Nothing here calls a model; model_calls_performed is 0 in every case.
Run once from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W10/make_coverage_cases.py
"""
from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from relaypatch.canonical import canonical, digest, exact_projection_contract  # noqa: E402
from relaypatch.compiler import compile_handoff  # noqa: E402

OUT = ROOT / "artifacts" / "W10" / "coverage_cases.json"

CODE = ("def deploy(env):\n"
        "    check(env)\n"
        "    push(env)\n"
        "    verify(env)\n"
        "    done(env)\n")


def contract(**overrides):
    made = exact_projection_contract(
        "deploy", "Deploy the release to staging.",
        ["release_notes", "code", "deadline_note"],
        budget_amount="0.20", currency="USD",
        deadline="2026-11-25T12:00:00Z")
    made["required_facts"] = ["The release tag is v1.2.3.",
                              "Rollback takes under 5 minutes."]
    made["invariants"] = ["Do NOT deploy to production.",
                          "Never skip the verify step."]
    made["allowed_operations"] = ["deploy", "verify"]
    made.update(overrides)
    return made


def ref_for(obj):
    return {"schema_version": "relaypatch.handoff/0.1",
            "digest": digest(obj), "logical_version": 0,
            "media_type": "application/json",
            "size_bytes": len(canonical(obj))}


def entry(obj, fragments=None):
    made = {"object": obj, "source": "store:demo/deploy:artifact",
            "digest": digest(obj)}
    if fragments is not None:
        made["fragments"] = fragments
    return made


def summarize(name, compiled):
    return {"case": name,
            "items": len(compiled["items"]),
            "item_kinds": sorted({i["kind"] for i in compiled["items"]}),
            "unmet": [{"kind": u["kind"], "field": u["field"],
                       "reason": u["reason"]} for u in compiled["unmet"]],
            "bytes": compiled["bytes"],
            "budget_bytes": compiled["budget_bytes"],
            "retained": {k: v["present"] for k, v in compiled["retained"].items()},
            "model_calls_performed": compiled["model_calls_performed"]}


def main() -> int:
    artifact = {"release_notes": "v1.2.3 fixes the login bug.",
                "code": CODE,
                "deadline_note": "Freeze ends 2026-11-25T18:00:00+08:00."}
    ref = ref_for(artifact)
    base = contract(artifact_requirements=[ref])
    available = {ref["digest"]: entry(artifact)}
    cases = []

    cases.append(summarize(
        "happy_path",
        compile_handoff(base, available, {"budget_bytes": 100_000})))

    cases.append(summarize(
        "negation_currency_timezone",
        compile_handoff(base, available, {"budget_bytes": 100_000})))

    drifted = CODE.replace("    push(env)\n", "    push(env, force=True)\n")
    drift_artifact = {"code": drifted}
    drift_ref = ref_for(drift_artifact)
    cases.append(summarize(
        "code_line_drift",
        compile_handoff(
            contract(artifact_requirements=[drift_ref]),
            {drift_ref["digest"]: entry(
                drift_artifact,
                fragments=[{"field": "code", "line_start": 3, "line_end": 3,
                            "text": "    push(env)"}])},
            {"fields": {drift_ref["digest"]: ["code"]}})))

    cases.append(summarize(
        "deleted_field",
        compile_handoff(
            contract(artifact_requirements=[ref]),
            available,
            {"fields": {ref["digest"]: ["release_notes", "deleted_field"]}})))

    long_artifact = {"long_quote": "x" * 9000}
    long_ref = ref_for(long_artifact)
    cases.append(summarize(
        "long_quote_unmet",
        compile_handoff(
            contract(artifact_requirements=[long_ref]),
            {long_ref["digest"]: entry(long_artifact)},
            {"fields": {long_ref["digest"]: ["long_quote"]}})))
    cases.append(summarize(
        "long_quote_truncated_opt_in",
        compile_handoff(
            contract(artifact_requirements=[long_ref]),
            {long_ref["digest"]: entry(long_artifact)},
            {"fields": {long_ref["digest"]: ["long_quote"]},
             "allow_truncation": True})))

    cases.append(summarize(
        "over_budget",
        compile_handoff(base, available, {"budget_bytes": 0})))

    try:
        compile_handoff(base, available, {"summarize": True})
        summarize_refused = False
    except Exception as exc:  # noqa: BLE001 - the case records the refusal
        summarize_refused = type(exc).__name__ == "RelayError"
    cases.append({"case": "summarize_refused",
                  "refused": summarize_refused,
                  "model_calls_performed": 0})

    result = {"schema_version": "relaypatch.handoff/0.1",
              "generated_by": "artifacts/W10/make_coverage_cases.py",
              "checked_on": "2026-11-25",
              "python": sys.version.split()[0],
              "platform": platform.platform(),
              "model_calls_performed": 0,
              "note": ("One measured case per W10 acceptance item. "
                       "Over-budget and over-long material is reported in "
                       "unmet, never silently truncated; the opt-in "
                       "truncation case is marked on the item. Language "
                       "compression is refused, not performed."),
              "cases": cases}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
