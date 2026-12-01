from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from relaypatch import CostLedger, RelayError, Runtime, Store, Unsupported, canonical, digest, invoke_native, negotiate
from relaypatch.canonical import decode
from relaypatch.capabilities import KV_MATCH
from relaypatch.demo import envelope, run_demo, verify


class CanonicalTests(unittest.TestCase):
    def test_stable_order_unicode_and_type_identity(self):
        self.assertEqual(canonical({"b": 2, "a": "中文"}), canonical({"a": "中文", "b": 2}))
        self.assertNotEqual(digest(1), digest(True))
        self.assertNotEqual(digest("é"), digest("e\u0301"))  # No silent Unicode normalization.

    def test_invalid_types_duplicate_keys_and_limits(self):
        cycle = []
        cycle.append(cycle)
        for value in (1.0, float("nan"), float("inf"), {1: "key"}, {"x": object()}, cycle, 2**53, "\ud800", [0] * 4097):
            with self.subTest(value_type=type(value)), self.assertRaises(RelayError):
                canonical(value)
        for data in ('{"x":1,"x":2}', '{"x":NaN}', '"\ud800"'):
            with self.assertRaises(RelayError):
                decode(data)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()

    def tearDown(self):
        self.store.close()

    def test_scope_isolation_and_corruption(self):
        ref = self.store.put("t", "job", {"secret": "value"})
        with self.assertRaises(RelayError):
            self.store.get("other", "job", ref)
        with self.assertRaises(RelayError):
            self.store.get("t", "other", ref)
        self.store.db.execute("UPDATE artifacts SET payload=?", (b'{"secret":"changed"}',))
        with self.assertRaises(RelayError):
            self.store.get("t", "job", ref)

    def test_exact_delta_cas_and_no_effect(self):
        base = self.store.create_state("t", "job", "document", {"a": 1, "b": 2})
        changed = self.store.apply_delta("t", "job", "document", 0, base["digest"], {"a": 3}, ["b"])
        self.assertEqual(self.store.get("t", "job", changed["digest"]), {"a": 3})
        with self.assertRaises(RelayError):
            self.store.apply_delta("t", "job", "document", 0, base["digest"], {"a": 9}, [])
        with self.assertRaises(RelayError):
            self.store.apply_delta("t", "job", "document", 1, changed["digest"], {"a": 4}, ["a"])
        with self.assertRaises(RelayError):
            self.store.apply_delta("t", "job", "document", 1, changed["digest"], {"a": 3}, [])
        with self.assertRaises(RelayError):
            self.store.apply_delta("t", "job", "document", True, changed["digest"], {"a": 4}, [])
        self.assertEqual(self.store.state("t", "job", "document"), changed)

    def test_two_connections_cannot_apply_the_same_base(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "store.db"
            first, second = Store(path), Store(path)
            try:
                base = first.create_state("t", "job", "doc", {"a": 1})
                first.apply_delta("t", "job", "doc", 0, base["digest"], {"a": 2}, [])
                with self.assertRaises(RelayError):
                    second.apply_delta("t", "job", "doc", 0, base["digest"], {"a": 3}, [])
                self.assertEqual(second.get("t", "job", second.state("t", "job", "doc")["digest"]), {"a": 2})
            finally:
                first.close()
                second.close()

    def test_epoch_rotation_and_exact_fields(self):
        ref = self.store.put("t", "job", {"a": 1, "b": 2})
        epoch = self.store.new_epoch("t", "job", "receiver")
        delivery = self.store.materialize("t", "job", "receiver", epoch, "request-1", ref, ["a"])
        self.assertEqual(delivery["content"], {"a": 1})
        with self.assertRaises(RelayError):
            self.store.materialize("t", "job", "receiver", epoch, "request-1", ref, ["missing"])
        with self.assertRaises(RelayError):
            self.store.materialize("t", "job", "receiver", epoch, "request-1", ref, ["a", "a"])
        self.store.new_epoch("t", "job", "receiver")
        with self.assertRaises(RelayError):
            self.store.receipt("t", "job", delivery["receipt_digest"])
        self.assertEqual(self.store.audit_artifacts()["receipts"], 1)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.runtime = Runtime(self.store)
        self.source = {"limit_cents": 30_000, "status": "approved", "unused": "large"}
        self.ref = self.store.put("demo", "review-change", self.source)
        self.epoch = self.store.new_epoch("demo", "review-change", "reviewer")
        self.env = envelope(self.ref, self.epoch)

    def tearDown(self):
        self.store.close()

    def args(self):
        return ("demo", "review-change", "handoff-1")

    def prepare(self, request="request-1", full=False):
        delivery = self.store.materialize("demo", "review-change", "reviewer", self.epoch, request, self.ref, None if full else self.env["required_fields"])
        ticket = self.runtime.ready(*self.args(), delivery["receipt_digest"])
        return ticket, {key: self.source[key] for key in self.env["required_fields"]}

    def test_offer_replay_conflict_and_unknown_field(self):
        self.runtime.offer(self.env)
        self.runtime.offer(self.env)
        self.assertEqual(len(self.runtime.events(*self.args())), 1)
        with self.assertRaises(RelayError):
            self.runtime.offer({**self.env, "source": "different"})
        with self.assertRaises(RelayError):
            self.runtime.offer({**self.env, "unrecognized": True})
        with self.assertRaises(RelayError):
            self.runtime.offer({**self.env, "handoff_id": "handoff-2", "idempotency_key": "new-key"})

    def test_ack_never_schedules_execution_and_ready_is_idempotent(self):
        self.runtime.offer(self.env)
        self.runtime.ack(*self.args(), "delivery-1")
        self.runtime.ack(*self.args(), "delivery-1")
        self.assertEqual(self.runtime.status(*self.args())["state"], "OFFERED")
        self.assertEqual(len(self.runtime.events(*self.args())), 2)
        self.runtime.accept(*self.args())
        ticket, result = self.prepare()
        second, _ = self.prepare()
        self.assertEqual(ticket, second)
        completed = self.runtime.complete(*self.args(), ticket["ticket"], result)
        self.assertTrue(completed["passed"])
        self.assertEqual(completed, self.runtime.complete(*self.args(), ticket["ticket"], result))
        with self.assertRaises(RelayError):
            self.runtime.complete(*self.args(), ticket["ticket"], {"limit_cents": 0})
        kinds = [e["kind"] for e in self.runtime.events(*self.args())]
        self.assertEqual(kinds.count("task_ready"), 1)
        self.assertEqual(kinds.count("complete"), 1)

    def test_receipt_is_bound_to_request_not_just_artifact(self):
        self.runtime.offer(self.env)
        self.runtime.accept(*self.args())
        wrong = self.store.materialize("demo", "review-change", "reviewer", self.epoch, "another-request", self.ref, self.env["required_fields"])
        with self.assertRaises(RelayError):
            self.runtime.ready(*self.args(), wrong["receipt_digest"])
        ticket, result = self.prepare()
        self.store.new_epoch("demo", "review-change", "reviewer")
        with self.assertRaises(RelayError):
            self.runtime.complete(*self.args(), ticket["ticket"], result)

    def test_bad_result_is_terminal_and_cannot_be_relabeled(self):
        self.runtime.offer(self.env)
        self.runtime.accept(*self.args())
        ticket, _ = self.prepare()
        self.assertFalse(self.runtime.complete(*self.args(), ticket["ticket"], {"wrong": True})["passed"])
        with self.assertRaises(RelayError):
            self.runtime.retry(*self.args(), self.epoch, "request-2")
        with self.assertRaises(RelayError):
            self.runtime.error(*self.args(), "missing_required_evidence")

    def test_missing_evidence_bounded_repairs_and_full_fallback(self):
        self.runtime.offer(self.env)
        self.runtime.accept(*self.args())
        self.runtime.error(*self.args(), "missing_required_evidence")
        for number in (2, 3):
            request = f"request-{number}"
            self.runtime.retry(*self.args(), self.epoch, request)
            with self.assertRaises(RelayError):
                self.prepare("request-1")  # Prior request materialization cannot authorize a new attempt.
            ticket, _ = self.prepare(request)
            self.runtime.error(*self.args(), "missing_required_evidence")
        with self.assertRaises(RelayError):
            self.runtime.retry(*self.args(), self.epoch, "request-4")
        self.runtime.retry(*self.args(), self.epoch, "request-4", full_context=True)
        with self.assertRaises(RelayError):
            self.prepare("request-4")  # Full fallback must actually materialize all source fields.
        ticket, result = self.prepare("request-4", full=True)
        self.assertTrue(self.runtime.complete(*self.args(), ticket["ticket"], result)["passed"])
        with self.assertRaises(RelayError):
            self.runtime.retry(*self.args(), self.epoch, "request-5", full_context=True)

    def test_auth_scope_and_budget_errors_do_not_retry(self):
        for index, code in enumerate(("401", "403", "scope_violation", "budget_exceeded")):
            handoff, request = f"blocked-{index}", f"blocked-request-{index}"
            env = envelope(self.ref, self.epoch, handoff, request)
            self.runtime.offer(env)
            self.runtime.error("demo", "review-change", handoff, code)
            with self.assertRaises(RelayError):
                self.runtime.retry("demo", "review-change", handoff, self.epoch, request + "-retry")
            self.assertEqual(len(self.runtime.events("demo", "review-change", handoff)), 2)

    def test_event_corruption_is_detected(self):
        self.runtime.offer(self.env)
        self.store.db.execute("UPDATE events SET payload=?", (b'{"data":{},"kind":"offer","previous":null,"sequence":1}',))
        with self.assertRaises(RelayError):
            self.runtime.audit()

    def test_completion_tampering_cannot_change_a_failed_result(self):
        self.runtime.offer(self.env)
        self.runtime.accept(*self.args())
        ticket, _ = self.prepare()
        self.runtime.complete(*self.args(), ticket["ticket"], {"wrong": True})
        row = self.store.db.execute("SELECT completion FROM handoffs").fetchone()
        changed = decode(row["completion"])
        changed["passed"] = True
        self.store.db.execute("UPDATE handoffs SET completion=?", (canonical(changed),))
        with self.assertRaises(RelayError):
            self.runtime.audit()
        with self.assertRaises(RelayError):
            self.runtime.complete(*self.args(), ticket["ticket"], {"wrong": True})

    def test_full_fallback_handles_more_than_256_source_fields(self):
        source = {**self.source, **{f"field-{i}": i for i in range(300)}}
        ref = self.store.put("demo", "review-change", source)
        env = {**self.env, "artifact_digest": ref}
        self.runtime.offer(env)
        self.runtime.accept(*self.args())
        for number in (2, 3):
            self.runtime.error(*self.args(), "missing_required_evidence")
            self.runtime.retry(*self.args(), self.epoch, f"request-{number}")
        self.runtime.error(*self.args(), "missing_required_evidence")
        self.runtime.retry(*self.args(), self.epoch, "request-4", full_context=True)
        delivery = self.store.materialize("demo", "review-change", "reviewer", self.epoch, "request-4", ref, None)
        self.assertEqual(delivery["content"], source)
        self.assertIsNone(delivery["receipt"]["fields"])
        ticket = self.runtime.ready(*self.args(), delivery["receipt_digest"])
        result = {key: source[key] for key in env["required_fields"]}
        self.assertTrue(self.runtime.complete(*self.args(), ticket["ticket"], result)["passed"])
        self.runtime.audit()


class NativeTests(unittest.TestCase):
    def manifest(self):
        data = {key: digest(key) if key.endswith("digest") else "revision-1" for key in KV_MATCH}
        data.update(export_token_ids=True, accept_token_ids=True, export_kv=True, import_kv=True)
        return data

    def test_exact_identity_is_required_and_backend_never_faked(self):
        source = self.manifest()
        self.assertFalse(negotiate("kv_cache", {"family": "Qwen"}, {"family": "Qwen"})["compatible"])
        self.assertFalse(negotiate("kv_cache", source, {**source, "weights_digest": digest("other-weights")})["compatible"])
        self.assertFalse(negotiate("kv_cache", source, {**source, "tenant": "different-tenant"})["compatible"])
        self.assertFalse(negotiate("token_ids", source, {**source, "tokenizer_digest": digest("different-tokenizer")})["compatible"])
        self.assertFalse(negotiate("token_ids", source, {**source, "accept_token_ids": "true"})["compatible"])
        checked = negotiate("kv_cache", source, source)
        self.assertTrue(checked["compatible"])
        self.assertFalse(checked["usable"])
        self.assertFalse(negotiate("latent", source, source, {"passed": True})["usable"])
        with self.assertRaises(Unsupported):
            invoke_native("kv_cache", source)


class TaskBudgetTests(unittest.TestCase):
    def test_new_handoffs_share_budget_replays_do_not_charge_and_restart_preserves(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "budget.db"
            store = Store(path)
            try:
                runtime = Runtime(store, max_execution_intents=1)
                ref = store.put("demo", "review-change", {"limit_cents": 1, "status": "ok"})
                epoch = store.new_epoch("demo", "review-change", "reviewer")
                env = envelope(ref, epoch)
                runtime.offer(env)
                runtime.accept("demo", "review-change", "handoff-1")
                delivery = store.materialize("demo", "review-change", "reviewer", epoch, "request-1", ref, env["required_fields"])
                first = runtime.ready("demo", "review-change", "handoff-1", delivery["receipt_digest"])
                self.assertEqual(first, runtime.ready("demo", "review-change", "handoff-1", delivery["receipt_digest"]))
                self.assertEqual(runtime.budget("demo", "review-change"), {"intent_limit": 1, "used": 1})
            finally:
                store.close()
            store = Store(path)
            try:
                runtime = Runtime(store, max_execution_intents=99)  # Does not increase an existing task's budget.
                env2 = envelope(ref, epoch, "handoff-2", "request-2")
                runtime.offer(env2)
                runtime.accept("demo", "review-change", "handoff-2")
                delivery2 = store.materialize("demo", "review-change", "reviewer", epoch, "request-2", ref, env2["required_fields"])
                with self.assertRaises(RelayError):
                    runtime.ready("demo", "review-change", "handoff-2", delivery2["receipt_digest"])
                self.assertEqual(runtime.budget("demo", "review-change")["used"], 1)
                other_ref = store.put("demo", "separate-task", {"limit_cents": 1, "status": "ok"})
                other_epoch = store.new_epoch("demo", "separate-task", "reviewer")
                other = {**envelope(other_ref, other_epoch), "task": "separate-task"}
                runtime.offer(other)
                runtime.accept("demo", "separate-task", "handoff-1")
                other_delivery = store.materialize("demo", "separate-task", "reviewer", other_epoch, "request-1", other_ref, other["required_fields"])
                runtime.ready("demo", "separate-task", "handoff-1", other_delivery["receipt_digest"])
                self.assertEqual(runtime.budget("demo", "separate-task")["used"], 1)
                runtime.audit()
            finally:
                store.close()


class CostTests(unittest.TestCase):
    def test_decimal_actual_estimates_unknown_and_replay(self):
        store = Store()
        try:
            ledger = CostLedger(store)
            ledger.record("t", "job", "a", "sender", "0.1", "USD", "provider_actual")
            ledger.record("t", "job", "b", "receiver", "0.2", "USD", "provider_actual")
            ledger.record("t", "job", "b", "receiver", "0.20", "USD", "provider_actual")
            ledger.record("t", "job", "c", "judge", None, "USD", "unmeasured")
            ledger.record("t", "job", "d", "projection", "0.05", "USD", "estimate")
            report = ledger.report("t", "job")["by_unit"]["USD"]
            self.assertEqual(report["provider_actual_known_subtotal"], "0.3")
            self.assertEqual(report["estimate_known_subtotal"], "0.05")
            self.assertIsNone(report["complete_total"])
            for amount in (0.1, "NaN", "Infinity", "-1", "1e10000"):
                with self.assertRaises(RelayError):
                    ledger.record("t", "job", "bad", "test", amount, "USD", "estimate")
            with self.assertRaises(RelayError):
                ledger.record("t", "job", "a", "sender", "999", "USD", "provider_actual")
            with self.assertRaises(RelayError):
                ledger.record("t", "job", "unknown", "sender", None, "USD", "provider_actual")
        finally:
            store.close()


class EndToEndTests(unittest.TestCase):
    def test_demo_and_read_only_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "demo.db"
            report = run_demo(path)
            before = path.read_bytes()
            self.assertEqual(verify(path)["status"], "PASS")
            self.assertEqual(path.read_bytes(), before)
            self.assertTrue(report["task_contract_passed"])
            self.assertEqual(report["model_calls_performed"], 0)
            self.assertIsNone(report["provider_savings"])
            self.assertIsNone(report["billing_and_model_tokens"])
            self.assertEqual(report["state_after_duplicate_ack"], "OFFERED")
            self.assertEqual(len(report["rejections"]), 2)


if __name__ == "__main__":
    unittest.main()
