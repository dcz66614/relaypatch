"""Baseline transmission strategies (04_EVALUATION_PROTOCOL.md §3, §10).

Each baseline answers one question: given a frozen task, what material
does this condition send to the receiver? The strategies are pure
deterministic code — no model is called, so no quality or cost saving
is measured here. What is measured is transmission: exact bytes sent,
control calls, planned model calls, cache hits/misses, and whether the
required material arrived complete. Quality stays unmeasured offline;
the verdict for the product question is INCONCLUSIVE (see compare.py).

Conditions (protocol §3; B4/B6/B7 are recorded, not run):
- B0 single_agent: one pass, the whole object + the latest history turn.
- B1 native_handoff: concise structured data — exactly the contract's
  required_fields.
- B2 native_cache: B1 plus a correctly configured provider cache; a
  hot run resends only bytes not already cached.
- B3 rule_reference: a fixed rule — required_fields + objective +
  budget + deadline. Fixed code, no model, no tuning.
- B5 relaypatch: the real W10 compiler over the task's contract and
  artifacts (all artifact fields, exact projection; missing material
  is reported unmet, never silently dropped).
- naive_full_history: teaching demo only — the whole object + all
  history turns. Never a headline baseline (§3).
- B4 leanctx: not run — no LeanCTX implementation is vendored; inventing
  one would be a fabricated comparison.
- B6 native_token_kv / B7 heterogeneous: unsupported — no native
  backend exists (AGENTS.md boundary 5); reported, never faked.

A run returns a transmission record. ``model_calls_planned`` counts
the calls the condition would make (1 for a single pass); it is a
count, not a measurement of model behaviour. All money stays unknown
offline: bytes are never converted to tokens or dollars (W03 rule).
"""
from __future__ import annotations

from typing import Any

from relaypatch.canonical import (
    RelayError,
    canonical,
    digest,
    exact_projection_contract,
)
from relaypatch.compiler import compile_handoff

CONDITIONS = ("B0_single_agent", "B1_native_handoff", "B2_native_cache",
              "B3_rule_reference", "B5_relaypatch", "naive_full_history")
UNSUPPORTED_CONDITIONS = ("B6_native_token_kv", "B7_heterogeneous")
NOT_RUN_CONDITIONS = ("B4_leanctx",)
UNKNOWN_COSTS = ["model_input", "model_output", "judge", "tools",
                 "cache_storage", "cpu", "gpu", "network"]


def _contract_for(task: dict[str, Any]) -> dict[str, Any]:
    contract = exact_projection_contract(
        task["task_id"].split("_")[0].lower() + "_task",
        task["objective"], list(task["required_fields"]),
        budget_amount="300.00", currency="USD",
        deadline="2026-11-25T12:00:00Z")
    contract["required_facts"] = ["The task inputs are as stated."]
    contract["invariants"] = ["Do NOT change the limit."]
    contract["allowed_operations"] = ["review"]
    contract["artifact_requirements"] = []
    return contract


def _record(condition: str, task: dict[str, Any], payload: Any,
            material: dict[str, Any],
            *, control_calls: int = 1, model_calls_planned: int = 1,
            cache_hit_bytes: int = 0, teaching_only: bool = False) -> dict[str, Any]:
    """payload is what goes on the wire (its canonical bytes are the
    size); material is the flat field dict the completeness check reads.
    For B0/naive the payload wraps the object, so the two differ; for
    the field-selection conditions they are the same dict. Wire bytes
    are the payload size minus cache hits."""
    total = len(canonical(payload))
    sent = total - cache_hit_bytes
    required = list(task["required_material"])
    have = [f for f in required if f in material]
    # Only a field the task object actually has can be a transmission
    # failure; a field absent from the object itself is the scorer's
    # business (e.g. S02's missing tax_rate), not the baseline's.
    missing = [f for f in required
               if f in task["object"] and f not in have]
    return {"condition": condition, "task_id": task["task_id"],
            "teaching_only": teaching_only,
            "transmitted_fields": sorted(material),
            "bytes_sent": sent,
            "bytes_total": total,
            "control_calls": control_calls,
            "model_calls_planned": model_calls_planned,
            "cache_hit_bytes": cache_hit_bytes,
            "cache_miss_bytes": sent,
            "completeness": {"passed": not missing, "missing": missing},
            "cost": {"known_usd": None, "unknown": list(UNKNOWN_COSTS)},
            "attempts": 1, "repairs": 0, "fallbacks": 0}


def build_payload(condition: str, task: dict[str, Any],
                  cache: dict[str, int] | None = None) -> tuple[Any, dict[str, Any], int, list[dict[str, Any]]]:
    """Build the wire payload and the flat material dict for one baseline.

    Returns ``(payload, material, cache_hit_bytes, unmet)``. The payload
    is exactly what goes on the wire (its canonical bytes are the size);
    the material is the flat field dict the completeness check reads.
    For B0/naive the payload wraps the object, so the two differ; for
    the field-selection conditions they are the same dict. B5's unmet
    list is returned separately (compile_handoff reports it); other
    conditions return []. Raises RelayError for unsupported conditions.
    The live arm (bench.live) sends this payload to the real model, so
    the offline and live runs measure the same transmission."""
    obj = task["object"]
    if condition == "B0_single_agent":
        payload = {"object": obj, "latest_turn": task["history"][-1]}
        return (payload, obj, 0, [])
    if condition == "B1_native_handoff":
        transmitted = {f: obj[f] for f in task["required_fields"] if f in obj}
        return (transmitted, transmitted, 0, [])
    if condition == "B2_native_cache":
        transmitted = {f: obj[f] for f in task["required_fields"] if f in obj}
        # Cache accounting uses the field's exact byte range inside the
        # canonical payload (materialize.fragments_for), not a
        # per-field re-encoding — summing re-encoded pairs overcounts
        # the payload (braces counted once per field) and once produced
        # negative hot bytes.
        from relaypatch.materialize import fragments_for
        ranges = {f["field"]: f["byte_range"] for f in fragments_for(
            transmitted, list(transmitted))}
        cached = dict(cache or {})
        hit = 0
        for field in transmitted:
            key = task["task_id"] + ":" + field
            start, end = ranges[field]
            size = end - start
            if cached.get(key) == size:
                hit += size
            else:
                cached[key] = size
        if cache is not None:
            cache.clear()
            cache.update(cached)
        return (transmitted, transmitted, hit, [])
    if condition == "B3_rule_reference":
        names = list(dict.fromkeys(list(task["required_fields"])
                                   + ["objective", "budget", "deadline"]))
        transmitted = {}
        for name in names:
            if name == "objective":
                transmitted[name] = task["objective"]
            elif name == "budget":
                transmitted[name] = {"amount": "300.00", "currency": "USD"}
            elif name == "deadline":
                transmitted[name] = "2026-11-25T12:00:00Z"
            elif name in obj:
                transmitted[name] = obj[name]
        return (transmitted, transmitted, 0, [])
    if condition == "B5_relaypatch":
        contract = _contract_for(task)
        ref = {"schema_version": "relaypatch.handoff/0.1",
               "digest": digest(obj), "logical_version": 0,
               "media_type": "application/json",
               "size_bytes": len(canonical(obj))}
        contract["artifact_requirements"] = [ref]
        available = {ref["digest"]: {"object": obj,
                                     "source": "bench:" + task["task_id"],
                                     "digest": ref["digest"]}}
        compiled = compile_handoff(contract, available,
                                   {"budget_bytes": 1_048_576})
        transmitted: dict[str, Any] = {}
        for item in compiled["items"]:
            field = item["source"].get("field")
            if item["kind"] == "artifact_field" and field:
                transmitted[field] = item["content"]
            elif item["kind"] in ("objective", "budget", "deadline"):
                transmitted[item["kind"]] = item["content"]
        # Bytes are the full compiled handoff (every retained item),
        # not just the artifact fields; completeness reads the flat
        # field dict.
        return ({"items": compiled["items"]}, transmitted, 0,
                compiled["unmet"])
    if condition == "naive_full_history":
        payload = {"object": obj, "history": task["history"]}
        return (payload, obj, 0, [])
    if condition in UNSUPPORTED_CONDITIONS:
        raise RelayError("native backend not implemented: " + condition)
    if condition in NOT_RUN_CONDITIONS:
        raise RelayError("no vendored implementation: " + condition)
    raise RelayError("unknown baseline condition: " + condition)


def run_baseline(condition: str, task: dict[str, Any],
                 cache: dict[str, int] | None = None) -> dict[str, Any]:
    """Run one baseline over one frozen task. ``cache`` is the caller's
    per-(task, condition) byte cache; B2 reads and updates it, others
    ignore it. Raises RelayError for unsupported conditions and
    Unsupported-style errors are reported by the caller, never faked."""
    payload, material, cache_hit_bytes, unmet = build_payload(
        condition, task, cache)
    record = _record(condition, task, payload, material,
                     cache_hit_bytes=cache_hit_bytes,
                     teaching_only=(condition == "naive_full_history"))
    if condition == "B5_relaypatch":
        unmet_fields = [u["field"] for u in unmet if u.get("field")]
        still_missing = [f for f in record["completeness"]["missing"]]
        record["completeness"] = {"passed": not still_missing
                                  and not unmet,
                                  "missing": still_missing,
                                  "unmet": unmet}
        record["unmet_fields"] = unmet_fields
    return record
