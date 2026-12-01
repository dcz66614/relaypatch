"""W09 live-probe integration test.

Runs the real probe against OpenAI and DeepSeek and asserts all five
steps pass with provider-reported usage. SKIPPED unless explicitly
enabled: the suite must never spend money by default.

Enable with real keys (one per provider, same env gates as the probe):
    RELAYPATCH_LIVE_PROBE=1 RELAYPATCH_PROBE_AUTHORIZED=1 \\
    RELAYPATCH_PROBE_BUDGET_USD=1 RELAYPATCH_PROBE_API_KEY=<key> \\
    python -m unittest discover -s tests.integration -v
Expected spend is a fraction of a cent per provider; the probe itself
enforces the budget cap and refuses without all three gates.
"""
from __future__ import annotations

import os
import unittest

from relaypatch.adapters.probe import PROBE_MODELS, gates, probe

PROBE_ENABLED = os.environ.get("RELAYPATCH_LIVE_PROBE") == "1"


@unittest.skipUnless(PROBE_ENABLED, "live probe is opt-in (RELAYPATCH_LIVE_PROBE=1)")
class LiveProbeTests(unittest.TestCase):
    def test_both_providers_probe_end_to_end(self):
        missing = gates()["missing"]
        self.assertEqual(missing, [], "probe gates not satisfied: " + str(missing))
        for provider in PROBE_MODELS:
            with self.subTest(provider=provider):
                result = probe(provider)
                self.assertEqual(result["status"], "PROBED")
                self.assertEqual(result["configured_model"], PROBE_MODELS[provider])
                steps = result["steps"]
                self.assertEqual(steps["text_completion"]["text"], "PONG")
                self.assertEqual(steps["timeout"]["outcome"], "failed_as_expected")
                self.assertEqual(steps["timeout"]["error"], "timeout")
                self.assertEqual(steps["authentication_error"]["outcome"],
                                 "failed_as_expected")
                self.assertEqual(steps["authentication_error"]["error"],
                                 "authentication_error")
                usage = steps["usage_saved"]["normalized_usage"]
                self.assertGreater(usage["input_total"], 0)
                self.assertGreater(usage["output_total"], 0)
                self.assertEqual(steps["structured_result_failure"]["live_parse"],
                                 {"word": "PONG"})
                self.assertEqual(
                    steps["structured_result_failure"]["malformed_input_rejected"]
                    ["outcome"], "failed_as_expected")


if __name__ == "__main__":
    unittest.main()
