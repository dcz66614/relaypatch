"""Live arm of the W12 bench (04_EVALUATION_PROTOCOL.md §2, §7, §12).

The offline harness (compare.py) measures transmission; this module
sends the same payloads to the real providers and scores what the
receiving model actually returns. The model only produces an answer:
every judgement is the deterministic scorer (compare.score_structured
plus verification.StructuredVerifier). No LLM is ever a judge, and no
judge call is made at all.

Frozen prompt, version 2 (recorded in
artifacts/W12/live_preregistration_addendum.json with its hash; the v1
prompt was replaced after an 8-call pilot, before the formal run, and
the pilot records were discarded as non-comparable — see the addendum's
prompt_history. Changing the prompt again after the formal run starts
is a new experiment version, 04 §5):
- the system prompt below, identical for every condition and provider;
- the user evidence is the canonical JSON of {"objective", "material",
  "answer_fields"}, where "material" is exactly the payload
  build_payload returns for that condition — the same bytes the
  offline run measured — and "answer_fields" is the task's output
  schema (field names only, never values).

Live scoring rule (frozen in the addendum):
- structured tasks: the model's flat JSON answer is scored as the
  received material — score_structured(task, {"object": answer}) must
  pass (all required material present with values the deterministic
  computation can use) AND StructuredVerifier.verify(expected, answer)
  must pass (the model reported the ground-truth values itself). Both
  components are recorded per run so a reader can decompose them.
- protocol tasks: the shared control op (control_ops.run_control_op,
  deterministic library code, same for every baseline) must pass AND
  StructuredVerifier.verify(required_material_values, answer) must
  pass — the receiver must hold every required field with its exact
  value. A condition whose material lacks a field cannot pass, because
  the model cannot invent the value: a missing field is a failure,
  never a silent drop.

Money (04 §7, §12): three columns, never merged. Raw provider usage
is kept verbatim per attempt; the priced column uses the tables below
at list prices (money_origin list_price_estimate); the invoice column
is unknown until the providers bill it. Every request reserves its
worst case before it is sent and settles on its actual usage; a
timeout settles unknown_outcome and the reservation stays held.
DeepSeek prices are peak/off-peak: the UTC slot of each attempt is
recorded and the applicable table is used for that attempt's actual
cost, while the reserve and the pre-run estimate always use peak.
"""
from __future__ import annotations

import datetime
from decimal import Decimal
from typing import Any

from bench.baselines.strategies import CONDITIONS, build_payload
from bench.compare import score_structured
from relaypatch.canonical import RelayError, canonical, digest
from relaypatch.usage import price_usage, validate_price_table
from relaypatch.verification import StructuredVerifier

LIVE_MODELS = {"openai": "gpt-6-luna", "deepseek": "deepseek-flash"}
LIVE_PROVIDERS = ("openai", "deepseek")

# Prompt version 2 (see the addendum's prompt_history for why v1 was
# replaced after an 8-call pilot). The v1 prompt told the model to
# "contain every delivered data field plus the answer fields the
# objective asks for" without naming either: the pilot showed the
# model guessing field names (it reported "S01_tax_gbp": "24.00" —
# the tax, under the task id — instead of "gross": "144.00") and, for
# the compiled B5 document, echoing the whole items list nested under
# "material" instead of extracting flat fields. Both failures measure
# field-name guessing and format guessing, not whether the material
# arrived. The v2 prompt therefore names the answer schema (the
# task's output field names — names only, never values; in production
# the receiver's contract specifies what to produce) and the flat
# format, including how to read the compiled items list. The schema
# is identical for every condition, so no condition is favoured; a
# condition whose material lacks a listed field still fails, because
# the model cannot invent the value.
SYSTEM_PROMPT = (
    "You are the receiving agent in a task handoff. "
    "The user message is a JSON object with three keys: \"objective\" "
    "(what the task asks for), \"material\" (the material delivered to "
    "you), and \"answer_fields\" (the field names your reply must "
    "contain). The material is either a flat JSON object of fields or "
    "a list of items; for a list, each item's data field name is in "
    "its source.field and its value is in its content. "
    "Reply with exactly one flat JSON object whose keys are exactly "
    "the answer_fields: copy each delivered field exactly with the "
    "same value, and compute the remaining fields from the material. "
    "Do not add explanations, do not nest the material, and do not "
    "add any text outside the JSON object. Do not invent a value for "
    "a field that was not delivered; leave absent fields out."
)


def answer_fields(task: dict[str, Any]) -> list[str]:
    """The output schema for one task: the fields the receiver must
    hold (required_material) plus the fields it must compute or
    report (the ground-truth keys). Names only, never values. For
    protocol tasks the expected outcome is the control op's, not the
    model's, so only the material fields are listed."""
    fields = list(task["required_material"])
    if task["kind"] == "structured":
        for key in task["expected"]:
            if key not in fields:
                fields.append(key)
    return fields

# List prices, expressed PER TOKEN — the W06 price_usage convention
# (its tables carry per-token rates, e.g. "0.000001", and multiply
# token counts directly; it never divides by 1M). Source prices are
# quoted per 1M tokens and divided by 1,000,000 here. OpenAI gpt-6-luna
# Standard, short context (<=272K input tokens; live prompts are
# ~1-2K): $0.10 input / $0.01 cached / $0.50 output per 1M — verified
# 2026-11-26 against OpenAI's pricing page and five independent
# sources. DeepSeek deepseek-flash: official Models & Pricing page,
# crawled 2026-11-26 20:15 UTC — peak $0.30 cache-miss input / $0.006
# cache-hit input / $1.20 output per 1M, off-peak exactly half.
# Cache-write charges are not in provider usage and stay unknown
# (never zero). A table written with per-1M rates here would price
# 1,000,000x too high — caught by the 2026-11-26 smoke test, which
# priced 212 input + 418 output tokens at $282.60 before this fix.
PRICE_TABLES = {
    "openai": {
        "provider": "openai", "model": "gpt-6-luna", "currency": "USD",
        "effective_from": "2026-11-26",
        "source": "https://platform.openai.com/docs/pricing",
        "unit": "per_token",
        "rates": {"input": "0.0000001", "cached_input": "0.00000001",
                  "output": "0.0000005"}},
    "deepseek_peak": {
        "provider": "deepseek", "model": "deepseek-flash", "currency": "USD",
        "effective_from": "2026-11-26",
        "source": "https://api-docs.deepseek.com/quick_start/pricing",
        "unit": "per_token",
        "rates": {"input": "0.0000003", "cached_input": "0.000000006",
                  "output": "0.0000012"}},
    "deepseek_off_peak": {
        "provider": "deepseek", "model": "deepseek-flash", "currency": "USD",
        "effective_from": "2026-11-26",
        "source": "https://api-docs.deepseek.com/quick_start/pricing",
        "unit": "per_token",
        "rates": {"input": "0.00000015", "cached_input": "0.000000003",
                  "output": "0.0000006"}},
}

# Worst-case bounds for one request's reservation (§12): the largest
# live prompt is ~2.5K tokens of material plus the fixed prompt, so
# 16,384 input tokens is >6x headroom; the answer is a small JSON echo,
# so 32,768 output tokens is >16x headroom. If an actual ever exceeded
# the reserve, settle() would refuse and the runner records a
# settlement failure instead of crashing.
RESERVE_INPUT_TOKENS = 16_384
RESERVE_OUTPUT_TOKENS = 32_768


def prompt_hash() -> str:
    """Digest of the frozen system prompt (recorded in the addendum)."""
    return digest({"system_prompt": SYSTEM_PROMPT})


def build_user_evidence(task: dict[str, Any], payload: Any) -> str:
    """The frozen user message: canonical JSON of objective + material
    + answer_fields. Deterministic, so identical (task, condition)
    prompts are byte-identical across repeats — the provider cache
    can hit."""
    return canonical({"objective": task["objective"],
                      "material": payload,
                      "answer_fields": answer_fields(task)}).decode("utf-8")


def deepseek_rate_slot(moment: datetime.datetime) -> str:
    """Peak or off-peak for a DeepSeek call at a UTC moment. Peak hours
    are 01:00-04:00 and 06:00-10:00 UTC, Monday-Friday, excluding
    Chinese public holidays; everything else is off-peak. No Chinese
    public holiday falls in the run window (2026-11-26/27), so the
    holiday exclusion does not change any slot in this run."""
    if moment.weekday() >= 5:
        return "off_peak"
    hour = moment.hour + moment.minute / 60.0
    if (1.0 <= hour < 4.0) or (6.0 <= hour < 10.0):
        return "peak"
    return "off_peak"


def price_table_for(provider: str, slot: str | None = None) -> dict[str, Any]:
    """The price table for one attempt's actual cost. OpenAI has one
    standard table; DeepSeek uses the slot's table (peak by default,
    which is also the reserve/estimate table)."""
    if provider == "openai":
        return dict(PRICE_TABLES["openai"])
    if provider == "deepseek":
        if slot == "off_peak":
            return dict(PRICE_TABLES["deepseek_off_peak"])
        return dict(PRICE_TABLES["deepseek_peak"])
    raise RelayError("unknown provider: " + provider)


def worst_case_reserve_usd(provider: str) -> str:
    """The §12 worst-case reserve for one request, priced at peak
    rates. Rates are per token (W06 convention), so the product is
    dollars directly. Returns a Decimal string."""
    table = validate_price_table(price_table_for(provider, "peak"))
    rates = table["rates"]
    amount = (Decimal(RESERVE_INPUT_TOKENS) * Decimal(rates["input"])
              + Decimal(RESERVE_OUTPUT_TOKENS) * Decimal(rates["output"]))
    return format(amount, "f")


def price_attempt(provider: str, normalized_usage: dict[str, Any],
                  slot: str | None = None) -> dict[str, Any]:
    """Price one attempt's provider-reported usage at the applicable
    list prices. The amount is a list-price estimate, never an invoice."""
    return price_usage(price_table_for(provider, slot), normalized_usage,
                       money_origin="list_price_estimate")


def score_live_answer(task: dict[str, Any], answer: dict[str, Any],
                      control: dict[str, Any] | None = None) -> dict[str, Any]:
    """Score one live answer deterministically. ``answer`` is the model's
    parsed flat JSON object. Returns the pass verdict with both
    components recorded. For protocol tasks ``control`` is the shared
    deterministic control-op outcome (run_control_op); for structured
    tasks it is ignored."""
    if task["kind"] == "structured":
        try:
            structured = score_structured(task, {"object": answer})
        except Exception as exc:  # noqa: BLE001 - a scorer failure is a
            # failed run with a named reason, never a crash: the answer
            # could not be judged deterministically (e.g. a float where
            # the record requires a decimal string, which canonical()
            # rejects by design).
            return {"passed": False, "structured": None, "verifier": None,
                    "control_passed": None, "error": "scorer_error: " + str(exc)}
        try:
            verifier = StructuredVerifier.verify(task["expected"], answer)
        except Exception as exc:  # noqa: BLE001 - same reason as above.
            return {"passed": False, "structured": structured,
                    "verifier": None, "control_passed": None,
                    "error": "verifier_error: " + str(exc)}
        return {"passed": bool(structured["passed"] and verifier["passed"]),
                "structured": structured, "verifier": verifier,
                "control_passed": None}
    required = list(task["required_material"])
    expected = {f: task["object"][f] for f in required if f in task["object"]}
    try:
        verifier = StructuredVerifier.verify(expected, answer)
    except Exception as exc:  # noqa: BLE001 - same reason as above.
        return {"passed": False, "structured": None, "verifier": None,
                "control_passed": bool(control["passed"]) if control is not None else None,
                "error": "verifier_error: " + str(exc)}
    control_passed = bool(control["passed"]) if control is not None else None
    return {"passed": bool(verifier["passed"] and control_passed),
            "structured": None, "verifier": verifier,
            "control_passed": control_passed}


def run_key(provider: str, task_id: str, condition: str, repeat: int) -> str:
    """The resume key for one live run: provider + task + condition +
    repeat. A run with this key already in live_runs.jsonl is skipped,
    never re-spent."""
    return provider + "|" + task_id + "|" + condition + "|" + str(repeat)


def contains_key_material(rendered: str) -> bool:
    """Fail-closed check for evidence text: any 'sk-' substring means
    possible key material and the text must not be written as-is."""
    return "sk-" in rendered


def job_list(tasks: list[dict[str, Any]], *, seed: int = 20261125,
             repeats: int = 3) -> list[dict[str, Any]]:
    """The full live job list: every provider x task x condition x
    repeat, in the frozen condition order per task (the same seeded
    shuffle the offline harness uses, so the order matches the offline
    run). Jobs are data only; no call is made here."""
    import random

    rng = random.Random(seed)
    jobs: list[dict[str, Any]] = []
    for task in tasks:
        order = list(CONDITIONS)
        rng.shuffle(order)
        for provider in LIVE_PROVIDERS:
            for repeat in range(1, repeats + 1):
                for condition in order:
                    jobs.append({"provider": provider,
                                 "task_id": task["task_id"],
                                 "condition": condition, "repeat": repeat,
                                 "stratum": "cold" if repeat == 1 else "hot",
                                 "key": run_key(provider, task["task_id"],
                                                condition, repeat)})
    return jobs
