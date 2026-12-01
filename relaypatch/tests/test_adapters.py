"""W08 (offline preparation): adapter base contract, capability registry
and probe gates. Every test is deterministic and offline: no network, no
model calls, no keys, no spend. The probe itself is never executed here.
"""
from __future__ import annotations

import json
import os
import unittest
from unittest import mock

from relaypatch import RelayError, Unsupported
from relaypatch.adapters import (
    BaseAdapter,
    adapter_config,
    capability_record,
    clear,
    get,
    map_error,
    matrix,
    normalize_response,
    register,
    validate_request,
)
from relaypatch.adapters.probe import gates, main as probe_main


class BaseContractTests(unittest.TestCase):
    def test_config_validation(self):
        config = adapter_config("openai", "gpt-test", timeout_seconds=30,
                                api_key_version="key-v1")
        self.assertEqual((config["provider"], config["model"],
                          config["timeout_seconds"], config["max_retries"]),
                         ("openai", "gpt-test", 30, 0))
        # Only a version label for the credential is stored, never the key.
        self.assertNotIn("api_key", config)
        for bad in ({"provider": "unknown", "model": "m"},
                    {"provider": "openai", "model": "m", "timeout_seconds": 0},
                    {"provider": "openai", "model": "m", "timeout_seconds": -5},
                    {"provider": "openai", "model": "bad model!"}):
            with self.assertRaises(RelayError):
                adapter_config(**bad)

    def test_request_validation(self):
        request = validate_request({"system_prompt": "Be exact.",
                                    "user_evidence": {"limit_cents": 30000},
                                    "model": "gpt-test"})
        self.assertEqual(request["model"], "gpt-test")
        with self.assertRaises(RelayError):
            validate_request({"system_prompt": "Be exact.", "model": "gpt-test"})
        with self.assertRaises(RelayError):
            validate_request({"system_prompt": "", "user_evidence": {},
                              "model": "gpt-test"})

    def test_base_adapter_is_unsupported_until_implemented(self):
        adapter = BaseAdapter({"provider": "anthropic", "model": "claude-test"})
        self.assertEqual((adapter.provider, adapter.model),
                         ("anthropic", "claude-test"))
        with self.assertRaises(Unsupported):
            adapter.complete({"system_prompt": "x", "user_evidence": {},
                              "model": "claude-test"})
        record = adapter.capabilities()
        self.assertEqual(record["native"],
                         {"accepts_token_ids": False, "accepts_embeddings": False,
                          "imports_kv": False})
        self.assertEqual(record["probed"],
                         {"text": None, "tools": None, "usage": None,
                          "timeout": None, "model_id": None, "session": None})

    def test_normalize_response(self):
        raw = {"text": "approved", "usage": {"input_tokens": 10, "output_tokens": 4},
               "returned_model": "gpt-test-2026", "provider_request_id": "req-1"}
        result = normalize_response(raw, provider="openai", configured_model="gpt-test")
        self.assertEqual(result["resolved_revision"], "unknown")
        self.assertEqual(result["revision_visibility"], "unknown")
        self.assertEqual(result["raw_usage"], raw["usage"])
        self.assertEqual(result["normalized_usage"]["input_total"], 10)
        with self.assertRaises(RelayError):
            normalize_response({"usage": {}}, provider="openai",
                               configured_model="gpt-test")
        with self.assertRaises(RelayError):
            normalize_response({"text": "x"}, provider="openai",
                               configured_model="gpt-test")

    def test_error_mapping(self):
        auth = map_error(401, "Incorrect API key")
        self.assertEqual(auth["code"], "authentication_error")
        self.assertFalse(auth["retry_allowed"])
        self.assertEqual(auth["credential_status"], "invalid")
        self.assertEqual(map_error(408, "request timed out")["code"], "timeout")
        self.assertEqual(map_error(429, "slow down")["code"], "rate_limited")
        self.assertEqual(map_error(400, "bad request")["code"], "invalid_request")
        self.assertEqual(map_error(500, "boom")["code"], "server_error")
        self.assertEqual(map_error(None, "mystery")["code"], "unknown")


class CapabilityRegistryTests(unittest.TestCase):
    def setUp(self):
        clear()
        self.addCleanup(clear)

    def record(self, **overrides):
        values = {"provider": "openai", "sdk": "openai", "sdk_version": "1.0.0",
                  "declared": {"text": True, "tools": True, "usage": True,
                               "timeout": True, "model_id": True, "session": None},
                  "probed": {}, "checked_on": "2026-11-23",
                  "source": "https://platform.openai.com/docs/api-reference"}
        values.update(overrides)
        return capability_record(**values)

    def test_defaults_are_fail_closed(self):
        record = self.record()
        self.assertEqual(record["native"],
                         {"accepts_token_ids": False, "accepts_embeddings": False,
                          "imports_kv": False})
        self.assertEqual(record["probed"],
                         {"text": None, "tools": None, "usage": None,
                          "timeout": None, "model_id": None, "session": None})

    def test_probed_true_needs_evidence(self):
        with self.assertRaises(RelayError):
            self.record(probed={"text": True})
        record = self.record(probed={"text": True},
                             probe_evidence="sha256:probe-log-digest")
        self.assertTrue(record["probed"]["text"])

    def test_unknown_capability_and_conflict(self):
        with self.assertRaises(RelayError):
            self.record(declared={"teleport": True})
        register(self.record())
        self.assertEqual(get("openai")["sdk_version"], "1.0.0")
        self.assertEqual(matrix()[0]["provider"], "openai")
        with self.assertRaises(RelayError):
            register(self.record(sdk_version="2.0.0"))
        self.assertEqual(register(self.record())["sdk_version"], "1.0.0")
        with self.assertRaises(RelayError):
            get("gemini")


class ProbeGateTests(unittest.TestCase):
    def test_refuses_without_all_three_gates(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            check = gates()
            self.assertEqual(check["missing"], [
                "provider key (RELAYPATCH_PROBE_API_KEY is not set)",
                "explicit authorization (RELAYPATCH_PROBE_AUTHORIZED is not '1')",
                "probe budget above zero (RELAYPATCH_PROBE_BUDGET_USD is '0')"])
            self.assertEqual(probe_main(["--provider", "openai"]), 2)

    def test_key_never_appears_in_output(self):
        env = {"RELAYPATCH_PROBE_API_KEY": "sk-secret-never-log-this",
               "RELAYPATCH_PROBE_AUTHORIZED": "1",
               "RELAYPATCH_PROBE_BUDGET_USD": "5"}
        with mock.patch.dict(os.environ, env, clear=True):
            with mock.patch("sys.stdout") as stdout:
                self.assertEqual(probe_main(["--provider", "anthropic"]), 2)
            printed = "".join(call.args[0] for call in stdout.write.call_args_list)
            self.assertNotIn("sk-secret-never-log-this", printed)
            # W09: providers without a live adapter refuse before any SDK
            # check, still without ever printing the key.
            self.assertIn("no live adapter for anthropic", printed)


if __name__ == "__main__":
    unittest.main()
