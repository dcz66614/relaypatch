"""Shared deterministic control operations for protocol tasks (§4A).

Each operation runs once per task through the real library code — the
control plane is shared infrastructure, so the outcome is the same for
every baseline; baselines differ in transmission, not in the state
machine. Every operation returns {"passed": bool, "detail": {...}}
with measured values only. An operation that raises unexpectedly is a
harness failure, not a task pass.
"""
from __future__ import annotations

import tempfile
import threading
from pathlib import Path
from typing import Any

from relaypatch import RelayError, Store
from relaypatch.adapters.base import BaseAdapter
from relaypatch.canonical import canonical, validate_task_contract
from relaypatch.control import apply_idempotent
from relaypatch.demo import envelope
from relaypatch.delta import current_base
from relaypatch.materialize import deliver, revalidate
from relaypatch.runtime import Runtime
from relaypatch.session import register_provider_session
from relaypatch.usage import normalize_usage, price_usage
from relaypatch.verification import RecoveryRunner, StructuredVerifier

_DOC = {"limit_cents": 30000, "status": "approved", "revision_note": "draft"}


def _fresh() -> tuple[Store, Runtime]:
    store = Store(":memory:")
    return store, Runtime(store)


def _submit(store: Store) -> dict[str, Any]:
    state = store.create_state("demo", "review-change", "document", dict(_DOC))
    current = store.apply_delta("demo", "review-change", "document",
                                state["version"], state["digest"],
                                {"status": "approved"}, ["revision_note"])
    return current


def op_repeat_ack() -> dict[str, Any]:
    store, runtime = _fresh()
    try:
        current = _submit(store)
        epoch = store.new_epoch("demo", "review-change", "reviewer")
        runtime.offer(envelope(current["digest"], epoch))
        for _ in range(100):
            runtime.ack("demo", "review-change", "handoff-1", "delivery-1")
        events = runtime.events("demo", "review-change", "handoff-1")
        ack_events = [e for e in events if e["kind"] == "ack"]
        return {"passed": len(ack_events) == 1,
                "detail": {"acks_sent": 100, "ack_events": len(ack_events)}}
    finally:
        store.close()


def op_idempotent_same() -> dict[str, Any]:
    store, _ = _fresh()
    try:
        runs = {"n": 0}

        def work():
            runs["n"] += 1
            return {"result": "done"}

        first = apply_idempotent(store, "demo", "t1", "key-1",
                                 {"v": 1}, work)
        second = apply_idempotent(store, "demo", "t1", "key-1",
                                  {"v": 1}, work)
        return {"passed": runs["n"] == 1 and first == second,
                "detail": {"work_runs": runs["n"], "same_result": first == second}}
    finally:
        store.close()


def op_idempotent_diff() -> dict[str, Any]:
    store, _ = _fresh()
    try:
        apply_idempotent(store, "demo", "t1", "key-1", {"v": 1},
                         lambda: {"result": "one"})
        try:
            apply_idempotent(store, "demo", "t1", "key-1", {"v": 2},
                             lambda: {"result": "two"})
        except RelayError as exc:
            return {"passed": "different payload" in str(exc),
                    "detail": {"error": str(exc)}}
        return {"passed": False, "detail": {"error": "no conflict raised"}}
    finally:
        store.close()


def op_blocked_401() -> dict[str, Any]:
    repairs: list[int] = []
    record = RecoveryRunner().run(
        lambda: {"outcome": "blocked", "error": "authentication_error"},
        repair=lambda missing, n: repairs.append(n) or {"repaired": missing})
    return {"passed": record["status"] == "blocked"
            and record["attempts"] == 1 and repairs == [],
            "detail": {"status": record["status"], "attempts": record["attempts"],
                       "repairs_called": repairs}}


def op_wrong_scope() -> dict[str, Any]:
    store, _ = _fresh()
    try:
        current = _submit(store)
        try:
            store.get("other-tenant", "review-change", current["digest"])
        except RelayError as exc:
            return {"passed": True, "detail": {"error": str(exc)}}
        return {"passed": False, "detail": {"error": "cross-tenant read allowed"}}
    finally:
        store.close()


def op_wrong_digest() -> dict[str, Any]:
    store, _ = _fresh()
    try:
        _submit(store)
        try:
            store.get("demo", "review-change", "sha256:" + "0" * 64)
        except RelayError as exc:
            return {"passed": True, "detail": {"error": str(exc)}}
        return {"passed": False, "detail": {"error": "unknown digest read allowed"}}
    finally:
        store.close()


def op_missing_base() -> dict[str, Any]:
    store, _ = _fresh()
    try:
        current = _submit(store)
        base = current_base(store, "demo", "review-change", "document")
        return {"passed": base["digest"] == current["digest"]
                and base["value"]["status"] == "approved",
                "detail": {"version": base["version"],
                           "size_bytes": base["size_bytes"]}}
    finally:
        store.close()


def op_concurrent_cas() -> dict[str, Any]:
    directory = tempfile.TemporaryDirectory(prefix="relaypatch-bench-cas-")
    db_path = Path(directory.name) / "cas.sqlite3"
    try:
        seed = Store(db_path)
        state = seed.create_state("demo", "review-change", "document", dict(_DOC))
        seed.close()
        results: list[str] = []

        def worker(value: str):
            store = Store(db_path)
            try:
                store.apply_delta("demo", "review-change", "document",
                                  state["version"], state["digest"],
                                  {"status": value}, [])
                results.append("applied")
            except RelayError:
                results.append("rejected")
            finally:
                store.close()

        threads = [threading.Thread(target=worker, args=(v,))
                   for v in ("winner-a", "winner-b")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        return {"passed": sorted(results) == ["applied", "rejected"],
                "detail": {"outcomes": sorted(results)}}
    finally:
        directory.cleanup()


def op_epoch_restart() -> dict[str, Any]:
    store, runtime = _fresh()
    try:
        current = _submit(store)
        epoch = store.new_epoch("demo", "review-change", "reviewer")
        register_provider_session(store, "demo", "review-change", "offline-demo",
                                  "unknown", "session-1", epoch,
                                  revision_visibility="unknown")
        runtime.offer(envelope(current["digest"], epoch))
        runtime.accept("demo", "review-change", "handoff-1")
        delivered = deliver(store, "demo", "review-change", "reviewer", epoch,
                            "request-1", current["digest"],
                            ["limit_cents", "status"],
                            provider="offline-demo", model_revision="unknown",
                            session_id="session-1",
                            system_prompt_digest="sha256:" + "a" * 64,
                            template_digest="sha256:" + "b" * 64,
                            revision_visibility="unknown")
        store.new_epoch("demo", "review-change", "reviewer")
        try:
            store.receipt("demo", "review-change", delivered["receipt_digest"])
        except RelayError as exc:
            return {"passed": True, "detail": {"error": str(exc)}}
        return {"passed": False,
                "detail": {"error": "stale receipt still usable"}}
    finally:
        store.close()


def op_model_switch() -> dict[str, Any]:
    store, _ = _fresh()
    try:
        current = _submit(store)
        epoch = store.new_epoch("demo", "review-change", "reviewer")
        register_provider_session(store, "demo", "review-change", "offline-demo",
                                  "unknown", "session-1", epoch,
                                  revision_visibility="unknown")
        delivered = deliver(store, "demo", "review-change", "reviewer", epoch,
                            "request-1", current["digest"],
                            ["limit_cents", "status"],
                            provider="offline-demo", model_revision="unknown",
                            session_id="session-1",
                            system_prompt_digest="sha256:" + "a" * 64,
                            template_digest="sha256:" + "b" * 64,
                            revision_visibility="unknown")
        result = revalidate(store, "demo", "review-change",
                            delivered["delivery_digest"],
                            provider="offline-demo", model_revision="v2-changed",
                            system_prompt_digest="sha256:" + "a" * 64,
                            template_digest="sha256:" + "b" * 64, epoch=epoch)
        return {"passed": result["reusable"] is False
                and result["reason"] == "model revision changed",
                "detail": result}
    finally:
        store.close()


def op_missing_usage() -> dict[str, Any]:
    normalized = normalize_usage({"model": "gpt-6-luna"},
                                 cache_included=True, reasoning_included=True)
    table = {"provider": "openai", "model": "gpt-6-luna", "currency": "USD",
             "effective_from": "2026-11-25",
             "source": "https://platform.openai.com/docs/pricing",
             "unit": "per_1M_tokens",
             "rates": {"input": "0.10", "cached_input": "0.01",
                       "output": "0.50"}}
    priced = price_usage(table, normalized, money_origin="list_price_estimate")
    return {"passed": normalized["quantity_origin"] == "missing"
            and normalized["input_total"] is None
            and priced["amount"] is None,
            "detail": {"quantity_origin": normalized["quantity_origin"],
                       "priced_amount": priced["amount"]}}


def op_budget_termination() -> dict[str, Any]:
    record = RecoveryRunner(budget_usd="0", wait=lambda s: None).run(
        lambda: {"outcome": "transport_error", "error": "timeout",
                 "submitted": False, "cost_usd": "0.001"})
    return {"passed": record["status"] == "blocked"
            and record["reason"] == "budget_exceeded",
            "detail": {"status": record["status"], "reason": record["reason"]}}


def op_oversize_payload() -> dict[str, Any]:
    try:
        canonical({"blob": "x" * 1_048_577})
    except RelayError as exc:
        return {"passed": True, "detail": {"error": str(exc)}}
    return {"passed": False, "detail": {"error": "oversize payload accepted"}}


def op_unknown_schema() -> dict[str, Any]:
    bad = {"schema_version": "relaypatch.handoff/9.9", "task_kind": "t",
           "objective": "x", "required_facts": [], "artifact_requirements": [],
           "invariants": [], "allowed_operations": ["a"],
           "acceptance": {"scope": "s", "validator": "v"},
           "deadline": "2026-11-25T12:00:00Z",
           "budget": {"amount": "0", "currency": "USD"}}
    try:
        validate_task_contract(bad)
    except RelayError as exc:
        return {"passed": True, "detail": {"error": str(exc)}}
    return {"passed": False, "detail": {"error": "unknown schema accepted"}}


def op_numeric_unit_error() -> dict[str, Any]:
    verdict = StructuredVerifier.verify(
        {"amount": "100", "currency": "USD"}, {"amount": "100"})
    return {"passed": verdict["passed"] is False
            and verdict["missing"] == ["currency"],
            "detail": {"missing": verdict["missing"]}}


def op_native_unimplemented() -> dict[str, Any]:
    adapter = BaseAdapter({"provider": "openai", "model": "gpt-6-luna"})
    try:
        adapter.complete({"system_prompt": "s", "user_evidence": "e",
                          "model": "gpt-6-luna"})
    except RelayError as exc:
        return {"passed": type(exc).__name__ == "Unsupported",
                "detail": {"error": type(exc).__name__, "message": str(exc)}}
    return {"passed": False, "detail": {"error": "native call succeeded"}}


OPS = {
    "repeat_ack": op_repeat_ack,
    "idempotent_same": op_idempotent_same,
    "idempotent_diff": op_idempotent_diff,
    "blocked_401": op_blocked_401,
    "wrong_scope": op_wrong_scope,
    "wrong_digest": op_wrong_digest,
    "missing_base": op_missing_base,
    "concurrent_cas": op_concurrent_cas,
    "epoch_restart": op_epoch_restart,
    "model_switch": op_model_switch,
    "missing_usage": op_missing_usage,
    "budget_termination": op_budget_termination,
    "oversize_payload": op_oversize_payload,
    "unknown_schema": op_unknown_schema,
    "numeric_unit_error": op_numeric_unit_error,
    "native_unimplemented": op_native_unimplemented,
}


def run_control_op(name: str) -> dict[str, Any]:
    try:
        op = OPS[name]
    except KeyError as exc:
        raise RelayError("unknown control op: " + name) from exc
    return op()
