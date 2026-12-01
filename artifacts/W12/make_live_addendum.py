"""Generate artifacts/W12/live_preregistration_addendum.json.

The frozen preregistration (preregistration.json) is never modified.
This addendum records everything the live arm adds: Sam's
authorization, the frozen live models, the price tables, the frozen
prompt (with its hash, computed here from bench.live so it cannot be
hand-copied wrong), the live scoring rule, and the cost guard. Changing
any of it after the first live call is a new experiment version (04 §5).
"""
from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from bench.live import PRICE_TABLES, SYSTEM_PROMPT, prompt_hash  # noqa: E402

OUT = ROOT / "artifacts" / "W12" / "live_preregistration_addendum.json"


def main() -> int:
    prereg = json.loads(
        (ROOT / "artifacts" / "W12" / "preregistration.json").read_text(
            encoding="utf-8"))
    addendum = {
        "schema_version": "relaypatch.handoff/0.1",
        "experiment_id": "RP-W12-20261125",
        "generated_by": "artifacts/W12/make_live_addendum.py",
        "checked_on": "2026-11-26",
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "amends": "artifacts/W12/preregistration.json (frozen; this file only adds the live arm)",
        "authorization": {
            "source": "Sam, RelayPatch side chat, 2026-11-26 20:11 GMT",
            "words": "没有预算 跑就完了 gpt还是用6luna",
            "interpretation": ("No budget cap is set by Sam; run the live "
                               "arm to completion. OpenAI model is "
                               "gpt-6-luna. DeepSeek model stays "
                               "deepseek-flash (W09). The $20 pre-run "
                               "estimate guard below is the runner's own "
                               "stop rule from the task brief, not a Sam "
                               "cap: if the pre-run estimate exceeds $20, "
                               "stop and report before spending."),
        },
        "frozen": {
            "task_list_sha256": prereg["task_list_sha256"],
            "tasks": 28,
            "repeats_per_task": 3,
            "seed": 20261125,
            "conditions": prereg["conditions"],
            "providers": {
                "openai": {"model": "gpt-6-luna", "adapter": "OpenAICompatibleAdapter (W09)",
                           "model_verified": "live /v1/models 2026-11-25"},
                "deepseek": {"model": "deepseek-flash", "adapter": "OpenAICompatibleAdapter (W09)",
                             "model_verified": "official docs model DeepSeek-V4.1-Flash-1017"},
            },
            "temperature": ("not set by the adapter; the provider default "
                            "applies. Recorded as such; the 3 repeats per "
                            "task capture sampling variation."),
            "non_inferiority_bound_pp": 2,
            "alpha_one_sided": "0.05",
            "power": "0.80",
            "formal_n_planning": 1546,
            "formal_n_note": ("04 §6 planning figure at paired disagreement "
                              "~0.10; the live verdict recomputes formal N "
                              "from the observed paired disagreement rate "
                              "and its Wilson upper bound."),
        },
        "prompt": {
            "version": 2,
            "system_prompt": SYSTEM_PROMPT,
            "system_prompt_sha256": prompt_hash(),
            "user_evidence": ("canonical JSON of {\"objective\", \"material\", "
                              "\"answer_fields\"}; \"material\" is exactly "
                              "the payload "
                              "bench.baselines.strategies.build_payload "
                              "returns for that condition — the same bytes "
                              "the offline run measured; \"answer_fields\" "
                              "is the task's output schema (field names "
                              "only, never values)."),
            "response_format": {"type": "json_object"},
            "prompt_history": (
                "v1 was used for an 8-call pilot (2026-11-26 ~20:20 UTC, "
                "$0.004346, both providers, P01+S01 x B1+B5). The pilot "
                "showed the v1 prompt measured field-name guessing, not "
                "material delivery: the model reported \"S01_tax_gbp\": "
                "\"24.00\" (the tax, under the task id) instead of "
                "\"gross\": \"144.00\", and for B5 echoed the whole items "
                "list nested under \"material\" instead of extracting flat "
                "fields. v2 names the answer schema and the flat format "
                "(including how to read the compiled items list). The "
                "schema is identical for every condition, so no condition "
                "is favoured; a condition whose material lacks a listed "
                "field still fails. The 8 pilot records were discarded "
                "(live_runs.jsonl and live_costs.sqlite3 deleted) as "
                "non-comparable; the pilot spend is recorded in "
                "artifacts/W12/live.md, not in the formal run totals. "
                "The formal run uses v2 throughout; any further prompt "
                "change is a new experiment version."),
        },
        "scoring_rule": {
            "judge": "none; no LLM judges any answer",
            "structured": ("score_structured(task, {\"object\": answer}) must "
                           "pass AND StructuredVerifier.verify(expected, "
                           "answer) must pass. Both components are recorded "
                           "per run."),
            "protocol": ("the shared control op (control_ops.run_control_op) "
                         "must pass AND StructuredVerifier.verify("
                         "required_material_values, answer) must pass."),
            "scorer_failure": ("an answer the deterministic scorer cannot "
                               "judge (e.g. a float where the record "
                               "requires a decimal string) is a failed run "
                               "with a named error, never a crash and never "
                               "a guess."),
        },
        "prices": {
            "tables": PRICE_TABLES,
            "rates_unit": ("per_token (W06 price_usage convention: token "
                           "counts multiply the rate directly). Source "
                           "prices are quoted per 1M tokens and divided by "
                           "1,000,000 here: openai $0.10/$0.01/$0.50, "
                           "deepseek peak $0.30/$0.006/$1.20, off-peak "
                           "$0.15/$0.003/$0.60."),
            "checked_on": "2026-11-26",
            "sources": {
                "openai": "https://platform.openai.com/docs/pricing (plus five independent sources, all $0.10/$0.01/$0.50)",
                "deepseek": "https://api-docs.deepseek.com/quick_start/pricing (crawled 2026-11-26 20:15 UTC)",
            },
            "deepseek_slots": ("peak 01:00-04:00 and 06:00-10:00 UTC Mon-Fri "
                               "excl. Chinese public holidays; off-peak is "
                               "half. No Chinese public holiday falls in the "
                               "run window."),
            "reserve_rule": ("every request reserves its worst case before "
                             "sending (16,384 input + 32,768 output tokens "
                             "at peak rates) and settles on actual usage; a "
                             "timeout settles unknown_outcome and stays held."),
            "cost_guard_usd": "20",
            "cost_guard_note": ("pre-run estimate at peak rates must be "
                                "<= $20 before any spend; above that, stop "
                                "and report."),
            "invoice": "unknown until the providers bill it; never 0",
            "unknown_costs": ["cache_storage", "cache_write", "cpu", "gpu",
                              "network", "invoice"],
        },
        "resume": ("every completed run is appended to "
                   "artifacts/W12/results/live_runs.jsonl at once; a rerun "
                   "skips (provider, task, condition, repeat) keys already "
                   "present, never re-spending."),
        "errors": {
            "authentication_error": "stop that provider's arm at once; never retry the same credential",
            "rate_limited": "respect Retry-After; at most 2 retries per job, then record failed; 5 consecutive transport failures stop the arm",
            "timeout": "at most 1 retry per job; a timeout settles unknown_outcome",
            "systematic_error": "stop the affected arm, keep completed samples, record the reason",
        },
        "verdict_rule": ("INCONCLUSIVE unless live quality and live cost "
                         "are both measured on the formal sample "
                         "(recomputed formal N, conservative bound). "
                         "Thresholds are never relaxed after the fact; "
                         "repeats are not independent samples."),
        "model_calls_performed": 0,
    }
    rendered = json.dumps(addendum, ensure_ascii=False, indent=2)
    if "sk-" in rendered:
        raise SystemExit("key material detected; refusing to write")
    OUT.write_text(rendered + "\n", encoding="utf-8")
    print(json.dumps({"addendum": str(OUT),
                      "system_prompt_sha256": prompt_hash(),
                      "task_list_sha256": prereg["task_list_sha256"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
