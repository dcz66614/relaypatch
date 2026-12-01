"""Independent contract checks; core package is imported without modification."""
from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path

from relaypatch import Runtime, Store, RelayError, canonical
from relaypatch.demo import envelope, verify
from relaypatch.canonical import decode


class IndependentReview(unittest.TestCase):
    def prepare(self, store, runtime, extra_fields=0):
        source = {"limit_cents": 30000, "status": "approved"}
        source.update({f"extra_{i:03d}": i for i in range(extra_fields)})
        ref = store.put("demo", "review-change", source)
        epoch = store.new_epoch("demo", "review-change", "reviewer")
        env = envelope(ref, epoch)
        runtime.offer(env)
        runtime.accept("demo", "review-change", "handoff-1")
        return source, ref, epoch, env

    def test_full_context_recovery_for_valid_large_artifact(self):
        store = Store()
        self.addCleanup(store.close)
        runtime = Runtime(store)
        source, ref, epoch, env = self.prepare(store, runtime, 255)
        # 257 fields is valid under the documented 4096-entry JSON-object limit.
        args = ("demo", "review-change", "handoff-1")
        runtime.error(*args, "missing_required_evidence")
        for request in ("request-2", "request-3"):
            runtime.retry(*args, epoch, request)
            delivery = store.materialize("demo", "review-change", "reviewer", epoch, request, ref, env["required_fields"])
            runtime.ready(*args, delivery["receipt_digest"])
            runtime.error(*args, "missing_required_evidence")
        runtime.retry(*args, epoch, "request-4", full_context=True)
        delivery = store.materialize("demo", "review-change", "reviewer", epoch, "request-4", ref, None)
        self.assertEqual(delivery["content"], source)
        ticket = runtime.ready(*args, delivery["receipt_digest"])
        expected = {field: source[field] for field in env["required_fields"]}
        self.assertTrue(runtime.complete(*args, ticket["ticket"], expected)["passed"])

    def completed_failure_with_corrupted_verdict(self, store):
        runtime = Runtime(store)
        source, ref, epoch, env = self.prepare(store, runtime)
        args = ("demo", "review-change", "handoff-1")
        delivery = store.materialize("demo", "review-change", "reviewer", epoch, "request-1", ref, env["required_fields"])
        ticket = runtime.ready(*args, delivery["receipt_digest"])["ticket"]
        result = {"wrong": "not the projection"}
        verdict = runtime.complete(*args, ticket, result)
        self.assertFalse(verdict["passed"])
        # Change a single persisted result field, without altering or rehashing any event.
        corrupted = {**verdict, "passed": True}
        store.db.execute("UPDATE handoffs SET completion=? WHERE tenant=? AND task=? AND handoff=?",
                         (canonical(corrupted), *args))
        return runtime, args, ticket, result

    def test_audit_rejects_completion_inconsistent_with_hashed_event(self):
        store = Store()
        self.addCleanup(store.close)
        runtime, args, ticket, result = self.completed_failure_with_corrupted_verdict(store)
        with self.assertRaises(RelayError):
            runtime.audit()

    def test_complete_replay_does_not_trust_corrupt_completion(self):
        store = Store()
        self.addCleanup(store.close)
        runtime, args, ticket, result = self.completed_failure_with_corrupted_verdict(store)
        with self.assertRaises(RelayError):
            runtime.complete(*args, ticket, result)

    def test_cli_verifier_rejects_corrupt_completion(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.sqlite3"
            store = Store(path)
            self.completed_failure_with_corrupted_verdict(store)
            store.close()
            before = path.read_bytes()
            with self.assertRaises(RelayError):
                verify(path)
            self.assertEqual(path.read_bytes(), before)

    def test_budget_is_atomic_across_actual_concurrent_connections(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "concurrent.sqlite3"
            seed = Store(path)
            source = {"limit_cents": 30000, "status": "approved"}
            ref = seed.put("demo", "review-change", source)
            epoch = seed.new_epoch("demo", "review-change", "reviewer")
            runtime = Runtime(seed, max_execution_intents=1)
            deliveries = []
            for number in (1, 2):
                handoff, request = f"handoff-{number}", f"request-{number}"
                env = envelope(ref, epoch, handoff, request)
                runtime.offer(env)
                runtime.accept("demo", "review-change", handoff)
                deliveries.append(seed.materialize("demo", "review-change", "reviewer", epoch, request, ref, env["required_fields"])["receipt_digest"])
            seed.close()
            barrier = threading.Barrier(2)
            results = []
            def worker(number):
                connection = Store(path)
                try:
                    local = Runtime(connection)
                    barrier.wait(timeout=5)
                    local.ready("demo", "review-change", f"handoff-{number}", deliveries[number - 1])
                    results.append("ready")
                except RelayError:
                    results.append("rejected")
                finally:
                    connection.close()
            threads = [threading.Thread(target=worker, args=(number,)) for number in (1, 2)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=10)
                self.assertFalse(thread.is_alive())
            self.assertCountEqual(results, ["ready", "rejected"])
            reopened = Store(path)
            try:
                checked = Runtime(reopened)
                self.assertEqual(checked.budget("demo", "review-change"), {"intent_limit": 1, "used": 1})
                self.assertEqual(checked.audit()["task_budgets"], 1)
            finally:
                reopened.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)

