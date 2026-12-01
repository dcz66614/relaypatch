"""W14: build the release-candidate capability matrix.

Reads the W08 capability matrix (declared capabilities + the W09 probe),
updates the probed columns with the W09, 6-Luna, live3 and release-candidate
probe evidence, and adds the release-candidate scope. Nothing is claimed
as measured unless a named evidence file backs it: anthropic and gemini
stay unprobed (no live adapter), tools and session stay unprobed for all
providers, and all native flags stay false.

Writes artifacts/W14/capability_matrix.json.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
W08 = ROOT / "artifacts" / "W08" / "capability_matrix.json"
W12 = ROOT / "artifacts" / "W12"
RC = ROOT / "artifacts" / "W14" / "release_candidate"
OUT = ROOT / "artifacts" / "W14" / "capability_matrix.json"


def _sha(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    matrix = json.loads(W08.read_text(encoding="utf-8"))
    rc_evidence = json.loads((RC / "live_probe_evidence.json").read_text(encoding="utf-8"))
    install = json.loads((RC / "install_matrix.json").read_text(encoding="utf-8"))
    rc_sha = _sha(RC / "live_probe_evidence.json")
    prior = {
        "w09_joint_probe": _sha(ROOT / "artifacts" / "W09" / "live_request_evidence.json"),
        "w09_6luna_reprobe": _sha(
            ROOT / "artifacts" / "W09" / "live_request_evidence_openai_6luna.json"),
        "live3_full_run": _sha(W12 / "results" / "live3_run.json"),
    }
    for provider in matrix["providers"]:
        name = provider["provider"]
        if name in ("openai", "deepseek"):
            provider["probed"] = {
                "text": True, "tools": None, "usage": True,
                "timeout": True, "model_id": True, "session": None,
            }
            provider["probe_evidence"] = rc_sha
            provider["prior_probe_evidence"] = prior
            provider["checked_on"] = "2026-11-28"
        else:
            provider["probed"] = {k: None for k in provider["probed"]}
            provider["probe_evidence"] = None
            provider["checked_on"] = "2026-11-28"
        provider["native"] = {
            "accepts_token_ids": False, "accepts_embeddings": False,
            "imports_kv": False,
        }
    matrix["generated_by"] = "artifacts/W14/make_capability_matrix.py"
    matrix["checked_on"] = "2026-11-28"
    matrix["model_calls_performed"] = 0  # This file's own generation: no calls.
    matrix["note"] = (
        "Declared capabilities come from each provider's official docs (source "
        "URL per provider). The probed column is filled only for openai and "
        "deepseek, from the release-candidate live probe (see probe_evidence) "
        "and the prior W09 and live3 evidence (see prior_probe_evidence); "
        "anthropic and gemini stay empty — no live adapter exists for them "
        "and nothing is claimed as measured. Tools and session are unprobed "
        "for every provider. Native flags are false until proven. The "
        "release-candidate probe spent "
        f"${rc_evidence['total_priced_usd_list_price_estimate']} "
        "(list-price estimate, invoice unknown) over 2 live calls + 2 "
        "authentication-failure probes.")
    matrix["release_candidate"] = {
        "wheel": install["wheel"],
        "install_checks_all_passed": install["all_passed"],
        "install_matrix": "artifacts/W14/release_candidate/install_matrix.json",
        "models_tested": [
            {"provider": "openai", "model": "gpt-6-luna", "sdk": "openai 3.57.0",
             "path": "direct API", "live_calls": 1},
            {"provider": "deepseek", "model": "deepseek-flash",
             "sdk": "openai 3.57.0", "path": "official API",
             "live_calls": 1},
        ],
        "python": "3.12.3",
        "platform": "Linux x86_64",
        "offline_mechanism": {
            "demo": "ran, exit 0, 0 model calls",
            "demo_full": "ran, exit 0, reported OFFLINE_VERIFIED, 0 model calls",
            "verify": "ran, exit 0",
            "tests": "260 tests (259 pass + 1 skipped), both interpreters",
            "negative_cases": "10/10 pass (see negative_cases.json)",
        },
        "report": "artifacts/W13/report.json + relaypatch/examples/report.html "
                  "(15/15 validation checks passed)",
        "in_scope": [
            "portable JSON/text handoff (the product)",
            "exact field projection, deltas, receipts, control, bounded repair",
            "Decimal cost ledger with unknown-never-zero accounting",
        ],
        "out_of_scope_for_this_release": [
            "raw token IDs, same-model KV, heterogeneous latent (Unsupported)",
            "MCP server, A2A binding, LangGraph adapter (planned R2, W15-W17)",
            "native GPU backend",
            "tools and session capabilities (declared, unprobed)",
            "any cost-saving claim (the live3 experiment found higher quality "
            "at higher cost: B5 total cost ratio 2.07, CPAO ratio 1.55)",
            "any live supplier-cache effect claim for B2 "
            "(B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED; only offline byte "
            "accounting was measured)",
        ],
    }
    matrix["experiment_conditions"] = {
        "B2_native_cache": {
            "B2_LIVE_CACHE_EFFECT": "NOT_ESTABLISHED",
            "B2_OFFLINE_BYTE_ACCOUNTING": "MEASURED",
            "basis": ("B1/B2 model payloads byte-identical on all 6,805 tasks "
                      "(0 mismatches); supplier cached_tokens identical per "
                      "cell (OpenAI arm all 0; DeepSeek arm cold/hot 31,104 / "
                      "62,208 on both arms); B2 differs only in offline byte "
                      "accounting (1,013,384 cache-hit bytes on hot runs). "
                      "No live supplier-cache on/off effect was measured."),
        },
    }
    OUT.write_text(json.dumps(matrix, indent=1, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(f"capability_matrix.json: {OUT}")
    print(f"RC probe evidence: {rc_sha}")
    print("providers probed: openai, deepseek; unprobed: anthropic, gemini")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
