"""W04: control events, idempotency, root budgets and no-progress blocking.

Every test is deterministic and offline: fixed values, no network, no
model calls, no GPU. Concurrency is tested with two real SQLite
connections on one file; the winner may vary, but exactly one claim must
win and the loser must fail closed.
"""
from __future__ import annotations

import os
import tempfile
import threading
import unittest

from relaypatch import RelayError, Runtime, Store, digest
from relaypatch.control import (
    NO_PROGRESS_WINDOW,
    apply_idempotent,
    bind_handoff_root,
    claim_root_intent,
    claim_root_repair,
    control_counts,
    control_event,
    handoff_root,
    record_attempt,
    register_root,
    root_budget,
)
SOURCE = {"limit_cents": 30000, "status": "approved"}
EMPTY_DIGEST = "sha256:44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"


def make_envelope(ref: str, epoch: str, handoff: str, task: str,
                  request: str = "request-1") -> dict:
    return {"protocol": "relaypatch/0", "tenant": "demo", "task": task,
            "handoff_id": handoff, "idempotency_key": "offer-" + handoff,
            "source": "producer", "receiver": "reviewer", "epoch": epoch,
            "request_id": request, "artifact_digest": ref,
            "required_fields": ["limit_cents", "status"],
            "contract": "exact_projection/v1"}


class HandoffCase(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.addCleanup(self.store.close)
        self.runtime = Runtime(self.store)

    def make_handoff(self, handoff: str = "handoff-1", task: str = "review-change"):
        ref = self.store.put("demo", task, dict(SOURCE))
        epoch = self.store.new_epoch("demo", task, "reviewer")
        env = make_envelope(ref, epoch, handoff, task)
        self.runtime.offer(env)
        self.runtime.accept("demo", task, handoff)
        return {"ref": ref, "epoch": epoch, "task": task, "handoff": handoff}

    def make_ready(self, handoff: str = "handoff-1", task: str = "review-change"):
        made = self.make_handoff(handoff, task)
        delivery = self.store.materialize("demo", task, "reviewer", made["epoch"],
                                          "request-1", made["ref"], ["limit_cents", "status"])
        return self.runtime.ready("demo", task, handoff, delivery["receipt_digest"])


class ControlEventTests(HandoffCase):
    def test_control_event_builds_and_rejects(self):
        event = control_event("ack", tenant="demo", task="review-change",
                              handoff="handoff-1", sequence=0, data={"message_id": "m-1"})
        self.assertEqual(event["kind"], "ack")
        self.assertEqual(event["schema_version"], "relaypatch.handoff/0.1")
        for bad in (("teleport", 0, {}), ("ack", -1, {}), ("ack", 0, 1.5)):
            with self.subTest(bad=bad), self.assertRaises(RelayError):
                control_event(bad[0], tenant="demo", task="review-change",
                              handoff="handoff-1", sequence=bad[1], data=bad[2])

    def test_hundred_identical_acks_create_no_intent(self):
        self.make_handoff()
        first = None
        for _ in range(100):
            result = self.runtime.record_control("demo", "review-change", "handoff-1",
                                                 "ack", 0, {"message_id": "m-1"})
            first = first or result["event_digest"]
            self.assertEqual(result["event_digest"], first)
        self.assertEqual(len(self.runtime.events("demo", "review-change", "handoff-1")), 3)
        self.assertEqual(self.runtime.budget("demo", "review-change")["used"], 0)
        count = self.store.db.execute(
            "SELECT COUNT(*) FROM execution_intents WHERE tenant='demo'").fetchone()[0]
        self.assertEqual(count, 0)

    def test_distinct_sequences_are_distinct_events_without_intents(self):
        self.make_handoff()
        digests = {self.runtime.record_control("demo", "review-change", "handoff-1",
                                               "ack", seq, {"message_id": f"m-{seq}"})["event_digest"]
                   for seq in range(3)}
        self.assertEqual(len(digests), 3)
        self.assertEqual(self.runtime.budget("demo", "review-change")["used"], 0)

    def test_same_sequence_different_data_conflicts(self):
        self.make_handoff()
        self.runtime.record_control("demo", "review-change", "handoff-1",
                                    "progress", 0, {"percent": 10})
        with self.assertRaises(RelayError):
            self.runtime.record_control("demo", "review-change", "handoff-1",
                                        "progress", 0, {"percent": 20})

    def test_progress_heartbeat_and_retry_do_not_change_state(self):
        self.make_handoff()
        for kind in ("progress", "heartbeat", "retry_notification"):
            self.runtime.record_control("demo", "review-change", "handoff-1",
                                        kind, 0, {"note": kind})
        self.assertEqual(self.runtime.status("demo", "review-change", "handoff-1")["state"],
                         "ACCEPTED")
        self.assertEqual(self.runtime.budget("demo", "review-change")["used"], 0)
        # The audit accepts the new kinds as state-neutral control events.
        self.assertGreater(self.runtime.audit()["events"], 0)

    def test_record_control_needs_a_handoff(self):
        with self.assertRaises(RelayError):
            self.runtime.record_control("demo", "review-change", "missing",
                                        "ack", 0, {})

    def test_ready_is_the_only_intent_creator(self):
        made = self.make_handoff()
        for _ in range(10):
            self.runtime.record_control("demo", "review-change", "handoff-1",
                                        "heartbeat", 0, {"alive": True})
        self.assertEqual(self.runtime.budget("demo", "review-change")["used"], 0)
        delivery = self.store.materialize("demo", "review-change", "reviewer",
                                          made["epoch"], "request-1", made["ref"],
                                          ["limit_cents", "status"])
        ticket = self.runtime.ready("demo", "review-change", "handoff-1",
                                    delivery["receipt_digest"])
        self.assertEqual(ticket["state"], "READY")
        self.assertEqual(self.runtime.budget("demo", "review-change")["used"], 1)


class IdempotencyTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.addCleanup(self.store.close)

    def test_same_key_same_payload_runs_once(self):
        calls = []

        def work():
            calls.append(1)
            return {"result": 42}

        first = apply_idempotent(self.store, "demo", "task-a", "key-1",
                                 {"job": "a"}, work)
        second = apply_idempotent(self.store, "demo", "task-a", "key-1",
                                  {"job": "a"}, work)
        self.assertEqual(first, second)
        self.assertEqual(len(calls), 1)

    def test_same_key_different_payload_conflicts(self):
        apply_idempotent(self.store, "demo", "task-a", "key-1", {"job": "a"},
                         lambda: {"result": 1})
        with self.assertRaises(RelayError):
            apply_idempotent(self.store, "demo", "task-a", "key-1", {"job": "b"},
                             lambda: {"result": 2})

    def test_different_key_runs_again(self):
        calls = []
        apply_idempotent(self.store, "demo", "task-a", "key-1", {"job": "a"},
                         lambda: calls.append("first") or {"n": 1})
        apply_idempotent(self.store, "demo", "task-a", "key-2", {"job": "a"},
                         lambda: calls.append("second") or {"n": 2})
        self.assertEqual(calls, ["first", "second"])


class RootBudgetTests(HandoffCase):
    def test_register_root_is_idempotent_but_not_rebindable(self):
        register_root(self.store, "demo", "root-1", "lineage-1", intent_limit=2)
        again = register_root(self.store, "demo", "root-1", "lineage-1", intent_limit=2)
        self.assertEqual(again["used"], 0)
        with self.assertRaises(RelayError):
            register_root(self.store, "demo", "root-1", "lineage-2", intent_limit=2)
        with self.assertRaises(RelayError):
            register_root(self.store, "demo", "root-1", "lineage-1", intent_limit=3)

    def test_root_budget_is_shared_across_subtasks(self):
        register_root(self.store, "demo", "root-1", "lineage-1", intent_limit=3)
        for task, handoff in (("task-a", "handoff-a"), ("task-b", "handoff-b")):
            self.make_handoff(handoff, task)
            self.runtime.bind_root("demo", task, handoff, "root-1", "lineage-1")
            claim_root_intent(self.store, "demo", "root-1")
        self.assertEqual(root_budget(self.store, "demo", "root-1")["used"], 2)
        # A brand-new sub-task id sees the same used count, not a fresh budget.
        self.make_handoff("handoff-c", "task-c")
        self.runtime.bind_root("demo", "task-c", "handoff-c", "root-1", "lineage-1")
        self.assertEqual(root_budget(self.store, "demo", "root-1")["used"], 2)
        self.assertEqual(claim_root_intent(self.store, "demo", "root-1"), 3)
        with self.assertRaises(RelayError):
            claim_root_intent(self.store, "demo", "root-1")

    def test_ready_charges_the_root_and_rolls_back_on_exhaustion(self):
        register_root(self.store, "demo", "root-1", "lineage-1", intent_limit=2)
        for task, handoff in (("task-a", "handoff-a"), ("task-b", "handoff-b"),
                              ("task-c", "handoff-c")):
            made = self.make_handoff(handoff, task)
            self.runtime.bind_root("demo", task, handoff, "root-1", "lineage-1")
            delivery = self.store.materialize("demo", task, "reviewer", made["epoch"],
                                              "request-1", made["ref"],
                                              ["limit_cents", "status"])
            if task == "task-c":
                with self.assertRaises(RelayError) as caught:
                    self.runtime.ready("demo", task, handoff, delivery["receipt_digest"])
                self.assertIn("root execution intent budget exceeded", str(caught.exception))
                # Atomic rollback: no ticket, no task-budget charge either.
                self.assertEqual(self.runtime.status("demo", task, handoff)["state"], "ACCEPTED")
                self.assertEqual(self.runtime.budget("demo", task)["used"], 0)
            else:
                self.runtime.ready("demo", task, handoff, delivery["receipt_digest"])
        self.assertEqual(root_budget(self.store, "demo", "root-1")["used"], 2)

    def test_root_budget_persists_across_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "control.db")
            first = Store(path)
            register_root(first, "demo", "root-1", "lineage-1", intent_limit=2)
            self.assertEqual(claim_root_intent(first, "demo", "root-1"), 1)
            first.close()
            second = Store(path)
            self.addCleanup(second.close)
            self.assertEqual(root_budget(second, "demo", "root-1")["used"], 1)
            self.assertEqual(claim_root_intent(second, "demo", "root-1"), 2)
            with self.assertRaises(RelayError):
                claim_root_intent(second, "demo", "root-1")

    def test_concurrent_root_claims_exactly_one_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "control.db")
            setup = Store(path)
            register_root(setup, "demo", "root-1", "lineage-1", intent_limit=1)
            setup.close()
            outcomes: list[str] = []
            barrier = threading.Barrier(2)

            def run() -> None:
                store = Store(path)
                try:
                    barrier.wait()
                    claim_root_intent(store, "demo", "root-1")
                    outcomes.append("ok")
                except RelayError:
                    outcomes.append("error")
                finally:
                    store.close()

            threads = [threading.Thread(target=run) for _ in range(2)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
            self.assertEqual(sorted(outcomes), ["error", "ok"])
            reader = Store(path)
            self.addCleanup(reader.close)
            self.assertEqual(root_budget(reader, "demo", "root-1")["used"], 1)

    def test_repair_budget_is_enforced_and_persisted(self):
        register_root(self.store, "demo", "root-1", "lineage-1", repair_limit=1)
        self.assertEqual(claim_root_repair(self.store, "demo", "root-1"), 1)
        with self.assertRaises(RelayError):
            claim_root_repair(self.store, "demo", "root-1")

    def test_bind_root_rules(self):
        self.make_handoff()
        with self.assertRaises(RelayError):
            self.runtime.bind_root("demo", "review-change", "handoff-1",
                                   "root-missing", "lineage-1")
        register_root(self.store, "demo", "root-1", "lineage-1")
        register_root(self.store, "demo", "root-2", "lineage-2")
        bound = self.runtime.bind_root("demo", "review-change", "handoff-1",
                                       "root-1", "lineage-1")
        self.assertEqual(bound["root_task_id"], "root-1")
        self.assertEqual(self.runtime.bind_root("demo", "review-change", "handoff-1",
                                                "root-1", "lineage-1")["root_task_id"], "root-1")
        with self.assertRaises(RelayError):
            self.runtime.bind_root("demo", "review-change", "handoff-1",
                                   "root-2", "lineage-2")
        self.assertEqual(handoff_root(self.store, "demo", "review-change", "handoff-1")["root_task_id"],
                         "root-1")

    def test_audit_counts_root_budgets(self):
        register_root(self.store, "demo", "root-1", "lineage-1", intent_limit=2)
        claim_root_intent(self.store, "demo", "root-1")
        counts = self.runtime.audit()
        self.assertEqual(counts["root_budgets"], 1)
        self.assertEqual(control_counts(self.store)["root_budgets"], 1)


class NoProgressTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.addCleanup(self.store.close)
        register_root(self.store, "demo", "root-1", "lineage-1")
        register_root(self.store, "demo", "root-2", "lineage-2")

    def attempt(self, root="root-1", artifact=EMPTY_DIGEST, condition=EMPTY_DIGEST):
        return record_attempt(self.store, "demo", root, "producer", "reviewer",
                              artifact, condition)

    def test_block_after_window_and_only_one_record(self):
        self.assertFalse(self.attempt()["blocked"])
        self.assertFalse(self.attempt()["blocked"])
        third = self.attempt()
        self.assertTrue(third["blocked"])
        self.assertEqual(third["streak"], NO_PROGRESS_WINDOW)
        fourth = self.attempt()
        self.assertTrue(fourth["blocked"])
        self.assertEqual(fourth["block"], third["block"])
        self.assertEqual(control_counts(self.store)["blocks"], 1)

    def test_new_artifact_clears_the_block(self):
        for _ in range(NO_PROGRESS_WINDOW):
            self.attempt()
        self.assertTrue(self.attempt()["blocked"])
        cleared = self.attempt(artifact=digest({"other": "artifact"}))
        self.assertFalse(cleared["blocked"])
        self.assertEqual(cleared["streak"], 1)
        self.assertEqual(control_counts(self.store)["blocks"], 0)

    def test_condition_change_resets_the_streak(self):
        self.attempt()
        self.attempt()
        reset = self.attempt(condition=digest({"passed": False}))
        self.assertFalse(reset["blocked"])
        self.assertEqual(reset["streak"], 1)

    def test_independent_roots_do_not_block_each_other(self):
        for _ in range(NO_PROGRESS_WINDOW):
            self.attempt(root="root-1")
        self.assertTrue(self.attempt(root="root-1")["blocked"])
        self.assertFalse(self.attempt(root="root-2")["blocked"])


class IllegalTransitionTests(HandoffCase):
    def test_ready_before_accept_and_complete_before_ready_fail(self):
        ref = self.store.put("demo", "review-change", dict(SOURCE))
        epoch = self.store.new_epoch("demo", "review-change", "reviewer")
        self.runtime.offer(make_envelope(ref, epoch, "handoff-1", "review-change"))
        with self.assertRaises(RelayError):
            self.runtime.ready("demo", "review-change", "handoff-1", "sha256:" + "0" * 64)
        with self.assertRaises(RelayError):
            self.runtime.complete("demo", "review-change", "handoff-1",
                                  "sha256:" + "0" * 64, dict(SOURCE))

    def test_error_after_complete_fails_and_failure_notes_do_not_loop(self):
        ticket = self.make_ready()
        completion = self.runtime.complete("demo", "review-change", "handoff-1",
                                           ticket["ticket"], dict(SOURCE))
        self.assertEqual(completion["state"], "COMPLETED")
        with self.assertRaises(RelayError):
            self.runtime.error("demo", "review-change", "handoff-1", "network_timeout")
        before = len(self.runtime.events("demo", "review-change", "handoff-1"))
        for seq in range(3):
            self.runtime.record_control("demo", "review-change", "handoff-1",
                                        "retry_notification", seq, {"note": "no retry"})
        after = len(self.runtime.events("demo", "review-change", "handoff-1"))
        self.assertEqual(after - before, 3)
        self.assertEqual(self.runtime.budget("demo", "review-change")["used"], 1)


if __name__ == "__main__":
    unittest.main()
