"""W03: versioned top-level deltas with compare-and-swap application.

Every test is deterministic and offline: fixed values, no network, no
model calls, no GPU. Concurrency is tested with two real SQLite
connections on one file; the winner may vary, but exactly one delta must
win and the loser must fail closed with no partial effect.
"""
from __future__ import annotations

import copy
import os
import tempfile
import threading
import unittest

from relaypatch import RelayError, Store, canonical, digest
from relaypatch.delta import apply_delta, build_delta, current_base, validate_delta

BASE = {"title": "draft", "status": "open", "count": 1, "tags": ["a", "b"]}


class DeltaTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.addCleanup(self.store.close)
        self.store.create_state("tenant-a", "task-a", "doc", copy.deepcopy(BASE))

    def base(self):
        return current_base(self.store, "tenant-a", "task-a", "doc")

    def test_happy_path_set_and_delete(self):
        base = self.base()
        delta = build_delta(base["value"],
                            [{"op": "set", "field": "status", "value": "done"},
                             {"op": "delete", "field": "count"}],
                            ["title"], base_digest=base["digest"], base_version=base["version"])
        self.assertEqual(validate_delta(delta), delta)
        result = apply_delta(self.store, "tenant-a", "task-a", "doc", delta)
        self.assertEqual(result["version"], 1)
        self.assertEqual(result["digest"], delta["expected_result_digest"])
        self.assertEqual(result["size_bytes"],
                         len(canonical({"title": "draft", "status": "done", "tags": ["a", "b"]})))
        self.assertEqual(result["previous_size_bytes"], base["size_bytes"])
        value = self.store.get("tenant-a", "task-a", result["digest"])
        self.assertEqual(value, {"title": "draft", "status": "done", "tags": ["a", "b"]})

    def test_build_rejects_a_guessed_base(self):
        base = self.base()
        with self.assertRaises(RelayError):
            build_delta(base["value"], [{"op": "set", "field": "status", "value": "done"}],
                        [], base_digest="sha256:" + "0" * 64, base_version=base["version"])

    def test_stale_base_and_replay_fail_closed(self):
        base = self.base()
        first = build_delta(base["value"], [{"op": "set", "field": "count", "value": 2}],
                            [], base_digest=base["digest"], base_version=0)
        apply_delta(self.store, "tenant-a", "task-a", "doc", first)
        # Same delta again: the base no longer matches, so this is a replay.
        with self.assertRaises(RelayError) as caught:
            apply_delta(self.store, "tenant-a", "task-a", "doc", first)
        self.assertIn("stale delta base", str(caught.exception))
        self.assertEqual(self.store.state("tenant-a", "task-a", "doc")["version"], 1)
        self.assertEqual(self.store.get("tenant-a", "task-a",
                                        self.store.state("tenant-a", "task-a", "doc")["digest"])["count"], 2)

    def test_out_of_order_delta_is_rejected(self):
        base = self.base()
        future = build_delta(base["value"], [{"op": "set", "field": "count", "value": 9}],
                             [], base_digest=base["digest"], base_version=0)
        future = dict(future, base_version=5, result_version=6)
        with self.assertRaises(RelayError) as caught:
            apply_delta(self.store, "tenant-a", "task-a", "doc", future)
        self.assertIn("stale delta base", str(caught.exception))
        self.assertEqual(self.store.state("tenant-a", "task-a", "doc")["version"], 0)

    def test_wrong_expected_result_digest_leaves_state_untouched(self):
        base = self.base()
        delta = build_delta(base["value"], [{"op": "set", "field": "count", "value": 2}],
                            [], base_digest=base["digest"], base_version=0)
        tampered = dict(delta, expected_result_digest=digest({"count": 999}))
        with self.assertRaises(RelayError) as caught:
            apply_delta(self.store, "tenant-a", "task-a", "doc", tampered)
        self.assertIn("delta result digest mismatch", str(caught.exception))
        self.assertEqual(self.store.state("tenant-a", "task-a", "doc"),
                         {"version": 0, "digest": base["digest"]})

    def test_protected_field_duplicate_operation_and_invalid_delete(self):
        base = self.base()
        with self.assertRaises(RelayError):
            build_delta(base["value"], [{"op": "set", "field": "title", "value": "changed"}],
                        ["title"], base_digest=base["digest"], base_version=0)
        with self.assertRaises(RelayError):
            build_delta(base["value"], [{"op": "set", "field": "count", "value": 2},
                                        {"op": "delete", "field": "count"}],
                        [], base_digest=base["digest"], base_version=0)
        with self.assertRaises(RelayError):
            build_delta(base["value"], [{"op": "delete", "field": "missing"}],
                        [], base_digest=base["digest"], base_version=0)
        with self.assertRaises(RelayError):
            build_delta(base["value"], [], [], base_digest=base["digest"], base_version=0)

    def test_implicit_array_edit_is_not_expressible(self):
        base = self.base()
        for bad_field in ("tags[0]", "tags.0", "tags/0"):
            with self.subTest(field=bad_field), self.assertRaises(RelayError):
                build_delta(base["value"], [{"op": "set", "field": bad_field, "value": "c"}],
                            [], base_digest=base["digest"], base_version=0)
        with self.assertRaises(RelayError):
            build_delta(base["value"],
                        [{"op": "set", "field": "tags", "value": ["c"], "index": 0}],
                        [], base_digest=base["digest"], base_version=0)

    def test_set_replaces_a_whole_array(self):
        base = self.base()
        delta = build_delta(base["value"], [{"op": "set", "field": "tags", "value": ["c"]}],
                            [], base_digest=base["digest"], base_version=0)
        apply_delta(self.store, "tenant-a", "task-a", "doc", delta)
        value = self.store.get("tenant-a", "task-a", delta["expected_result_digest"])
        self.assertEqual(value["tags"], ["c"])

    def test_unknown_version_extra_field_and_bad_result_version(self):
        base = self.base()
        delta = build_delta(base["value"], [{"op": "set", "field": "count", "value": 2}],
                            [], base_digest=base["digest"], base_version=0)
        with self.assertRaises(RelayError):
            validate_delta(dict(delta, schema_version="relaypatch.handoff/9.9"))
        with self.assertRaises(RelayError):
            validate_delta(dict(delta, surprise=1))
        with self.assertRaises(RelayError):
            validate_delta(dict(delta, result_version=3))

    def test_float_value_and_non_object_base_are_rejected(self):
        base = self.base()
        with self.assertRaises(RelayError):
            build_delta(base["value"], [{"op": "set", "field": "count", "value": 1.5}],
                        [], base_digest=base["digest"], base_version=0)
        with self.assertRaises(RelayError):
            build_delta(["not", "an", "object"],
                        [{"op": "set", "field": "count", "value": 2}],
                        [], base_digest=digest(["not", "an", "object"]), base_version=0)

    def test_no_effect_delta_is_rejected_without_a_write(self):
        base = self.base()
        delta = build_delta(base["value"], [{"op": "set", "field": "count", "value": 1}],
                            [], base_digest=base["digest"], base_version=0)
        with self.assertRaises(RelayError) as caught:
            apply_delta(self.store, "tenant-a", "task-a", "doc", delta)
        self.assertIn("delta has no effect", str(caught.exception))
        self.assertEqual(self.store.state("tenant-a", "task-a", "doc")["version"], 0)

    def test_delta_digest_is_stable_under_key_order(self):
        base = self.base()
        first = build_delta({"count": 1, "title": "draft"},
                            [{"op": "set", "field": "count", "value": 2}],
                            [], base_digest=digest({"count": 1, "title": "draft"}), base_version=0)
        second = build_delta({"title": "draft", "count": 1},
                             [{"op": "set", "field": "count", "value": 2}],
                             [], base_digest=digest({"title": "draft", "count": 1}), base_version=0)
        self.assertEqual(first["expected_result_digest"], second["expected_result_digest"])
        self.assertEqual(digest(first), digest(second))

    def test_current_base_is_the_exact_object_not_a_guess(self):
        base = self.base()
        self.assertEqual(base["value"], BASE)
        self.assertEqual(base["size_bytes"], len(canonical(BASE)))
        delta = build_delta(base["value"], [{"op": "set", "field": "count", "value": 5}],
                            [], base_digest=base["digest"], base_version=base["version"])
        result = apply_delta(self.store, "tenant-a", "task-a", "doc", delta)
        self.assertEqual(result["version"], 1)

    def test_concurrent_deltas_exactly_one_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "delta.db")
            setup = Store(path)
            setup.create_state("tenant-a", "task-a", "doc", {"a": 1})
            setup.close()
            outcomes: list[str] = []
            barrier = threading.Barrier(2)

            def run(value: int) -> None:
                # Each thread opens its own connection: a SQLite connection
                # created in one thread cannot be used in another.
                store = Store(path)
                try:
                    barrier.wait()
                    base = current_base(store, "tenant-a", "task-a", "doc")
                    delta = build_delta(base["value"],
                                        [{"op": "set", "field": "a", "value": value}],
                                        [], base_digest=base["digest"], base_version=0)
                    apply_delta(store, "tenant-a", "task-a", "doc", delta)
                    outcomes.append("ok")
                except RelayError:
                    outcomes.append("error")
                finally:
                    store.close()

            first_thread = threading.Thread(target=run, args=(2,))
            second_thread = threading.Thread(target=run, args=(3,))
            first_thread.start()
            second_thread.start()
            first_thread.join()
            second_thread.join()
            self.assertEqual(sorted(outcomes), ["error", "ok"])
            reader = Store(path)
            self.addCleanup(reader.close)
            final = reader.state("tenant-a", "task-a", "doc")
            self.assertEqual(final["version"], 1)
            self.assertIn(reader.get("tenant-a", "task-a", final["digest"])["a"], (2, 3))


if __name__ == "__main__":
    unittest.main()
