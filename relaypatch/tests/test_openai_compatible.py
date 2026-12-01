"""W09: OpenAI-compatible adapter (openai + deepseek), offline tests.

Every test is deterministic and offline: no network, no model calls,
no keys, no spend. The live probe itself is recorded in
artifacts/W09/live_request_evidence.json, not here.
"""
from __future__ import annotations

import unittest

from relaypatch import RelayError, Unsupported
from relaypatch.adapters.base import PROVIDERS, map_error
from relaypatch.adapters.capabilities import capability_record
from relaypatch.adapters.openai_compatible import (
    _translate_usage,
    parse_structured,
)
from relaypatch.adapters.probe import estimate_cost, gates


class RegistryTests(unittest.TestCase):
    def test_deepseek_is_a_registered_provider(self):
        self.assertIn("deepseek", PROVIDERS)
        record = capability_record(
            "deepseek", sdk="openai", sdk_version="3.57.0",
            declared={"text": True, "tools": True, "usage": True,
                      "timeout": True, "model_id": True, "session": None},
            probed={}, checked_on="2026-11-24",
            source="https://api-docs.deepseek.com/api/create-chat-completion")
        self.assertEqual(record["sdk"], "openai")
        self.assertEqual(record["native"],
                         {"accepts_token_ids": False, "accepts_embeddings": False,
                          "imports_kv": False})


class ParseTests(unittest.TestCase):
    def test_parse_structured_ok_and_failure(self):
        self.assertEqual(parse_structured('{"word": "PONG"}'), {"word": "PONG"})
        with self.assertRaises(RelayError):
            parse_structured("not json {")
        with self.assertRaises(RelayError):
            parse_structured('["not", "an", "object"]')
        with self.assertRaises(RelayError):
            parse_structured("")

    def test_translate_usage_openai_and_deepseek_shapes(self):
        openai_usage = {"prompt_tokens": 20, "completion_tokens": 3, "total_tokens": 23,
                        "prompt_tokens_details": {"cached_tokens": 12, "audio_tokens": 0},
                        "completion_tokens_details": {"reasoning_tokens": 0,
                                                      "accepted_prediction_tokens": 0,
                                                      "rejected_prediction_tokens": 0}}
        translated = _translate_usage(openai_usage)
        self.assertEqual((translated["input_tokens"], translated["output_tokens"],
                          translated["cached_tokens"], translated["reasoning_tokens"]),
                         (20, 3, 12, 0))
        self.assertEqual(translated["provider_usage"], openai_usage)
        deepseek_usage = {"prompt_tokens": 18, "completion_tokens": 5, "total_tokens": 23,
                          "prompt_cache_hit_tokens": 18, "prompt_cache_miss_tokens": 0,
                          "completion_tokens_details": {"reasoning_tokens": 2}}
        translated = _translate_usage(deepseek_usage)
        self.assertEqual((translated["input_tokens"], translated["output_tokens"],
                          translated["cached_tokens"], translated["reasoning_tokens"]),
                         (18, 5, 18, 2))
        with self.assertRaises(RelayError):
            _translate_usage({"prompt_tokens": 5})
        with self.assertRaises(RelayError):
            _translate_usage("not an object")

    def test_error_mapping_covers_probe_codes(self):
        self.assertEqual(map_error(401, "Incorrect API key")["code"], "authentication_error")
        self.assertFalse(map_error(401, "Incorrect API key")["retry_allowed"])
        self.assertEqual(map_error(None, "Request timed out")["code"], "timeout")
        self.assertEqual(map_error(429, "Rate limit")["code"], "rate_limited")
        self.assertEqual(map_error(500, "Server error")["code"], "server_error")


class CostEstimateTests(unittest.TestCase):
    def test_estimate_cost_is_bounded_and_decimal(self):
        usage = {"input_total": 100, "cached_tokens": 40, "output_total": 10,
                 "reasoning_tokens": 0, "billable_output": 10}
        openai_cost = estimate_cost("openai", usage)
        # gpt-6-luna list rates: (60 * 0.10 + 40 * 0.01 + 10 * 0.50) / 1M
        self.assertEqual(openai_cost, "0.0000114")
        deepseek_cost = estimate_cost("deepseek", usage)
        # (60 * 0.30 + 40 * 0.006 + 10 * 1.20) / 1M = 0.00003024
        self.assertEqual(deepseek_cost, "0.00003024")
        with self.assertRaises(KeyError):
            estimate_cost("anthropic", usage)


class AdapterImportTests(unittest.TestCase):
    def test_adapter_requires_sdk_only_at_construction(self):
        # Importing the module works without the SDK installed; only
        # constructing an adapter needs it. Without the SDK, construction
        # raises Unsupported (not ImportError); with it, construction
        # succeeds without any network call.
        from relaypatch.adapters.openai_compatible import OpenAICompatibleAdapter
        try:
            import openai  # noqa: F401
            has_sdk = True
        except ImportError:
            has_sdk = False
        if has_sdk:
            adapter = OpenAICompatibleAdapter(
                {"provider": "openai", "model": "gpt-4o-mini",
                 "timeout_seconds": 60, "api_key_version": "probe"},
                api_key="sk-test-key")
            self.assertEqual(adapter.provider, "openai")
        else:
            with self.assertRaises(Unsupported):
                OpenAICompatibleAdapter(
                    {"provider": "openai", "model": "gpt-4o-mini",
                     "timeout_seconds": 60, "api_key_version": "probe"},
                    api_key="sk-test-key")
        with self.assertRaises(RelayError):
            OpenAICompatibleAdapter(
                {"provider": "openai", "model": "gpt-4o-mini",
                 "timeout_seconds": 60, "api_key_version": "probe"},
                api_key="has whitespace")


if __name__ == "__main__":
    unittest.main()
