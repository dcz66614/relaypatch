"""W05: session epoch and material delivery records.

Every test is deterministic and offline: fixed values, no network, no
model calls, no GPU.
"""
from __future__ import annotations

import os
import tempfile
import unittest

from relaypatch import RelayError, Store, canonical, digest
from relaypatch.materialize import (
    deliver,
    fragments_for,
    lifecycle_matrix,
    require_content,
    revalidate,
)
from relaypatch.session import (
    delivery as fetch_delivery,
)
from relaypatch.session import (
    provider_session,
    register_provider_session,
    rotate_provider_session,
    session_record,
)

SOURCE = {"limit_cents": 30000, "status": "approved"}
SYSTEM_V1 = digest({"system": "v1"})
SYSTEM_V2 = digest({"system": "v2"})
TEMPLATE_V1 = digest({"template": "v1"})
EMPTY_DIGEST = "sha256:44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"


class SessionRecordTests(unittest.TestCase):
    def test_revision_visibility_rules(self):
        ok = session_record(provider="acme", model_revision="unknown",
                            session_id="s-1", epoch="e1", request_id="r-1",
                            artifact_digest=EMPTY_DIGEST, fragments=[],
                            delivery="exact_projection", layer="submitted",
                            system_prompt_digest=SYSTEM_V1, template_digest=TEMPLATE_V1,
                            revision_visibility="unknown")
        self.assertEqual(ok["model_revision"], "unknown")
        # A closed revision must not carry a guessed revision.
        with self.assertRaises(RelayError):
            session_record(provider="acme", model_revision="model-2026-01",
                           session_id="s-1", epoch="e1", request_id="r-1",
                           artifact_digest=EMPTY_DIGEST, fragments=[],
                           delivery="exact_projection", layer="submitted",
                           system_prompt_digest=SYSTEM_V1, template_digest=TEMPLATE_V1,
                           revision_visibility="unknown")
        # A provider-reported revision must name the revision.
        with self.assertRaises(RelayError):
            session_record(provider="acme", model_revision="unknown",
                           session_id="s-1", epoch="e1", request_id="r-1",
                           artifact_digest=EMPTY_DIGEST, fragments=[],
                           delivery="exact_projection", layer="submitted",
                           system_prompt_digest=SYSTEM_V1, template_digest=TEMPLATE_V1,
                           revision_visibility="provider_reported")

    def test_register_rotate_and_rebind_rules(self):
        store = Store()
        self.addCleanup(store.close)
        first = register_provider_session(store, "demo", "review-change", "acme",
                                          "model-2026-01", "s-1", "e1")
        self.assertEqual(first["epoch"], "e1")
        again = register_provider_session(store, "demo", "review-change", "acme",
                                          "model-2026-01", "s-1", "e1")
        self.assertEqual(again, first)
        with self.assertRaises(RelayError):
            register_provider_session(store, "demo", "review-change", "acme",
                                      "model-2026-02", "s-1", "e1")
        rotated = rotate_provider_session(store, "demo", "review-change", "s-1", "e2")
        self.assertEqual(rotated["epoch"], "e2")
        self.assertEqual(provider_session(store, "demo", "review-change", "s-1")["epoch"], "e2")


class DeliverTests(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.addCleanup(self.store.close)
        self.ref = self.store.put("demo", "review-change", dict(SOURCE))
        self.epoch = self.store.new_epoch("demo", "review-change", "reviewer")
        register_provider_session(self.store, "demo", "review-change", "acme",
                                  "model-2026-01", "s-1", self.epoch)

    def base(self, **overrides):
        args = {"provider": "acme", "model_revision": "model-2026-01",
                "session_id": "s-1", "system_prompt_digest": SYSTEM_V1,
                "template_digest": TEMPLATE_V1}
        args.update(overrides)
        return args

    def test_exact_projection_records_fragments_and_receipt_meaning(self):
        result = deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                         "request-1", self.ref, ["limit_cents", "status"],
                         **self.base())
        self.assertEqual(result["layer"], "submitted")
        self.assertEqual(result["delivery"], "exact_projection")
        receipt = self.store.receipt("demo", "review-change", result["receipt_digest"])
        self.assertEqual(receipt["meaning"], "available_not_understood")
        encoded = canonical(result["content"])
        for fragment in result["fragments"]:
            field = fragment["field"]
            start, end = fragment["byte_range"]
            self.assertEqual(encoded[start:end],
                             canonical({field: result["content"][field]})[1:-1])
        stored = fetch_delivery(self.store, "demo", "review-change",
                                result["delivery_digest"])
        self.assertEqual(stored["layer"], "submitted")

    def test_full_context_and_projection_limits_are_separate(self):
        big = {f"field-{i:03d}": i for i in range(257)}
        big_ref = self.store.put("demo", "review-change", big)
        with self.assertRaises(RelayError):
            deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                    "request-1", big_ref, sorted(big),
                    **self.base())
        full = deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                       "request-2", big_ref, None, delivery="full_context",
                       **self.base())
        self.assertEqual(full["content"], big)
        self.assertEqual(full["fragments"],
                         [{"field": None, "byte_range": [0, len(canonical(big))]}])

    def test_hash_only_receiver_must_fetch_content(self):
        with self.assertRaises(RelayError) as caught:
            deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                    "request-1", EMPTY_DIGEST, ["limit_cents"],
                    **self.base())
        self.assertIn("fetch the actual content", str(caught.exception))
        with self.assertRaises(RelayError):
            require_content(self.store, "demo", "review-change", EMPTY_DIGEST)

    def test_cache_hit_and_not_provided_are_recorded_separately(self):
        hit = deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                      "request-1", self.ref, None, delivery="cache_hit", **self.base())
        self.assertEqual(hit["delivery"], "cache_hit")
        self.assertEqual(hit["layer"], "submitted")
        skipped = deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                          "request-2", self.ref, ["limit_cents"],
                          delivery="not_provided", **self.base())
        self.assertEqual(skipped["delivery"], "not_provided")
        self.assertEqual(skipped["layer"], "materialized")
        self.assertNotEqual(hit["delivery_digest"], skipped["delivery_digest"])

    def test_delivery_argument_mismatches_fail_closed(self):
        with self.assertRaises(RelayError):
            deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                    "request-1", self.ref, None, **self.base())
        with self.assertRaises(RelayError):
            deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                    "request-1", self.ref, ["limit_cents"], delivery="full_context",
                    **self.base())
        with self.assertRaises(RelayError):
            deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                    "request-1", self.ref, ["limit_cents"], delivery="teleport",
                    **self.base())

    def test_revalidate_after_change_requires_reinjection(self):
        result = deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                         "request-1", self.ref, ["limit_cents", "status"],
                         **self.base())
        ref = result["delivery_digest"]
        same = {"provider": "acme", "model_revision": "model-2026-01",
                "system_prompt_digest": SYSTEM_V1, "template_digest": TEMPLATE_V1,
                "epoch": self.epoch}
        self.assertEqual(revalidate(self.store, "demo", "review-change", ref, **same),
                         {"reusable": True, "reason": "delivery still valid for this request"})
        cases = [
            ({**same, "model_revision": "model-2026-02"}, "model revision changed"),
            ({**same, "system_prompt_digest": SYSTEM_V2}, "system prompt changed"),
            ({**same, "template_digest": digest({"template": "v2"})}, "template changed"),
            ({**same, "provider": "other"}, "provider changed"),
        ]
        for changed, reason in cases:
            self.assertEqual(revalidate(self.store, "demo", "review-change", ref, **changed),
                             {"reusable": False, "reason": reason})
        new_epoch = self.store.new_epoch("demo", "review-change", "reviewer")
        self.assertEqual(revalidate(self.store, "demo", "review-change", ref,
                                    **{**same, "epoch": new_epoch}),
                         {"reusable": False, "reason": "epoch rotated"})
        self.assertEqual(revalidate(self.store, "demo", "review-change", EMPTY_DIGEST, **same),
                         {"reusable": False, "reason": "delivery unknown"})

    def test_restart_keeps_delivery_and_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "session.db")
            first = Store(path)
            ref = first.put("demo", "review-change", dict(SOURCE))
            epoch = first.new_epoch("demo", "review-change", "reviewer")
            register_provider_session(first, "demo", "review-change", "acme",
                                      "model-2026-01", "s-1", epoch)
            result = deliver(first, "demo", "review-change", "reviewer", epoch,
                             "request-1", ref, ["limit_cents", "status"],
                             provider="acme", model_revision="model-2026-01",
                             session_id="s-1", system_prompt_digest=SYSTEM_V1,
                             template_digest=TEMPLATE_V1)
            first.close()
            second = Store(path)
            self.addCleanup(second.close)
            self.assertEqual(revalidate(second, "demo", "review-change",
                                        result["delivery_digest"], provider="acme",
                                        model_revision="model-2026-01",
                                        system_prompt_digest=SYSTEM_V1,
                                        template_digest=TEMPLATE_V1, epoch=epoch)["reusable"], True)
            matrix = lifecycle_matrix(second, "demo", "review-change", ref)
            self.assertTrue(matrix["stored"] and matrix["materialized"]
                            and matrix["submitted"] and matrix["continuable"])

    def test_lifecycle_matrix_progression(self):
        matrix = lifecycle_matrix(self.store, "demo", "review-change", EMPTY_DIGEST)
        self.assertEqual(matrix, {"artifact_digest": EMPTY_DIGEST, "stored": False,
                                  "materialized": False, "submitted": False,
                                  "continuable": True,
                                  "note": "A receipt proves material was available, not that a model understood it."})
        matrix = lifecycle_matrix(self.store, "demo", "review-change", self.ref)
        self.assertTrue(matrix["stored"])
        self.assertFalse(matrix["materialized"] or matrix["submitted"])
        deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                "request-1", self.ref, ["limit_cents"], delivery="not_provided",
                **self.base())
        matrix = lifecycle_matrix(self.store, "demo", "review-change", self.ref)
        self.assertTrue(matrix["materialized"])
        self.assertFalse(matrix["submitted"])
        deliver(self.store, "demo", "review-change", "reviewer", self.epoch,
                "request-2", self.ref, ["limit_cents"], **self.base())
        matrix = lifecycle_matrix(self.store, "demo", "review-change", self.ref)
        self.assertTrue(matrix["submitted"] and matrix["continuable"])

    def test_closed_revision_is_not_continuable(self):
        store = Store()
        self.addCleanup(store.close)
        ref = store.put("demo", "review-change", dict(SOURCE))
        register_provider_session(store, "demo", "review-change", "acme",
                                  "unknown", "s-closed", "e1",
                                  revision_visibility="unknown")
        matrix = lifecycle_matrix(store, "demo", "review-change", ref)
        self.assertTrue(matrix["stored"])
        self.assertFalse(matrix["continuable"])

    def test_fragments_for_full_context(self):
        self.assertEqual(fragments_for(SOURCE, None),
                         [{"field": None, "byte_range": [0, len(canonical(SOURCE))]}])


if __name__ == "__main__":
    unittest.main()
