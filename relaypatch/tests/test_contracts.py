"""W01: versioned records (relaypatch.handoff/0.1) and cross-implementation vectors.

The vectors in contracts/test_vectors.json carry their expected canonical
bytes and digests, filled by artifacts/W01/fill_vectors.py with the standard
library only. Every test below recomputes from those recorded values, so a
second implementation in another language can run the same vectors.
"""
from __future__ import annotations

import copy
import hashlib
import json
import unittest
from pathlib import Path

from relaypatch import RelayError, canonical, digest
from relaypatch.canonical import (
    SCHEMA_VERSION,
    _decimal_string,
    decode,
    envelope_v0_to_v01,
    exact_projection_contract,
    receipt_to_v01,
    validate_artifact_ref,
    validate_artifact_ref_content,
    validate_capability,
    validate_envelope_v01,
    validate_receipt,
    validate_task_contract,
)
from relaypatch.runtime import validate_envelope

VECTORS_PATH = Path(__file__).resolve().parents[1] / "contracts" / "test_vectors.json"
VECTORS = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))["vectors"]
BY_ID = {vector["id"]: vector for vector in VECTORS}

VALIDATORS = {
    "artifact_ref": validate_artifact_ref,
    "receipt": validate_receipt,
    "capability": validate_capability,
    "envelope": validate_envelope_v01,
    "task_contract": validate_task_contract,
}

EMPTY_DIGEST = "sha256:44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"


def valid_artifact_ref() -> dict:
    return {"schema_version": SCHEMA_VERSION, "digest": EMPTY_DIGEST,
            "media_type": "application/json", "size_bytes": 2, "logical_version": 0}


def valid_contract() -> dict:
    return exact_projection_contract("fix-bug", "Fix the reported defect",
                                     ["title", "status"])


class VectorTests(unittest.TestCase):
    def test_vectors_file_has_at_least_twelve(self):
        self.assertGreaterEqual(len(VECTORS), 12)

    def test_key_order_does_not_change_digest(self):
        first, second = BY_ID["key-order-a"], BY_ID["key-order-b"]
        self.assertEqual(first["expected_digest"], second["expected_digest"])
        self.assertEqual(digest(first["input"]), digest(second["input"]))

    def test_canonical_vectors_match_recorded_bytes_and_digest(self):
        for vector in VECTORS:
            if vector["kind"] not in ("canonical", "record-ok"):
                continue
            with self.subTest(vector=vector["id"]):
                self.assertEqual(canonical(vector["input"]),
                                 vector["expected_canonical"].encode("utf-8"))
                self.assertEqual(digest(vector["input"]), vector["expected_digest"])
                # Independent recompute: the recorded canonical string alone,
                # hashed with the standard library, must give the recorded digest.
                recomputed = "sha256:" + hashlib.sha256(
                    vector["expected_canonical"].encode("utf-8")).hexdigest()
                self.assertEqual(recomputed, vector["expected_digest"])

    def test_canonical_error_vectors(self):
        for vector in VECTORS:
            if vector["kind"] != "canonical-error":
                continue
            with self.subTest(vector=vector["id"]), self.assertRaises(RelayError) as caught:
                canonical(vector["input"])
            self.assertIn(vector["expected_error"], str(caught.exception))

    def test_decode_error_vectors(self):
        for vector in VECTORS:
            if vector["kind"] != "decode-error":
                continue
            with self.subTest(vector=vector["id"]), self.assertRaises(RelayError) as caught:
                decode(vector["raw"])
            self.assertIn(vector["expected_error"], str(caught.exception))

    def test_record_error_vectors(self):
        for vector in VECTORS:
            if vector["kind"] != "record-error":
                continue
            with self.subTest(vector=vector["id"]), self.assertRaises(RelayError) as caught:
                if vector["validate"] == "artifact_ref_content":
                    validate_artifact_ref_content(vector["input"], vector["content"])
                else:
                    VALIDATORS[vector["validate"]](vector["input"])
            self.assertIn(vector["expected_error"], str(caught.exception))

    def test_record_ok_vectors(self):
        for vector in VECTORS:
            if vector["kind"] != "record-ok":
                continue
            with self.subTest(vector=vector["id"]):
                self.assertEqual(VALIDATORS[vector["validate"]](copy.deepcopy(vector["input"])),
                                 vector["input"])

    def test_money_is_a_decimal_string(self):
        vector = BY_ID["money-decimal"]
        self.assertEqual(_decimal_string(vector["input"]), vector["expected_amount"])
        for bad in (0.2, "NaN", "-1", "1e31"):
            with self.subTest(bad=bad), self.assertRaises(RelayError):
                _decimal_string(bad)


class TaskContractTests(unittest.TestCase):
    def test_exact_projection_contract_is_valid(self):
        contract = valid_contract()
        self.assertEqual(validate_task_contract(contract), contract)
        self.assertEqual(contract["acceptance"]["validator"], "exact_projection/v1")
        self.assertEqual(contract["budget"], {"amount": "0", "currency": "USD"})

    def test_contract_rejects_missing_field_float_budget_and_bad_deadline(self):
        contract = valid_contract()
        missing = copy.deepcopy(contract)
        del missing["objective"]
        with self.assertRaises(RelayError):
            validate_task_contract(missing)
        float_budget = copy.deepcopy(contract)
        float_budget["budget"] = {"amount": 0.2, "currency": "USD"}
        with self.assertRaises(RelayError):
            validate_task_contract(float_budget)
        bad_deadline = copy.deepcopy(contract)
        bad_deadline["deadline"] = "2026-13-01T00:00:00Z"
        with self.assertRaises(RelayError):
            validate_task_contract(bad_deadline)
        bad_ref = copy.deepcopy(contract)
        bad_ref["artifact_requirements"] = [dict(valid_artifact_ref(), digest="bad")]
        with self.assertRaises(RelayError):
            validate_task_contract(bad_ref)


class ReceiptAndCapabilityTests(unittest.TestCase):
    def test_receipt_upgrade_adds_only_schema_version(self):
        store_receipt = {"tenant": "tenant-a", "task": "task-a", "receiver": "receiver-a",
                         "epoch": "epoch-1", "request_id": "request-1",
                         "source_digest": EMPTY_DIGEST, "fields": ["title"],
                         "materialized_digest": EMPTY_DIGEST,
                         "meaning": "available_not_understood"}
        upgraded = receipt_to_v01(store_receipt)
        self.assertEqual(upgraded["schema_version"], SCHEMA_VERSION)
        self.assertEqual({k: v for k, v in upgraded.items() if k != "schema_version"},
                         store_receipt)
        with self.assertRaises(RelayError):
            receipt_to_v01(dict(store_receipt, meaning="understood"))

    def test_capability_portable_usable_and_native_not(self):
        portable = {"schema_version": SCHEMA_VERSION, "mode": "portable_json",
                    "compatible": True, "implemented": True, "usable": True,
                    "reason": "portable JSON is implemented", "missing_or_invalid": [],
                    "mismatches": []}
        self.assertEqual(validate_capability(portable), portable)
        latent = {"schema_version": SCHEMA_VERSION, "mode": "latent",
                  "compatible": None, "implemented": False, "usable": False,
                  "reason": "no evaluation record exists", "missing_or_invalid": ["task"],
                  "mismatches": []}
        self.assertEqual(validate_capability(latent), latent)
        impossible = dict(portable, mode="kv_cache", compatible=False, usable=True)
        with self.assertRaises(RelayError):
            validate_capability(impossible)


class EnvelopeV01Tests(unittest.TestCase):
    def valid_envelope(self) -> dict:
        contract = valid_contract()
        return {"schema_version": SCHEMA_VERSION, "event_id": "event-1",
                "parent_event_id": None, "task_id": "task-a", "root_task_id": "root-a",
                "lineage_id": "lineage-a", "kind": "task.offer",
                "sender_id": "sender-a", "receiver_id": "receiver-a",
                "receiver_epoch": 0, "idempotency_key": "key-1",
                "contract_ref": digest(contract), "artifact_refs": [valid_artifact_ref()],
                "requested_mode": "portable", "max_repairs": 2}

    def test_envelope_v01_validates_and_rejects_unknown_kind(self):
        envelope = self.valid_envelope()
        self.assertEqual(validate_envelope_v01(envelope), envelope)
        bad = dict(envelope, kind="task.teleport")
        with self.assertRaises(RelayError):
            validate_envelope_v01(bad)
        extra = dict(envelope, surprise=1)
        with self.assertRaises(RelayError):
            validate_envelope_v01(extra)

    def test_v0_envelope_maps_only_with_host_supplied_fields(self):
        v0 = {"protocol": "relaypatch/0", "contract": "exact_projection/v1",
              "tenant": "tenant-a", "task": "task-a", "handoff_id": "handoff-1",
              "idempotency_key": "key-1", "source": "sender-a",
              "receiver": "receiver-a", "artifact_digest": EMPTY_DIGEST,
              "epoch": "epoch-1", "request_id": "request-1", "required_fields": ["title"]}
        # The old runtime still accepts its own envelope unchanged.
        self.assertEqual(validate_envelope(v0)["protocol"], "relaypatch/0")
        contract = valid_contract()
        mapped = envelope_v0_to_v01(v0, contract_ref=digest(contract),
                                    root_task_id="root-a", lineage_id="lineage-a",
                                    receiver_epoch=0, kind="task.offer")
        self.assertEqual(validate_envelope_v01(mapped), mapped)
        self.assertEqual(mapped["event_id"], "handoff-1")
        self.assertEqual(mapped["artifact_refs"][0]["digest"], EMPTY_DIGEST)
        with self.assertRaises(RelayError):
            envelope_v0_to_v01(dict(v0, protocol="relaypatch/9"),
                               contract_ref=digest(contract), root_task_id="root-a",
                               lineage_id="lineage-a", receiver_epoch=0, kind="task.offer")


if __name__ == "__main__":
    unittest.main()
