"""Receiver-side material compiler (W10).

``compile_handoff(contract, available_artifacts, receiver_context)``
selects exact fields, verbatim fragments, or patches from the contract's
requirements and the available artifacts. It never calls a model, never
summarizes, and never rewrites text: every item is copied verbatim from
its source and linked to that source (artifact digest, field, byte
range, and line range when the source is line-anchored).

Fail-closed rules (from 02_EXECUTION_PLAN.md W10):
- objective, constraints, units, timestamps, errors, open questions and
  acceptance references are retained when present and reported when
  absent; nothing in these categories is silently dropped.
- Negations, currency units and timezones travel verbatim: a budget is
  amount + currency together, a deadline keeps its zone, an invariant
  keeps its "NOT".
- A fragment whose cited lines drifted from the current content is
  unmet, not silently re-anchored; a field the contract needs but the
  artifact no longer has is unmet, not skipped.
- A quote longer than the fragment cap, or material that does not fit
  the receiver's byte budget, is reported in ``unmet`` — never silently
  truncated. Explicit truncation is opt-in only
  (``receiver_context["allow_truncation"]``) and is marked on the item.
- Language compression is a separate experiment group, not this
  compiler: asking for it raises RelayError.
"""
from __future__ import annotations

from typing import Any

from .canonical import (
    SCHEMA_VERSION,
    RelayError,
    canonical,
    digest,
    validate_artifact_ref_content,
    validate_task_contract,
)
from .materialize import fragments_for

DEFAULT_BUDGET_BYTES = 1_048_576
DEFAULT_MAX_FRAGMENT_BYTES = 8192

# Retention categories, in the plan's order. The first five come from the
# contract itself; errors and open questions are carried when supplied
# (by an artifact's own fields or by the receiver context) and reported
# as not supplied otherwise — never invented, never silently dropped.
RETENTION_CATEGORIES = ("objective", "constraints", "units", "timestamps",
                        "errors", "open_questions", "acceptance_refs")


def _is_int(value: Any) -> bool:
    return type(value) is int


def _check_receiver_context(context: Any) -> dict[str, Any]:
    if not isinstance(context, dict):
        raise RelayError("receiver_context must be an object")
    if context.get("summarize") is True:
        raise RelayError("language compression is a separate experiment; "
                         "compressor cost must be counted, not hidden here")
    budget = context.get("budget_bytes", DEFAULT_BUDGET_BYTES)
    if not _is_int(budget) or budget < 0:
        raise RelayError("budget_bytes must be a non-negative integer")
    max_fragment = context.get("max_fragment_bytes", DEFAULT_MAX_FRAGMENT_BYTES)
    if not _is_int(max_fragment) or max_fragment <= 0:
        raise RelayError("max_fragment_bytes must be a positive integer")
    if not isinstance(context.get("allow_truncation", False), bool):
        raise RelayError("allow_truncation must be a boolean")
    fields = context.get("fields", {})
    if not isinstance(fields, dict):
        raise RelayError("fields must map artifact digests to field lists")
    for key, names in fields.items():
        if not isinstance(key, str) or not isinstance(names, list) \
                or any(not isinstance(n, str) or not n for n in names):
            raise RelayError("fields must map artifact digests to field-name lists")
        if len(set(names)) != len(names):
            raise RelayError("fields must not repeat for one artifact")
    for key in ("errors", "open_questions"):
        supplied = context.get(key, [])
        if not isinstance(supplied, list) \
                or any(not isinstance(s, str) or not s for s in supplied):
            raise RelayError(key + " must be a list of non-empty strings")
    return {"budget_bytes": budget, "max_fragment_bytes": max_fragment,
            "allow_truncation": bool(context.get("allow_truncation", False)),
            "fields": fields,
            "errors": list(context.get("errors", [])),
            "open_questions": list(context.get("open_questions", []))}


def _check_artifacts(available: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(available, dict):
        raise RelayError("available_artifacts must be an object keyed by digest")
    checked: dict[str, dict[str, Any]] = {}
    for key, entry in available.items():
        if not isinstance(key, str) or not key.startswith("sha256:"):
            raise RelayError("available_artifacts must be keyed by artifact digest")
        if not isinstance(entry, dict) or "object" not in entry or "source" not in entry:
            raise RelayError("each artifact needs an object and a source")
        if not isinstance(entry["source"], str) or not entry["source"]:
            raise RelayError("artifact source must be a non-empty string")
        # The map key is only the lookup index. Whether the content is
        # what the contract's ref claims is checked per ref in the main
        # loop (validate_artifact_ref_content), where a mismatch becomes
        # an unmet entry — not an input error here.
        content = canonical(entry["object"])
        fragments = entry.get("fragments", [])
        if not isinstance(fragments, list):
            raise RelayError("artifact fragments must be a list")
        for fragment in fragments:
            if not isinstance(fragment, dict) \
                    or set(fragment) != {"field", "line_start", "line_end", "text"}:
                raise RelayError("a fragment needs field, line_start, line_end, text")
            if not isinstance(fragment["field"], str) or not fragment["field"]:
                raise RelayError("fragment field must be a non-empty string")
            if not _is_int(fragment["line_start"]) or not _is_int(fragment["line_end"]) \
                    or fragment["line_start"] < 1 or fragment["line_end"] < fragment["line_start"]:
                raise RelayError("fragment lines must be 1-based with end >= start")
            if not isinstance(fragment["text"], str):
                raise RelayError("fragment text must be a string")
        checked[key] = {"object": entry["object"], "source": entry["source"],
                        "fragments": fragments, "encoded": content}
    return checked


def _line_of(byte_index: int, encoded: bytes) -> int:
    # canonical() returns bytes; a compact canonical document has no
    # newlines, so a field's line is 1 unless its value carries them.
    return encoded.count(b"\n", 0, byte_index) + 1


def compile_handoff(contract: Any, available_artifacts: Any,
                    receiver_context: Any) -> dict[str, Any]:
    """Compile the receiver's handoff material for one validated contract.

    Returns a v0.1 record with ``items`` (verbatim, source-linked),
    ``unmet`` (every required item that could not be compiled, with its
    reason — nothing is silently lost), a ``retained`` checklist, measured
    ``bytes`` against ``budget_bytes``, and ``model_calls_performed`` 0.
    """
    contract = validate_task_contract(contract)
    context = _check_receiver_context(receiver_context)
    artifacts = _check_artifacts(available_artifacts)

    items: list[dict[str, Any]] = []
    unmet: list[dict[str, Any]] = []
    used = 0
    counts = {category: 0 for category in RETENTION_CATEGORIES}

    def add(kind: str, category: str, source: dict[str, Any], content: Any,
            field: str | None = None, ref: str | None = None,
            cap: bool = True) -> None:
        nonlocal used
        size = len(canonical(content))
        record = {"kind": kind, "source": source, "content": content,
                  "bytes": size}
        if cap and size > context["max_fragment_bytes"]:
            if context["allow_truncation"]:
                omitted = size - context["max_fragment_bytes"]
                marker = "...[truncated: " + str(omitted) + " bytes omitted]"
                if isinstance(content, str):
                    record["content"] = content[:context["max_fragment_bytes"]] + marker
                else:
                    record["content"] = content
                    record["note"] = "over fragment cap; truncation applies to text only"
                record["truncated_bytes"] = omitted
                record["bytes"] = len(canonical(record["content"]))
                size = record["bytes"]
            else:
                unmet.append({"kind": kind, "field": field, "ref": ref,
                              "reason": "fragment_exceeds_budget",
                              "bytes": size})
                return
        if used + size > context["budget_bytes"]:
            unmet.append({"kind": kind, "field": field, "ref": ref,
                          "reason": "over_budget", "bytes": size})
            return
        items.append(record)
        used += size
        counts[category] += 1

    def contract_source(field: str) -> dict[str, Any]:
        return {"artifact": "contract", "field": field, "byte_range": None,
                "line": None}

    # 1. Objective, verbatim.
    add("objective", "objective", contract_source("objective"),
        contract["objective"], field="objective")
    # 2. Constraints: invariants, then allowed operations.
    for index, invariant in enumerate(contract["invariants"]):
        add("invariant", "constraints", contract_source("invariants"),
            invariant, field="invariants[" + str(index) + "]")
    for index, operation in enumerate(contract["allowed_operations"]):
        add("allowed_operation", "constraints",
            contract_source("allowed_operations"), operation,
            field="allowed_operations[" + str(index) + "]")
    # 3. Units: budget amount and currency travel together, never a bare number.
    add("budget", "units", contract_source("budget"),
        {"amount": contract["budget"]["amount"],
         "currency": contract["budget"]["currency"]}, field="budget")
    # 4. Timestamps: the deadline keeps its zone, verbatim.
    add("deadline", "timestamps", contract_source("deadline"),
        contract["deadline"], field="deadline")
    # 5. Errors and open questions carried from the receiver context.
    for index, error in enumerate(context["errors"]):
        add("error", "errors",
            {"artifact": "receiver_context", "field": "errors",
             "byte_range": None, "line": None}, error,
            field="errors[" + str(index) + "]")
    for index, question in enumerate(context["open_questions"]):
        add("open_question", "open_questions",
            {"artifact": "receiver_context", "field": "open_questions",
             "byte_range": None, "line": None}, question,
            field="open_questions[" + str(index) + "]")
    # 6. Acceptance reference: scope and validator together.
    add("acceptance", "acceptance_refs", contract_source("acceptance"),
        {"scope": contract["acceptance"]["scope"],
         "validator": contract["acceptance"]["validator"]},
        field="acceptance")
    # 7. Required facts, verbatim.
    for index, fact in enumerate(contract["required_facts"]):
        add("required_fact", "constraints", contract_source("required_facts"),
            fact, field="required_facts[" + str(index) + "]")

    # 8. Artifact material: exact fields with measured byte ranges, or the
    # whole object when it exceeds the 256-field projection limit (the
    # C02 full-context path, not a silent cut).
    for ref in contract["artifact_requirements"]:
        ref_digest = ref["digest"]
        entry = artifacts.get(ref_digest)
        if entry is None:
            unmet.append({"kind": "artifact_field", "field": None,
                          "ref": ref_digest, "reason": "artifact_not_available",
                          "bytes": ref["size_bytes"]})
            continue
        try:
            validate_artifact_ref_content(ref, entry["object"])
        except RelayError:
            unmet.append({"kind": "artifact_field", "field": None,
                          "ref": ref_digest, "reason": "artifact_digest_mismatch",
                          "bytes": ref["size_bytes"]})
            continue
        obj = entry["object"]
        wanted = context["fields"].get(ref_digest)
        if wanted is None:
            names = sorted(obj) if isinstance(obj, dict) else []
        else:
            names = list(wanted)
        if isinstance(obj, dict) and len(obj) > 256 and wanted is None:
            # Full-context path (C02): the whole object, exempt from the
            # per-fragment cap but still bound by the receiver's budget.
            add("artifact_full", "constraints",
                {"artifact": ref_digest, "field": None,
                 "byte_range": [0, len(entry["encoded"])], "line": None},
                obj, ref=ref_digest, cap=False)
            continue
        # Byte ranges only for fields that exist; a missing field is
        # reported as unmet below, not raised as a lookup error.
        present = [n for n in names if isinstance(obj, dict) and n in obj]
        ranges = {f["field"]: f["byte_range"]
                  for f in fragments_for(obj, present)} \
            if isinstance(obj, dict) and present else {}
        for name in names:
            if name not in obj:
                unmet.append({"kind": "artifact_field", "field": name,
                              "ref": ref_digest, "reason": "field_missing",
                              "bytes": None})
                continue
            source = {"artifact": ref_digest, "field": name,
                      "byte_range": ranges.get(name), "line": None}
            if ranges.get(name):
                source["line"] = _line_of(ranges[name][0], entry["encoded"])
            add("artifact_field", "constraints", source, obj[name],
                field=name, ref=ref_digest)
        # Line-anchored fragments: the cited lines must still match the
        # current content, or the fragment is drifted and unmet.
        for fragment in entry["fragments"]:
            field = fragment["field"]
            value = obj.get(field) if isinstance(obj, dict) else None
            if not isinstance(value, str):
                unmet.append({"kind": "artifact_fragment", "field": field,
                              "ref": ref_digest,
                              "reason": "fragment_field_not_text",
                              "bytes": None})
                continue
            lines = value.split("\n")
            start, end = fragment["line_start"], fragment["line_end"]
            if end > len(lines):
                unmet.append({"kind": "artifact_fragment", "field": field,
                              "ref": ref_digest, "reason": "fragment_drifted",
                              "bytes": None})
                continue
            current = "\n".join(lines[start - 1:end])
            if current != fragment["text"]:
                unmet.append({"kind": "artifact_fragment", "field": field,
                              "ref": ref_digest, "reason": "fragment_drifted",
                              "bytes": None})
                continue
            add("artifact_fragment", "constraints",
                {"artifact": ref_digest, "field": field, "byte_range": None,
                 "line_start": start, "line_end": end},
                current, field=field, ref=ref_digest)
        # Errors / open questions carried inside an artifact object.
        if isinstance(obj, dict):
            for kind, category in (("errors", "errors"),
                                   ("open_questions", "open_questions")):
                carried = obj.get(kind)
                if isinstance(carried, list):
                    for index, text in enumerate(carried):
                        if isinstance(text, str) and text:
                            add(kind[:-1] if kind == "errors" else "open_question",
                                category,
                                {"artifact": ref_digest, "field": kind,
                                 "byte_range": None, "line": None},
                                text, field=kind + "[" + str(index) + "]",
                                ref=ref_digest)

    retained: dict[str, dict[str, Any]] = {}
    for category in RETENTION_CATEGORIES:
        count = counts[category]
        if category in ("errors", "open_questions") and count == 0:
            note = "not_supplied"
        elif count == 0:
            note = "missing_from_inputs"
        else:
            note = "present"
        retained[category] = {"present": count > 0, "count": count, "note": note}

    return {"schema_version": SCHEMA_VERSION,
            "contract_ref": digest(contract),
            "items": items, "unmet": unmet, "retained": retained,
            "bytes": used, "budget_bytes": context["budget_bytes"],
            "model_calls_performed": 0, "summarizer": None}
