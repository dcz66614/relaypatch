"""Generate artifacts/W04/lineage_budget_trace.json from a real run.

Every figure is measured from the run itself: budget counts, versions,
event counts and outcomes. No token count, no cost conversion, no model
call. Run once from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W04/make_lineage_trace.py
"""
from __future__ import annotations

import json
import os
import platform
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from relaypatch import RelayError, Runtime, Store  # noqa: E402
from relaypatch.control import (  # noqa: E402
    apply_idempotent,
    claim_root_repair,
    control_counts,
    record_attempt,
    register_root,
    root_budget,
)
from relaypatch.demo import envelope  # noqa: E402

OUT = ROOT / "artifacts" / "W04" / "lineage_budget_trace.json"
SOURCE = {"limit_cents": 30000, "status": "approved"}
EMPTY_DIGEST = "sha256:44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"


def make_handoff(store: Store, runtime: Runtime, task: str, handoff: str) -> dict:
    ref = store.put("demo", task, dict(SOURCE))
    epoch = store.new_epoch("demo", task, "reviewer")
    env = envelope(ref, epoch, handoff=handoff)
    env = dict(env, task=task, idempotency_key="offer-" + handoff)
    runtime.offer(env)
    runtime.accept("demo", task, handoff)
    return {"ref": ref, "epoch": epoch, "task": task, "handoff": handoff}


def make_ready(store: Store, runtime: Runtime, made: dict) -> dict:
    delivery = store.materialize("demo", made["task"], "reviewer", made["epoch"],
                                 "request-1", made["ref"], ["limit_cents", "status"])
    return runtime.ready("demo", made["task"], made["handoff"], delivery["receipt_digest"])


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "lineage.db")
        store = Store(path)
        runtime = Runtime(store)
        register_root(store, "demo", "root-1", "lineage-1", intent_limit=2, repair_limit=1)
        register_root(store, "demo", "root-2", "lineage-2", intent_limit=2, repair_limit=1)
        trace: dict = {"schema_version": "relaypatch.handoff/0.1",
                       "generated_by": "artifacts/W04/make_lineage_trace.py",
                       "python": sys.version.split()[0],
                       "platform": platform.platform(),
                       "model_calls_performed": 0,
                       "note": "All counts are measured from this run. No token or cost conversion is derived from them.",
                       "steps": []}
        # 100 identical ACKs: one event, no intent.
        made_a = make_handoff(store, runtime, "task-a", "handoff-a")
        digests = {runtime.record_control("demo", "task-a", "handoff-a", "ack", 0,
                                          {"message_id": "m-1"})["event_digest"]
                   for _ in range(100)}
        trace["steps"].append({"name": "hundred_identical_acks",
                              "distinct_event_digests": len(digests),
                              "events_for_handoff": len(runtime.events("demo", "task-a", "handoff-a")),
                              "task_budget_used": runtime.budget("demo", "task-a")["used"]})
        # Two sub-tasks share one root budget; a third is refused.
        runtime.bind_root("demo", "task-a", "handoff-a", "root-1", "lineage-1")
        make_ready(store, runtime, made_a)
        made_b = make_handoff(store, runtime, "task-b", "handoff-b")
        runtime.bind_root("demo", "task-b", "handoff-b", "root-1", "lineage-1")
        make_ready(store, runtime, made_b)
        made_c = make_handoff(store, runtime, "task-c", "handoff-c")
        runtime.bind_root("demo", "task-c", "handoff-c", "root-1", "lineage-1")
        try:
            make_ready(store, runtime, made_c)
            ready_c = "applied"
        except RelayError as exc:
            ready_c = str(exc)
        trace["steps"].append({"name": "root_budget_shared_across_subtasks",
                              "root_used_after_two_readys": root_budget(store, "demo", "root-1")["used"],
                              "third_ready_outcome": ready_c,
                              "task_c_budget_used_after_refusal":
                                  runtime.budget("demo", "task-c")["used"],
                              "task_c_state_after_refusal":
                                  runtime.status("demo", "task-c", "handoff-c")["state"]})
        # Repair budget: one repair, then refusal.
        repair_first = claim_root_repair(store, "demo", "root-1")
        try:
            claim_root_repair(store, "demo", "root-1")
            repair_second = "applied"
        except RelayError as exc:
            repair_second = str(exc)
        trace["steps"].append({"name": "root_repair_budget",
                              "first_repair_repairs_used": repair_first,
                              "second_repair_outcome": repair_second})
        # No-progress: third identical attempt blocks; a fourth stays blocked
        # on the same single record; an independent root is unaffected.
        attempts = [record_attempt(store, "demo", "root-1", "producer", "reviewer",
                                   EMPTY_DIGEST, EMPTY_DIGEST)
                    for _ in range(4)]
        independent = record_attempt(store, "demo", "root-2", "producer", "reviewer",
                                     EMPTY_DIGEST, EMPTY_DIGEST)
        trace["steps"].append({"name": "no_progress_blocking",
                              "attempt_outcomes": [a["blocked"] for a in attempts],
                              "streaks": [a["streak"] for a in attempts],
                              "block_records": control_counts(store)["blocks"],
                              "independent_root_blocked": independent["blocked"]})
        # Idempotency: same key, same payload runs once.
        calls: list[int] = []
        first = apply_idempotent(store, "demo", "task-a", "key-1", {"job": "a"},
                                 lambda: calls.append(1) or {"result": 42})
        second = apply_idempotent(store, "demo", "task-a", "key-1", {"job": "a"},
                                  lambda: calls.append(1) or {"result": 42})
        try:
            apply_idempotent(store, "demo", "task-a", "key-1", {"job": "b"},
                             lambda: {"result": 2})
            conflict = "applied"
        except RelayError as exc:
            conflict = str(exc)
        trace["steps"].append({"name": "idempotency_key",
                              "same_payload_same_result": first == second,
                              "work_runs": len(calls),
                              "different_payload_outcome": conflict})
        trace["control_counts"] = control_counts(store)
        # Restart: the root budget survives reopening the database.
        used_before = root_budget(store, "demo", "root-1")["used"]
        store.close()
        reopened = Store(path)
        try:
            used_after = root_budget(reopened, "demo", "root-1")["used"]
            audit = Runtime(reopened).audit()
        finally:
            reopened.close()
        trace["steps"].append({"name": "restart_persistence",
                              "root_used_before_restart": used_before,
                              "root_used_after_restart": used_after,
                              "audit_root_budgets": audit["root_budgets"],
                              "audit_events": audit["events"]})
        OUT.write_text(json.dumps(trace, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(trace, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
