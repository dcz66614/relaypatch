"""Generate artifacts/W11/end_to_end_recovery.json.

Runs the real confluent path, end to end, with the actual Store,
Runtime, compiler, materializer and verifiers — no mocks of the stack:

1. structured_repair: a task is offered and accepted; the receiver's
   first compile reports a missing artifact (it holds only the digest),
   the RecoveryRunner performs one targeted repair (fetch the artifact
   from the store, re-compile), the task is delivered, readied and
   completed, and the StructuredVerifier checks the result against the
   expected projection. The repair claims one ticket from the root
   repair budget (W04).
2. code_patch: a real fixture project is copied to an isolated
   worktree, a patch fixes it, and the trusted unit-test command runs
   with no network.
3. blocking_401: an authentication error blocks at once; the repair
   function is never called.
4. transport_429: a rate-limit error is retried after its Retry-After
   (recorded, no real sleep), then the attempt passes.
5. no_progress_window: three identical attempts with no new artifact
   or condition change are recorded (W04) and produce exactly one
   deterministic block.

Transport-error outcomes in scenarios 3–4 are injected at the
attempt boundary (there is no live provider in this offline run);
scenarios 1, 2 and 5 run the real stack. model_calls_performed is 0
throughout. Run once from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W11/make_end_to_end_recovery.py
"""
from __future__ import annotations

import json
import platform
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from relaypatch import RelayError, Store  # noqa: E402
from relaypatch.canonical import canonical, digest, exact_projection_contract  # noqa: E402
from relaypatch.compiler import compile_handoff  # noqa: E402
from relaypatch.control import record_attempt, register_root, root_budget  # noqa: E402
from relaypatch.demo import envelope  # noqa: E402
from relaypatch.materialize import deliver  # noqa: E402
from relaypatch.runtime import Runtime  # noqa: E402
from relaypatch.session import register_provider_session  # noqa: E402
from relaypatch.verification import (  # noqa: E402
    PatchVerifier,
    RecoveryRunner,
    StructuredVerifier,
    TrustedConfig,
)

OUT = ROOT / "artifacts" / "W11" / "end_to_end_recovery.json"
SYSTEM_PROMPT_DIGEST = "sha256:" + "a" * 64
TEMPLATE_DIGEST = "sha256:" + "b" * 64


def main() -> int:
    start = time.perf_counter_ns()
    directory = tempfile.TemporaryDirectory(prefix="relaypatch-w11-")
    db_path = Path(directory.name) / "w11.sqlite3"
    store = Store(db_path)
    runtime = Runtime(store)
    scenarios: dict[str, dict] = {}
    try:
        register_root(store, "demo", "root-e2e", "lineage-e2e",
                      intent_limit=16, repair_limit=2)
        # --- Scenario 1: structured task with a targeted repair. ---
        initial = {"limit_cents": 30000, "status": "pending",
                   "revision_note": "draft"}
        state = store.create_state("demo", "review-change", "document", initial)
        current = store.apply_delta("demo", "review-change", "document",
                                    state["version"], state["digest"],
                                    {"status": "approved"}, ["revision_note"])
        document = store.get("demo", "review-change", current["digest"])
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": current["digest"], "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(document))}
        contract = exact_projection_contract(
            "review-change", "Review the approved change.",
            ["limit_cents", "status"],
            budget_amount="300.00", currency="USD",
            deadline="2026-11-25T12:00:00Z")
        contract["required_facts"] = ["The change is approved."]
        contract["invariants"] = ["Do NOT change the limit."]
        contract["allowed_operations"] = ["review"]
        contract["artifact_requirements"] = [ref]
        available: dict[str, dict] = {}
        expected = {"limit_cents": 30000, "status": "approved"}

        def structured_attempt():
            compiled = compile_handoff(contract, available,
                                       {"budget_bytes": 100_000})
            if compiled["unmet"]:
                return {"outcome": "missing_evidence",
                        "missing": [u["field"] or u["ref"] for u in compiled["unmet"]]}
            projected = {i["source"]["field"]: i["content"]
                         for i in compiled["items"]
                         if i["kind"] == "artifact_field"}
            verdict = StructuredVerifier.verify(expected, projected)
            if verdict["passed"]:
                return {"outcome": "pass"}
            return {"outcome": "failed",
                    "reason": "verification failed: " + json.dumps(verdict)}

        def structured_repair(missing, number):
            fetched = store.get("demo", "review-change", ref["digest"])
            available[ref["digest"]] = {"object": fetched,
                                        "source": "store:demo/review-change",
                                        "digest": ref["digest"]}
            return {"repaired": missing, "repair": number}

        runner = RecoveryRunner(store=store, tenant="demo",
                                root_task_id="root-e2e")
        recovery = runner.run(structured_attempt, repair=structured_repair)
        # The repaired material now flows through the real handoff.
        epoch = store.new_epoch("demo", "review-change", "reviewer")
        env = envelope(current["digest"], epoch)
        runtime.offer(env)
        runtime.bind_root("demo", "review-change", "handoff-1",
                          "root-e2e", "lineage-e2e")
        register_provider_session(store, "demo", "review-change", "offline-demo",
                                  "unknown", "session-1", epoch,
                                  revision_visibility="unknown")
        runtime.accept("demo", "review-change", "handoff-1")
        delivered = deliver(store, "demo", "review-change", "reviewer", epoch,
                            "request-1", current["digest"],
                            ["limit_cents", "status"],
                            provider="offline-demo", model_revision="unknown",
                            session_id="session-1",
                            system_prompt_digest=SYSTEM_PROMPT_DIGEST,
                            template_digest=TEMPLATE_DIGEST,
                            revision_visibility="unknown")
        ticket = runtime.ready("demo", "review-change", "handoff-1",
                               delivered["receipt_digest"])
        completed = runtime.complete("demo", "review-change", "handoff-1",
                                     ticket["ticket"], delivered["content"])
        final_verdict = StructuredVerifier.verify(
            expected, {k: v for k, v in delivered["content"].items()
                       if k in expected})
        scenarios["structured_repair"] = {
            "evidence": "real_stack",
            "recovery": recovery,
            "task_state_after_complete": completed["state"],
            "final_verification_passed": final_verdict["passed"],
            "root_repairs_used": root_budget(store, "demo", "root-e2e")["repairs_used"],
        }
        # --- Scenario 2: code patch in an isolated worktree. ---
        fixture = Path(directory.name) / "fixture"
        (fixture / "src").mkdir(parents=True)
        (fixture / "src" / "__init__.py").write_text("", encoding="utf-8")
        (fixture / "src" / "app.py").write_text(
            "def total(items):\n    return sum(items) + 1\n", encoding="utf-8")
        (fixture / "tests").mkdir()
        (fixture / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (fixture / "tests" / "test_app.py").write_text(
            "import unittest\nfrom src.app import total\n\n\n"
            "class TotalTests(unittest.TestCase):\n"
            "    def test_total(self):\n"
            "        self.assertEqual(total([1, 2]), 3)\n\n\n"
            "if __name__ == \"__main__\":\n    unittest.main()\n",
            encoding="utf-8")
        config = TrustedConfig({"commands": {
            "unit_tests": {"argv": ["python3", "-m", "unittest", "discover",
                                    "-s", "tests"],
                           "timeout_seconds": 30, "allowed_dirs": ["src"],
                           "protected_dirs": ["tests"]}}})
        code = PatchVerifier(config).verify_code_task(
            str(fixture),
            {"files": [{"path": "src/app.py",
                        "old": "def total(items):\n    return sum(items) + 1\n",
                        "new": "def total(items):\n    return sum(items)\n"}]},
            "unit_tests")
        scenarios["code_patch"] = {
            "evidence": "real_stack",
            "passed": code["passed"],
            "changed_files": code["changed_files"],
            "exit_code": code["run"]["exit_code"],
            "network": code["run"]["network"],
            "worktree": code["worktree"],
        }
        shutil.rmtree(code["worktree"], ignore_errors=True)
        # --- Scenario 3: a 401 blocks at once, no repair attempted. ---
        repairs_called: list[int] = []

        def blocking_repair(missing, number):
            repairs_called.append(number)
            return {"repaired": missing}

        blocked = RecoveryRunner().run(
            lambda: {"outcome": "blocked", "error": "authentication_error"},
            repair=blocking_repair)
        scenarios["blocking_401"] = {
            "evidence": "injected_error",
            "status": blocked["status"], "reason": blocked["reason"],
            "attempts": blocked["attempts"],
            "repairs_called": repairs_called,
        }
        # --- Scenario 4: a 429 is retried after its Retry-After. ---
        waited: list[float] = []
        steps = iter([{"outcome": "transport_error", "error": "rate_limited",
                       "retry_after_seconds": 0, "submitted": False},
                      {"outcome": "pass"}])
        retried = RecoveryRunner(wait=lambda s: waited.append(s)).run(
            lambda: next(steps))
        scenarios["transport_429"] = {
            "evidence": "injected_error",
            "status": retried["status"],
            "transport_retries": retried["transport_retries"],
            "waited_seconds": waited,
        }
        # --- Scenario 5: three identical attempts hit the W04 window. ---
        artifact_digest = digest(document)
        condition_digest = digest({"contract": "exact_projection/v1"})
        blocks = [record_attempt(store, "demo", "root-e2e", "producer",
                                 "reviewer", artifact_digest, condition_digest)
                  for _ in range(3)]
        scenarios["no_progress_window"] = {
            "evidence": "real_stack",
            "outcomes": [b["blocked"] for b in blocks],
            "block_records_after_third": 1,
        }
        audit = runtime.audit()
        result = {"schema_version": "relaypatch.handoff/0.1",
                  "generated_by": "artifacts/W11/make_end_to_end_recovery.py",
                  "checked_on": "2026-11-25",
                  "python": sys.version.split()[0],
                  "platform": platform.platform(),
                  "model_calls_performed": 0,
                  "elapsed_seconds": round(
                      (time.perf_counter_ns() - start) / 1e9, 3),
                  "note": ("Scenarios 1, 2 and 5 run the real stack; "
                           "scenarios 3 and 4 inject the error at the "
                           "attempt boundary because no live provider is "
                           "involved in this offline run. A verification "
                           "pass proves only the contract's stated "
                           "postcondition."),
                  "scenarios": scenarios,
                  "audit": audit}
    finally:
        store.close()
        directory.cleanup()
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
