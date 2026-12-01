"""W07: offline full demo and command line.

Every test is deterministic and offline: fixed values, no network, no
model calls, no GPU. The wheel install itself is verified by
artifacts/W07/make_install_matrix.py, not here.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest

from relaypatch import RelayError
from relaypatch.cli import demo_full, main, packaged_data


class DemoFullTests(unittest.TestCase):
    def test_full_offline_path(self):
        report = demo_full()
        self.assertEqual(report["status"], "OFFLINE_VERIFIED")
        self.assertEqual(report["model_calls_performed"], 0)
        self.assertIsNone(report["model_answers"])
        self.assertIsNone(report["billing_and_model_tokens"])
        self.assertIsNone(report["provider_savings"])
        self.assertEqual(report["gpu"], "unmeasured")
        self.assertEqual(report["commercial_billing"], "unmeasured")
        self.assertTrue(report["task_contract_passed"])
        names = [step["name"] for step in report["steps"]]
        self.assertEqual(names, ["submit", "duplicate_ack", "deliver_and_complete",
                                 "session_restart", "bounded_repair", "cost_ledger"])
        ack = report["steps"][1]
        self.assertEqual((ack["acks_sent"], ack["ack_events"]), (100, 1))
        self.assertEqual(ack["state_after_duplicate_ack"], "OFFERED")
        self.assertEqual(ack["task_budget_used"], 0)
        repair = report["steps"][4]
        self.assertEqual((repair["repairs_used"], repair["passed"]), (1, True))
        scenarios = [entry["scenario"] for entry in report["rejections"]]
        self.assertEqual(scenarios, ["stale_delta", "stale_receiver_epoch",
                                     "missing_required_evidence",
                                     "required_field_missing"])
        self.assertGreater(report["audit"]["events"], 0)
        unmeasured = [entry for entry in report["cost_ledger"]["entries"]
                      if entry["basis"] == "unmeasured"]
        self.assertTrue(unmeasured)
        self.assertTrue(all(entry["value"] is None for entry in unmeasured))
        self.assertEqual(report["steps"][5]["empty_provider_usage_amount"], None)

    def test_demo_full_with_explicit_db_then_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "full.sqlite3")
            report = demo_full(path)
            self.assertEqual(report["status"], "OFFLINE_VERIFIED")
            self.assertTrue(os.path.isfile(path))
            self.assertEqual(main(["verify", "--db", path]), 0)
            with self.assertRaises(RelayError):
                demo_full(path)  # An existing database is refused, not overwritten.

    def test_main_commands(self):
        self.assertEqual(main(["demo"]), 0)
        self.assertEqual(main(["verify"]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "full.sqlite3")
            output = os.path.join(tmp, "full.json")
            self.assertEqual(main(["demo-full", "--db", path, "--output", output]), 0)
            with open(output, encoding="utf-8") as handle:
                self.assertEqual(json.load(handle)["status"], "OFFLINE_VERIFIED")
            self.assertEqual(main(["demo-full", "--db", path]), 2)  # Existing db.
            self.assertEqual(main(["verify", "--db", os.path.join(tmp, "missing.db")]), 2)

    def test_packaged_data_is_found_from_source(self):
        data = packaged_data()
        self.assertIn("envelope.json", data["contracts"])
        self.assertIn("delta.json", data["contracts"])
        self.assertIn("offline_demo.json", data["examples"])
        # W14: the W13 HTML report page ships in the wheel too; a *.json
        # only glob hid it from clean installs.
        self.assertIn("report.html", data["examples"])
        self.assertTrue(os.path.isdir(data["location"]))


if __name__ == "__main__":
    unittest.main()
