#!/usr/bin/env python3
"""Generate artifacts/W12/live3_preregistration.json.

Freezes the RP-W12-20261128-live3 experiment BEFORE any live3 run
(04 §5): task list hash, cluster split, frozen models and routes,
frozen prompt v2, new seed, repeats, non-inferiority bound, formal N,
primary comparisons, the openai-arm inheritance from live2, and the
cost-guard outcome. A later change to any of these is a new experiment
version, not a silent edit.

live3 differs from live2 in two frozen respects, both decided by Sam
(2026-11-28 ~16:14 GMT, "换吧 最好能直接继承"):
  1. The openai arm is INHERITED from live2 (48,876 records carried
     into live3_runs.jsonl with provenance.carried_from == "live2");
     it is not re-run. Model, endpoint, prompt, task list, conditions
     and repeats are verbatim identical for those keys; only the seed
     changes (20261128 -> 20261129, job order only), and the carried
     records' offline fields are verified identical under the live3
     offline reference (0 mismatches over 48,876 records).
  2. The deepseek arm is NOT inherited and re-runs all 122,490 jobs
     on the free WorkBuddy relay (bare id deepseek-v4.1-flash, $0),
     because live2's 41,990 deepseek records were official-API calls
     and a different serving path cannot be mixed under one "deepseek"
     label. The official DeepSeek API is never called in live3.

The freeze itself spends nothing. Run once from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W12/make_live3_preregistration.py
"""
from __future__ import annotations

import datetime
import json
import platform
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))
sys.path.insert(0, str(ROOT / "artifacts" / "W12"))

from bench.live import PRICE_TABLES, SYSTEM_PROMPT, prompt_hash  # noqa: E402
from generate_live2_tasks import list_sha256  # noqa: E402

OUT = ROOT / "artifacts" / "W12" / "live3_preregistration.json"
TASKS_JSON = ROOT / "artifacts" / "W12" / "live2_tasks.json"
RUNS3_JSONL = ROOT / "artifacts" / "W12" / "results" / "live3_runs.jsonl"
RUNS2_JSONL = ROOT / "artifacts" / "W12" / "results" / "live2_runs.jsonl"
PROXY_CHECK = ROOT / "artifacts" / "W12" / "proxy_check.json"
SEED = 20261129


def main() -> int:
    tasks = json.loads(TASKS_JSON.read_text(encoding="utf-8"))
    clusters: dict[str, dict[str, int]] = {}
    for task in tasks:
        clusters.setdefault(task["cluster"], {"calibration": 0, "holdout": 0})
        clusters[task["cluster"]][task["split"]] += 1
    jobs = len(tasks) * 6 * 3 * 2
    assert jobs == 244980, jobs
    assert list_sha256(tasks) == (
        "sha256:221045bf9907f000e6085fa3a038b925a067864ece457eaa71b02dd3262549a8"), \
        list_sha256(tasks)
    assert clusters == {"protocol": {"calibration": 2917, "holdout": 972},
                        "structured": {"calibration": 1944, "holdout": 972}}, \
        clusters
    assert prompt_hash() == (
        "sha256:15f8712106715bcb7baf4c5d583caa36bbc02f60f8bb6876c0158fbfbf40dace"), \
        prompt_hash()
    # -- inheritance: count the carried set from the frozen files ------
    carried_keys: set[str] = set()
    carried_spent = Decimal("0")
    carried_family_spent = {"protocol": Decimal("0"), "structured": Decimal("0")}
    carried_family_calls = {"protocol": 0, "structured": 0}
    for line in RUNS3_JSONL.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        assert record.get("provider") == "openai"
        assert record.get("provenance", {}).get("carried_from") == "live2"
        assert record.get("experiment_id") == "RP-W12-20261128-live2"
        carried_keys.add(record["key"])
        family = "protocol" if record["task_id"].startswith("P") else "structured"
        for attempt in record.get("attempts", []):
            if attempt.get("outcome") == "success" and attempt.get("priced_usd"):
                amount = Decimal(attempt["priced_usd"])
                carried_spent += amount
                carried_family_spent[family] += amount
                carried_family_calls[family] += 1
    assert len(carried_keys) == 48876, len(carried_keys)
    assert carried_spent == Decimal("4.5853060"), carried_spent
    # DeepSeek records left in live2 (not carried).
    n_deepseek_live2 = 0
    for line in RUNS2_JSONL.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        if json.loads(line).get("provider") == "deepseek":
            n_deepseek_live2 += 1
    assert n_deepseek_live2 == 41990, n_deepseek_live2
    # -- expected live3 total: carried openai means x remaining jobs --
    remaining = {"protocol": 70002 - 31236, "structured": 52488 - 17640}
    expected_openai = carried_spent + sum(
        Decimal(remaining[f]) * carried_family_spent[f] / carried_family_calls[f]
        for f in ("protocol", "structured"))
    assert Decimal("12.0") < expected_openai < Decimal("12.3"), expected_openai
    # -- relay verification (fresh check, proxy_check.json) -------------
    proxy = json.loads(PROXY_CHECK.read_text(encoding="utf-8"))
    bare_call = proxy["call_deepseek-v4.1-flash"]
    assert proxy["health"]["status"] == 200
    assert bare_call["status"] == 200
    assert bare_call["credit"] == 0
    reset_at = datetime.datetime.fromtimestamp(
        int(bare_call["usage"]["quota"]["reset_at"]),
        datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    result = {
        "schema_version": "relaypatch.handoff/0.1",
        "experiment_id": "RP-W12-20261128-live3",
        "generated_by": "artifacts/W12/make_live3_preregistration.py",
        "checked_on": "2026-11-28",
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_sha": None,
        "git_note": ("no git repository covers this work; the frozen "
                     "reference is the task-list hash below, not a commit"),
        "amends": ("artifacts/W12/live2_preregistration.json (frozen; "
                   "this is a new experiment version, not an edit of it)"),
        "authorization": {
            "source": "Sam, RelayPatch side chat, 2026-11-28 ~16:14 GMT",
            "words": "换吧 最好能直接继承",
            "prior_authorization": ("Sam, 2026-11-26: '没有预算 跑就完了' "
                                    "— no budget cap — still in force"),
            "interpretation": ("Inherit the live2 progress: carry the "
                               "openai arm (same model, endpoint, prompt, "
                               "tasks) into live3 without re-running it, "
                               "and re-run the deepseek arm on the free "
                               "WorkBuddy relay instead of topping up the "
                               "official DeepSeek account (balance CNY "
                               "67.64 vs ~$26.50 still needed)."),
        },
        "task_list_sha256": list_sha256(tasks),
        "task_list": "artifacts/W12/live2_tasks.json",
        "task_list_note": (
            "Same task list as live2 (not regenerated): "
            "relaypatch.canonical.digest cannot hash this list "
            "(canonical() caps a single JSON value at 1,048,576 bytes / "
            "4,096 items; the list is ~4.17 MB / 6,805 items). The hash "
            "uses the same byte serialization via hashlib "
            "(generate_live2_tasks.list_sha256); on the frozen 28 it "
            "agrees with canonical.digest (sha256:08518282b2609...)."),
        "tasks": len(tasks),
        "clusters": clusters,
        "information_permissions": ("all conditions receive the same task "
                                    "object, history, contract and "
                                    "required_fields; no condition sees "
                                    "another condition's output or the "
                                    "holdout labels during calibration"),
        "conditions": ["B0_single_agent", "B1_native_handoff",
                       "B2_native_cache", "B3_rule_reference",
                       "B5_relaypatch", "naive_full_history"],
        "teaching_only": ["naive_full_history"],
        "unsupported_conditions": ["B6_native_token_kv",
                                   "B7_heterogeneous"],
        "not_run_conditions": ["B4_leanctx"],
        "versions": {
            "relaypatch_bench": "W12 offline bench, live3 sample (no "
                                "release version; code frozen by "
                                "task-list hash)",
            "scorer": ("bench.compare.score_structured (template "
                       "dispatch; frozen 28 resolved via _FROZEN_TEMPLATE, "
                       "branch bodies unchanged) + "
                       "verification.StructuredVerifier (deterministic)"),
            "model": None,
            "model_note": ("no live model in the offline expansion; the "
                           "live arms are frozen below"),
        },
        "frozen_models": {
            "openai": "gpt-6-luna",
            "deepseek": "deepseek-v4.1-flash",
        },
        "frozen_routes": {
            "openai": ("direct official API (openai SDK default base "
                       "URL); unchanged from live2"),
            "deepseek": ("WorkBuddy reverse proxy on Sam's PC, "
                         "http://100.94.215.83:5390/v1, reached through "
                         "the 3130 tunnel proxy; authenticated with the "
                         "WorkBuddy relay key, NOT the official DeepSeek "
                         "key. The official DeepSeek API is never called "
                         "in live3. The 'deepseek' label in live3 refers "
                         "to the model id deepseek-v4.1-flash as served "
                         "by the relay, not to the official "
                         "deepseek-flash endpoint live2 used."),
        },
        "relay_verification": {
            "checked_at_utc": proxy["checked_at_utc"],
            "health": {"status": proxy["health"]["status"],
                       "body": proxy["health"]["body"]},
            "models": {"status": proxy["models"]["status"],
                       "count": proxy["models"]["count"],
                       "bare_id_listed": proxy["models"]["bare_id_listed"],
                       "opencode_free_listed":
                           proxy["models"]["opencode_free_listed"]},
            "bare_id_call": {
                "status": bare_call["status"],
                "latency_s": bare_call["latency_s"],
                "returned_model": bare_call["returned_model"],
                "usage_tokens": bare_call["usage"],
                "credit": bare_call["credit"],
                "quota_percent": bare_call["usage"]["quota"]["percent"],
                "quota_reset_at_utc": reset_at},
            "risks": [
                "The relay runs on Sam's PC: if the PC is off, the "
                "deepseek arm cannot reach it. The runner waits rather "
                "than failing; the watchdog only does liveness checks.",
                "The bare id deepseek-v4.1-flash is NOT in the relay's "
                "/v1/models list (81 models at the check; the list "
                "rotates), but real calls return 200 OK with credit 0 "
                "— verified 2026-11-07, 2026-11-25, 2026-11-28 01:26, "
                "16:09 and 16:22 GMT. If the bare id stops working "
                "mid-run, stop the deepseek arm and report back; do "
                "NOT switch ids (switching ids is another frozen-design "
                "change).",
                "The free window ends ~2026-11-30 (Qoder Nov 23-30 "
                "free week). If the run is still going then and the "
                "route stops being free, stop the deepseek arm and "
                "report back.",
            ],
        },
        "inheritance": {
            "openai_carried_records": len(carried_keys),
            "openai_carried_from": "live2",
            "openai_carried_from_experiment": "RP-W12-20261128-live2",
            "openai_carried_spent_usd": format(carried_spent, "f"),
            "openai_carried_dataset": "artifacts/W12/results/live3_runs.jsonl",
            "openai_carried_provenance": ("each carried record carries "
                                          "provenance.carried_from == "
                                          "\"live2\"; its experiment_id "
                                          "stays \"RP-W12-20261128-live2\" "
                                          "because the call was made under "
                                          "live2. The live3 dataset is "
                                          "self-contained."),
            "openai_config_identical": ("model gpt-6-luna, direct "
                                        "official API, prompt v2 "
                                        "(system_prompt_sha256 below), "
                                        "task list (hash below), "
                                        "conditions, repeats: verbatim "
                                        "identical between live2 and live3 "
                                        "for the carried keys."),
            "seed_change": ("live2 seed 20261128 -> live3 seed 20261129. "
                            "The seed changes only the per-task "
                            "condition-order shuffle (job order), never a "
                            "per-job input, prompt, or score. Verified: "
                            "all 48,876 carried records' offline fields "
                            "(bytes_sent, bytes_total, cache_hit_bytes, "
                            "completeness) are identical under the live3 "
                            "offline reference (0 mismatches; "
                            "artifacts/W12/verify_live3_carried.py), and "
                            "every carried key is a valid live3 job key."),
            "deepseek_not_carried": {
                "live2_deepseek_records_left_behind": n_deepseek_live2,
                "reason": ("live2's deepseek records were official-API "
                           "calls (deepseek-flash); live3's deepseek arm "
                           "is a different serving path (relay, "
                           "deepseek-v4.1-flash, $0). Behaviour measured "
                           "on different serving paths cannot be mixed "
                           "under one 'deepseek' label, so all 122,490 "
                           "live3 deepseek jobs run fresh on the relay. "
                           "The live2 deepseek records stay in live2's "
                           "INCONCLUSIVE partial-sample record."),
            },
        },
        "limitations_disclosed": [
            "The openai arm's holdout data was collected under live2, "
            "and some of its results were observed before live3 was "
            "frozen. The decision to switch the deepseek route is "
            "unrelated to the openai results, and no design, threshold, "
            "prompt, or selection was tuned on them. Disclosed here, "
            "not hidden.",
            "live2's deepseek arm (official API) and live3's deepseek "
            "arm (relay) are not the same arm: cross-version deepseek "
            "comparisons are not valid as same-arm comparisons.",
            "live2 as a whole stays an INCONCLUSIVE partial sample "
            "(90,866 records); none of its data enters the live3 "
            "aggregation except the carried openai records listed "
            "above, which are part of the live3 dataset by design.",
        ],
        "seed": SEED,
        "repeats_per_task": 3,
        "jobs_planned": jobs,
        "cache_strata": ["cold (repeat 1, empty cache)",
                         "hot (repeats 2-3, warmed cache)"],
        "non_inferiority_bound_pp": 2,
        "alpha_one_sided": "0.05",
        "power": "0.80",
        "formal_n": 6805,
        "formal_n_note": ("04 §6 conservative recomputation from the "
                          "live1 run: Wilson upper bound on the observed "
                          "paired disagreement rate, B5 vs B1 "
                          "(8/28 tasks disagreed, Wilson upper 0.440, "
                          "N = 6,805). This experiment IS the formal "
                          "sample."),
        "exclusion_rules": ("a run is excluded only if the harness "
                            "itself errors; excluded runs are listed with "
                            "their reason, never silently dropped"),
        "holdout_rule": ("no threshold, model, prompt, or selection is "
                         "tuned on the holdout split; a change after "
                         "seeing holdout results is a new experiment "
                         "version"),
        "primary_comparisons": ["B5_relaypatch vs B1_native_handoff",
                                "B2_native_cache vs B1_native_handoff",
                                "B3_rule_reference vs B1_native_handoff"],
        "prompt": {
            "version": 2,
            "system_prompt": SYSTEM_PROMPT,
            "system_prompt_sha256": prompt_hash(),
            "user_evidence": ("canonical JSON of {\"objective\", "
                              "\"material\", \"answer_fields\"}; \"material\" "
                              "is exactly the payload "
                              "bench.baselines.strategies.build_payload "
                              "returns for that condition"),
            "response_format": {"type": "json_object"},
        },
        "prices": {
            "tables": {
                "openai": PRICE_TABLES["openai"],
                "deepseek_proxy_free": {
                    "provider": "deepseek",
                    "model": "deepseek-v4.1-flash",
                    "currency": "USD",
                    "effective_from": "2026-11-28",
                    "source": ("WorkBuddy relay verification "
                               "artifacts/W12/proxy_check.json: real call "
                               "200 OK, credit 0"),
                    "unit": "per_token",
                    "rates": {"input": "0", "cached_input": "0",
                              "output": "0"},
                },
            },
            "rates_unit": ("per_token (W06 price_usage convention). The "
                           "relay table is all-zero because the relay "
                           "charges 0 credits per call (verified by real "
                           "calls); it is a measured zero, not an "
                           "unknown. OpenAI source prices quoted per 1M "
                           "tokens, divided by 1,000,000: $0.10/$0.01/"
                           "$0.50."),
            "checked_on": "2026-11-28",
            "sources": {
                "openai": "https://platform.openai.com/docs/pricing",
                "deepseek_proxy": "artifacts/W12/proxy_check.json",
            },
            "invoice": "unknown until the providers bill it; never 0",
            "unknown_costs": ["cache_storage", "cache_write", "cpu",
                              "gpu", "network", "invoice"],
        },
        "cost_guard": {
            "guard_usd": "100",
            "estimate": format(expected_openai, "f"),
            "estimate_method": ("per-cell mix-aware, from the carried "
                                "live2 openai means: carried spent "
                                "$4.5853060 + remaining 38,766 protocol "
                                "jobs at $0.0000659588/call + remaining "
                                "34,848 structured jobs at $0.0001431416/"
                                "call; deepseek $0 (122,490 jobs at the "
                                "relay's measured credit-0 price). "
                                "Expected live3 total ~$12.13 (openai "
                                "only)."),
            "guard_passed": True,
            "live_run_blocked": False,
            "guards_enforced": [
                "(a) once >=1,000 jobs are done, every 100 jobs: the "
                "per-cell mix-aware extrapolated total (spent + "
                "remaining jobs per (family, provider) cell at their "
                "live3 measured means) > $100 stops the run.",
                "(b) once >=1,000 priced calls exist, every 100 priced "
                "calls: the trailing-1,000-call mean > 2x the expected "
                "mean for that window's actual (family, provider) "
                "composition stops the run. A window whose expected "
                "mean is $0 (all deepseek) has an undefined ratio and "
                "cannot trip (b); guard (a) is the backstop.",
            ],
            "measured_cross_check": {
                "live2_openai_spent_usd": "4.5853060",
                "live2_openai_calls": 48876,
                "live2_openai_protocol_mean_usd_per_call": "0.0000659588",
                "live2_openai_structured_mean_usd_per_call": "0.0001431416",
                "remaining_openai_jobs": 73614,
                "remaining_deepseek_jobs": 122490,
                "deepseek_price_usd_per_call": "0",
                "note": ("The $12.13 expectation is a measured-data "
                         "extrapolation, not a worst-case bound. The "
                         "$100 line is enforced on actual spend by the "
                         "guards above; a trip stops the run and is "
                         "reported, it does not silently continue."),
            },
        },
        "verdict_rule": ("INCONCLUSIVE unless live quality and live cost "
                         "are both measured on the formal sample; "
                         "thresholds are never relaxed after the fact; "
                         "repeats are not independent samples"),
        "model_calls_performed": 0,
        "model_calls_performed_note": ("New calls made under live3 only. "
                                       "The 48,876 carried openai calls "
                                       "were performed under live2 and are "
                                       "recorded in the inheritance "
                                       "section, not here."),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({"output": str(OUT),
                      "experiment_id": result["experiment_id"],
                      "task_list_sha256": result["task_list_sha256"],
                      "tasks": result["tasks"],
                      "seed": result["seed"],
                      "carried_openai_records": len(carried_keys),
                      "expected_total_usd": format(expected_openai, "f"),
                      "cost_guard_passed": result["cost_guard"]["guard_passed"],
                      "live_run_blocked": False},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
