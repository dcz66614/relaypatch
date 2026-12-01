"""A real offline mechanism demonstration; no model outputs are simulated."""
from __future__ import annotations

import tempfile
import time
from pathlib import Path
from typing import Any

from .canonical import RelayError, canonical
from .capabilities import negotiate
from .costs import CostLedger
from .runtime import Runtime
from .store import Store


def envelope(ref: str, epoch: str, handoff: str = "handoff-1", request: str = "request-1") -> dict[str, Any]:
    return {"protocol": "relaypatch/0", "tenant": "demo", "task": "review-change",
        "handoff_id": handoff, "idempotency_key": "offer-" + handoff,
        "source": "producer", "receiver": "reviewer", "epoch": epoch,
        "request_id": request, "artifact_digest": ref,
        "required_fields": ["limit_cents", "status"], "contract": "exact_projection/v1"}


def run_demo(path: str | Path = ":memory:") -> dict[str, Any]:
    start = time.perf_counter_ns()
    store = Store(path)
    try:
        runtime = Runtime(store)
        initial = {"limit_cents": 30_000, "status": "pending", "revision_note": "draft",
            "unrelated_history": ["An earlier task's large background record." for _ in range(300)]}
        state = store.create_state("demo", "review-change", "document", initial)
        current = store.apply_delta("demo", "review-change", "document", state["version"], state["digest"], {"status": "approved"}, ["revision_note"])
        rejections = []
        try:
            store.apply_delta("demo", "review-change", "document", state["version"], state["digest"], {"status": "bad-stale-write"}, [])
        except RelayError as exc:
            rejections.append({"scenario": "stale_delta", "reason": str(exc)})
        recovered_full_state = store.get("demo", "review-change", store.state("demo", "review-change", "document")["digest"])
        epoch = store.new_epoch("demo", "review-change", "reviewer")
        env = envelope(current["digest"], epoch)
        runtime.offer(env)
        runtime.offer(env)  # Same request produces no additional offer side effects.
        runtime.ack("demo", "review-change", "handoff-1", "delivery-1")
        runtime.ack("demo", "review-change", "handoff-1", "delivery-1")
        after_ack = runtime.status("demo", "review-change", "handoff-1")
        runtime.accept("demo", "review-change", "handoff-1")
        delivery = store.materialize("demo", "review-change", "reviewer", epoch, "request-1", current["digest"], env["required_fields"])
        ticket = runtime.ready("demo", "review-change", "handoff-1", delivery["receipt_digest"])
        result = delivery["content"]  # Exact local projection, not a pretend model answer.
        completed = runtime.complete("demo", "review-change", "handoff-1", ticket["ticket"], result)
        assert runtime.complete("demo", "review-change", "handoff-1", ticket["ticket"], result) == completed
        new_epoch = store.new_epoch("demo", "review-change", "reviewer")
        try:
            store.receipt("demo", "review-change", delivery["receipt_digest"])
        except RelayError as exc:
            rejections.append({"scenario": "stale_receiver_epoch", "reason": str(exc)})
        env2 = envelope(current["digest"], new_epoch, "handoff-2", "request-2")
        runtime.offer(env2)
        runtime.accept("demo", "review-change", "handoff-2")
        refreshed = store.materialize("demo", "review-change", "reviewer", new_epoch, "request-2", current["digest"], env2["required_fields"])
        ticket2 = runtime.ready("demo", "review-change", "handoff-2", refreshed["receipt_digest"])
        runtime.complete("demo", "review-change", "handoff-2", ticket2["ticket"], refreshed["content"])
        events = runtime.events("demo", "review-change", "handoff-1")
        byte_counts = {"full_current_artifact": len(canonical(recovered_full_state)),
            "selected_fields": len(canonical(result)), "offer_envelope": len(canonical(env)),
            "materialization_receipt": len(canonical(delivery["receipt"])),
            "first_handoff_control_trace": len(canonical(events))}
        ledger = CostLedger(store)
        ledger.record("demo", "review-change", "wire-selection", "materialized_payload", str(byte_counts["selected_fields"]), "bytes", "local_measured")
        elapsed_ns = time.perf_counter_ns() - start
        elapsed = f"{elapsed_ns // 1_000_000_000}.{elapsed_ns % 1_000_000_000:09d}"
        ledger.record("demo", "review-change", "local-runtime", "offline_runtime", elapsed, "seconds", "local_measured")
        for component in ("sender_model", "receiver_model", "cache_reads", "cache_writes", "retrieval", "judge", "gpu", "network", "repair_fallback"):
            ledger.record("demo", "review-change", "unmeasured-" + component, component, None, "USD", "unmeasured")
        return {"demo": "offline exact-field handoff", "implemented_path": "portable_json",
            "model_calls_performed": 0, "task_contract_passed": completed["passed"],
            "task_contract_scope": completed["scope"], "state_after_duplicate_ack": after_ack["state"],
            "rejections": rejections, "full_state_recovery": recovered_full_state["status"] == "approved",
            "epoch_refresh_required_new_materialization": refreshed["receipt_digest"] != delivery["receipt_digest"],
            "byte_counts": byte_counts, "local_duration_seconds": elapsed,
            "billing_and_model_tokens": None, "provider_savings": None,
            "native_check": negotiate("kv_cache", {"family": "same"}, {"family": "same"}),
            "cost_ledger": ledger.report("demo", "review-change"), "audit": runtime.audit(),
            "task_execution_budget": runtime.budget("demo", "review-change"),
            "events": events,
            "measurement_note": "Bytes are canonical JSON representation sizes, not an on-wire network capture. This run measures local control/data mechanisms only; it does not establish LLM quality, token savings or GPU speedup."}
    finally:
        store.close()


def verify(path: str | Path | None = None) -> dict[str, Any]:
    if path is None:
        with tempfile.TemporaryDirectory(prefix="relaypatch-") as directory:
            report = run_demo(Path(directory) / "verify.sqlite3")
        return {"status": "PASS", "scope": "offline demo invariants", "audit": report["audit"]}
    if not Path(path).is_file():
        raise RelayError("verification database does not exist")
    store = Store(path, read_only=True)
    try:
        counts = Runtime(store).audit()
        for row in store.db.execute("SELECT DISTINCT tenant,task FROM costs").fetchall():
            CostLedger(store).report(*row)
        return {"status": "PASS", "scope": "local artifacts, state pointers, envelope/event hashes and cost records", "audit": counts}
    finally:
        store.close()
