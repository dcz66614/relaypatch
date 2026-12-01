"""W02: object storage and authorization scope.

Acceptance: an immutable object carries scope, digest, media type, byte
count and expiry; cross-task/tenant, expired, corrupted and over-limit
reads are explicitly rejected; duplicate put is idempotent; an interrupted
transaction recovers; nothing is fetched from a URL and nothing is executed;
an expiry never purges another scope.
"""
from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from relaypatch import RelayError, Store
from relaypatch.canonical import canonical, digest, validate_artifact_ref
from relaypatch.store import Scope

TENANT = "tenant-a"
TASK = "task-a"


def fresh_store(**kwargs) -> Store:
    store = Store(**kwargs)
    return store


class MetaTests(unittest.TestCase):
    def test_put_with_meta_returns_a_valid_v01_artifact_ref(self):
        store = fresh_store()
        self.addCleanup(store.close)
        ref = store.put_with_meta(TENANT, TASK, {"title": "hello"},
                                  media_type="application/json")
        self.assertEqual(validate_artifact_ref(ref), ref)
        self.assertEqual(ref["digest"], digest({"title": "hello"}))
        self.assertEqual(ref["size_bytes"], len(canonical({"title": "hello"})))
        self.assertEqual(ref["logical_version"], 0)
        got = store.get_with_meta(TENANT, TASK, ref["digest"])
        self.assertEqual(got["value"], {"title": "hello"})
        self.assertEqual(got["ref"], ref)

    def test_bad_media_type_and_expiry_are_rejected(self):
        store = fresh_store()
        self.addCleanup(store.close)
        for bad in ("not-a-type", "text/", "/plain", "a" * 129):
            with self.subTest(bad=bad), self.assertRaises(RelayError):
                store.put_with_meta(TENANT, TASK, {"x": 1}, media_type=bad)
        for bad in (-1, 1.5, "tomorrow"):
            with self.subTest(bad=bad), self.assertRaises(RelayError):
                store.put_with_meta(TENANT, TASK, {"x": 1}, expires_at=bad)
        with self.assertRaises(RelayError):
            store.put_with_meta(TENANT, TASK, {"x": 1}, expires_at=100,
                                ttl_seconds=10)


class ScopeRejectionTests(unittest.TestCase):
    def test_cross_task_and_cross_tenant_reads_are_rejected(self):
        store = fresh_store()
        self.addCleanup(store.close)
        ref = store.put(TENANT, TASK, {"secret": 1})
        for tenant, task in ((TENANT, "task-b"), ("tenant-b", TASK),
                             ("tenant-b", "task-b")):
            with self.subTest(tenant=tenant, task=task):
                with self.assertRaises(RelayError) as caught:
                    store.get(tenant, task, ref)
                self.assertIn("unavailable in this scope", str(caught.exception))
        # The object is still readable in its own scope.
        self.assertEqual(store.get(TENANT, TASK, ref), {"secret": 1})

    def test_tampered_payload_and_metadata_are_rejected(self):
        store = fresh_store()
        self.addCleanup(store.close)
        ref = store.put(TENANT, TASK, {"title": "hello"})
        store.db.execute(
            "UPDATE artifacts SET payload=? WHERE tenant=? AND task=? AND digest=?",
            (canonical({"title": "HELLO"}), TENANT, TASK, ref))
        with self.assertRaises(RelayError) as caught:
            store.get(TENANT, TASK, ref)
        self.assertIn("integrity failure", str(caught.exception))
        # Restore the payload, then tamper with the stored size instead.
        store.db.execute(
            "UPDATE artifacts SET payload=?, size_bytes=? WHERE tenant=? AND task=? AND digest=?",
            (canonical({"title": "hello"}), 999, TENANT, TASK, ref))
        with self.assertRaises(RelayError) as caught:
            store.get(TENANT, TASK, ref)
        self.assertIn("metadata mismatch", str(caught.exception))


class ExpiryTests(unittest.TestCase):
    def test_expired_artifact_is_rejected_and_other_scopes_are_unaffected(self):
        store = fresh_store()
        self.addCleanup(store.close)
        expired = store.put_with_meta(TENANT, TASK, {"old": 1}, expires_at=0)
        live = store.put_with_meta(TENANT, TASK, {"new": 1},
                                   expires_at=4102444800)  # 2100-01-01
        other = store.put_with_meta(TENANT, "task-b", {"other": 1}, expires_at=0)
        with self.assertRaises(RelayError) as caught:
            store.get(TENANT, TASK, expired["digest"])
        self.assertIn("artifact expired", str(caught.exception))
        self.assertEqual(store.get(TENANT, TASK, live["digest"]), {"new": 1})
        with self.assertRaises(RelayError):
            store.get(TENANT, "task-b", other["digest"])

    def test_purge_expired_is_scoped_and_keeps_referenced_objects(self):
        store = fresh_store()
        self.addCleanup(store.close)
        dead = store.put_with_meta(TENANT, TASK, {"dead": 1}, expires_at=0)
        kept = store.put_with_meta(TENANT, TASK, {"kept": 1})
        # The state stores the same content, so it references the kept
        # artifact's digest; expire it afterwards via SQL to simulate an
        # object that became expired after being referenced.
        store.create_state(TENANT, TASK, "state-1", {"kept": 1})
        store.db.execute(
            "UPDATE artifacts SET expires_at=0 WHERE tenant=? AND task=? AND digest=?",
            (TENANT, TASK, kept["digest"]))
        store.put_with_meta(TENANT, "task-b", {"dead-b": 1}, expires_at=0)
        self.assertEqual(store.purge_expired(TENANT, TASK), 1)
        self.assertEqual(store.scope_info(TENANT, TASK)["artifact_count"], 1)
        with self.assertRaises(RelayError):
            store.get(TENANT, TASK, dead["digest"])
        self.assertEqual(store.scope_info(TENANT, "task-b")["artifact_count"], 1)

    def test_expiry_is_a_one_way_door_for_that_digest(self):
        store = fresh_store()
        self.addCleanup(store.close)
        ref = store.put_with_meta(TENANT, TASK, {"old": 1}, expires_at=0)
        # Re-storing the same content returns the same ref but cannot
        # silently revive the record: the stored expiry stays 0.
        again = store.put_with_meta(TENANT, TASK, {"old": 1},
                                    expires_at=4102444800)
        self.assertEqual(again["digest"], ref["digest"])
        with self.assertRaises(RelayError) as caught:
            store.get(TENANT, TASK, ref["digest"])
        self.assertIn("artifact expired", str(caught.exception))


class LimitTests(unittest.TestCase):
    def test_over_limit_artifact_is_rejected(self):
        store = fresh_store()
        self.addCleanup(store.close)
        with self.assertRaises(RelayError):
            store.put(TENANT, TASK, {"blob": "x" * 1_048_576})

    def test_scope_quotas_are_enforced(self):
        store = fresh_store(max_artifacts_per_scope=2, max_scope_bytes=64)
        self.addCleanup(store.close)
        store.put(TENANT, TASK, {"a": 1})
        store.put(TENANT, TASK, {"b": 2})
        with self.assertRaises(RelayError) as caught:
            store.put(TENANT, TASK, {"c": 3})
        self.assertIn("artifact limit exceeded", str(caught.exception))
        # A duplicate put of an existing object is idempotent, not a new charge.
        self.assertEqual(store.put(TENANT, TASK, {"a": 1}), digest({"a": 1}))
        tiny = fresh_store(max_artifacts_per_scope=100, max_scope_bytes=10)
        self.addCleanup(tiny.close)
        with self.assertRaises(RelayError) as caught:
            tiny.put(TENANT, TASK, {"a": "1234567890"})  # 18 canonical bytes
        self.assertIn("byte limit exceeded", str(caught.exception))


class IdempotencyAndRecoveryTests(unittest.TestCase):
    def test_duplicate_put_is_idempotent(self):
        store = fresh_store()
        self.addCleanup(store.close)
        first = store.put(TENANT, TASK, {"x": 1})
        second = store.put(TENANT, TASK, {"x": 1})
        self.assertEqual(first, second)
        self.assertEqual(store.scope_info(TENANT, TASK)["artifact_count"], 1)

    def test_interrupted_transaction_recovers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "store.db")
            store = Store(path)
            self.addCleanup(store.close)
            ref = store.put(TENANT, TASK, {"before": 1})
            try:
                with store.transaction():
                    store._put(TENANT, TASK, {"during": 2})
                    raise RuntimeError("simulated crash")
            except RuntimeError:
                pass
            # The interrupted put left nothing behind; the earlier object is intact.
            self.assertEqual(store.get(TENANT, TASK, ref), {"before": 1})
            self.assertEqual(store.scope_info(TENANT, TASK)["artifact_count"], 1)
            # A second connection sees the same committed state.
            other = sqlite3.connect(path)
            try:
                rows = other.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0]
            finally:
                other.close()
            self.assertEqual(rows, 1)


class NoExecutionTests(unittest.TestCase):
    def test_url_content_is_inert_data_never_fetched(self):
        store = fresh_store()
        self.addCleanup(store.close)
        value = {"url": "http://127.0.0.1:9/never", "command": "rm -rf /"}
        ref = store.put(TENANT, TASK, value)
        self.assertEqual(store.get(TENANT, TASK, ref), value)

    def test_store_never_imports_pickle_or_network_code(self):
        source = (Path(__file__).resolve().parents[1] / "relaypatch" / "store.py"
                  ).read_text(encoding="utf-8")
        for token in ("pickle", "urllib", "requests", "socket", "subprocess",
                      "eval(", "exec(", "os.system"):
            self.assertNotIn(token, source)


class ScopedStoreTests(unittest.TestCase):
    def test_bound_scope_cannot_be_swapped_per_call(self):
        store = fresh_store()
        self.addCleanup(store.close)
        scoped = store.bind(Scope(TENANT, TASK))
        ref = scoped.put({"x": 1})
        self.assertEqual(scoped.get(ref), {"x": 1})
        other = store.bind(Scope(TENANT, "task-b"))
        with self.assertRaises(RelayError):
            other.get(ref)
        with self.assertRaises(RelayError):
            store.bind(("tenant-a", "task-a"))  # not a Scope: no trusted context

    def test_pre_w02_database_migrates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "legacy.db")
            db = sqlite3.connect(path)
            db.executescript(
                "CREATE TABLE artifacts (tenant TEXT, task TEXT, digest TEXT,"
                " payload BLOB NOT NULL, PRIMARY KEY (tenant, task, digest));")
            payload = canonical({"legacy": 1})
            db.execute("INSERT INTO artifacts VALUES (?, ?, ?, ?)",
                       (TENANT, TASK, digest({"legacy": 1}), payload))
            db.commit()
            db.close()
            store = Store(path)
            self.addCleanup(store.close)
            self.assertEqual(store.get(TENANT, TASK, digest({"legacy": 1})),
                             {"legacy": 1})
            info = store.get_with_meta(TENANT, TASK, digest({"legacy": 1}))
            self.assertEqual(info["ref"]["size_bytes"], len(payload))
            self.assertEqual(info["ref"]["media_type"], "application/json")


if __name__ == "__main__":
    unittest.main()
