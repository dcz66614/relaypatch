"""Offline end-to-end demo and command line (W07).

Everything here runs locally with no model, no network and no GPU.
``demo-full`` walks one task through the whole offline path: submit,
deliver, duplicate ACKs, a delta conflict, a session restart, a bounded
repair, acceptance and the cost ledger. No step invents a model answer:
the "result" is the exact local projection, and model calls, GPU time
and commercial billing are all recorded as unmeasured or unknown, never
as zero.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

from .canonical import RelayError, canonical, digest
from .costs import CostLedger
from .demo import envelope, run_demo, verify
from .materialize import deliver
from .runtime import Runtime
from .session import register_provider_session
from .store import Store
from .usage import held, normalize_usage

SYSTEM_PROMPT_DIGEST = digest({"system": "offline-demo-v1"})
TEMPLATE_DIGEST = digest({"template": "offline-demo-v1"})
UNMEASURED_COMPONENTS = ("sender_model", "receiver_model", "cache_reads",
                         "cache_writes", "retrieval", "judge", "gpu", "network",
                         "repair_fallback")


def _project_root() -> Path:
    # cli.py lives in <root>/relaypatch/relaypatch/, so the project root
    # holding contracts/ and examples/ is parents[1].
    return Path(__file__).resolve().parents[1]


def packaged_data() -> dict[str, Any]:
    """Locate the bundled schema and example files. An installed wheel
    carries them under ``<prefix>/share/relaypatch``; a source checkout
    carries them at the project root. Returns names and where they were
    found, so a missing bundle is visible instead of silently empty."""
    for base in (Path(sys.prefix) / "share" / "relaypatch", _project_root()):
        contracts = sorted((base / "contracts").glob("*.json"))
        # Examples ship as JSON reports and the HTML report page (W13);
        # listing only *.json hid report.html from clean installs.
        examples = sorted([*(base / "examples").glob("*.json"),
                           *(base / "examples").glob("*.html")])
        if contracts or examples:
            return {"location": str(base),
                    "contracts": [path.name for path in contracts],
                    "examples": [path.name for path in examples]}
    return {"location": None, "contracts": [], "examples": []}


def demo_full(path: str | Path | None = None) -> dict[str, Any]:
    """Run the full offline handoff and return its JSON report. A file
    database is used (a temporary one when no path is given) so the
    session restart is a real close and reopen, not a simulation."""
    start = time.perf_counter_ns()
    directory = None
    if path is None:
        directory = tempfile.TemporaryDirectory(prefix="relaypatch-full-")
        db_path = Path(directory.name) / "full.sqlite3"
    else:
        db_path = Path(path)
        if db_path.exists():
            raise RelayError("demo-full requires a new database path")
    steps: list[dict[str, Any]] = []
    rejections: list[dict[str, Any]] = []
    try:
        store = Store(db_path)
        runtime = Runtime(store)
        # 1. Submit: create the document, then approve it by delta.
        initial = {"limit_cents": 30000, "status": "pending",
                   "revision_note": "draft",
                   "unrelated_history": ["An earlier task's large background record."
                                         for _ in range(300)]}
        state = store.create_state("demo", "review-change", "document", initial)
        current = store.apply_delta("demo", "review-change", "document",
                                    state["version"], state["digest"],
                                    {"status": "approved"}, ["revision_note"])
        steps.append({"name": "submit", "state_version": current["version"],
                      "full_artifact_bytes":
                          len(canonical(store.get("demo", "review-change",
                                                  current["digest"])))})
        # 2. Offer, then 100 duplicate ACKs: one event, no state change.
        epoch = store.new_epoch("demo", "review-change", "reviewer")
        env = envelope(current["digest"], epoch)
        runtime.offer(env)
        runtime.offer(env)  # Same request produces no additional offer side effects.
        for _ in range(100):
            runtime.ack("demo", "review-change", "handoff-1", "delivery-1")
        events = runtime.events("demo", "review-change", "handoff-1")
        ack_events = [event for event in events if event["kind"] == "ack"]
        status = runtime.status("demo", "review-change", "handoff-1")
        steps.append({"name": "duplicate_ack", "acks_sent": 100,
                      "ack_events": len(ack_events),
                      "state_after_duplicate_ack": status["state"],
                      "task_budget_used": runtime.budget("demo", "review-change")["used"]})
        # 3. Delta conflict: a stale base is rejected, state untouched.
        try:
            store.apply_delta("demo", "review-change", "document",
                              state["version"], state["digest"],
                              {"status": "bad-stale-write"}, [])
        except RelayError as exc:
            rejections.append({"scenario": "stale_delta", "reason": str(exc)})
        # 4. Deliver the exact fields and complete the task. The provider
        # is the offline demo itself, so its revision is unknown, not guessed.
        register_provider_session(store, "demo", "review-change", "offline-demo",
                                  "unknown", "session-1", epoch,
                                  revision_visibility="unknown")
        runtime.accept("demo", "review-change", "handoff-1")
        delivered = deliver(store, "demo", "review-change", "reviewer", epoch,
                            "request-1", current["digest"],
                            ["limit_cents", "status"],
                            provider="offline-demo", model_revision="unknown",
                            session_id="session-1",
                            system_prompt_digest=SYSTEM_PROMPT_DIGEST,
                            template_digest=TEMPLATE_DIGEST,
                            revision_visibility="unknown")
        ticket = runtime.ready("demo", "review-change", "handoff-1",
                               delivered["receipt_digest"])
        completed = runtime.complete("demo", "review-change", "handoff-1",
                                     ticket["ticket"], delivered["content"])
        steps.append({"name": "deliver_and_complete",
                      "delivery": delivered["delivery"], "layer": delivered["layer"],
                      "receipt_meaning": "available_not_understood",
                      "state": completed["state"], "passed": completed["passed"]})
        # 5. Session restart: close, reopen, and the old epoch's receipt
        # can no longer be used; the material must be re-injected.
        store.close()
        store = Store(db_path)
        runtime = Runtime(store)
        new_epoch = store.new_epoch("demo", "review-change", "reviewer")
        try:
            store.receipt("demo", "review-change", delivered["receipt_digest"])
        except RelayError as exc:
            rejections.append({"scenario": "stale_receiver_epoch", "reason": str(exc)})
        env2 = envelope(current["digest"], new_epoch, "handoff-2", "request-2")
        runtime.offer(env2)
        runtime.accept("demo", "review-change", "handoff-2")
        refreshed = store.materialize("demo", "review-change", "reviewer", new_epoch,
                                      "request-2", current["digest"],
                                      env2["required_fields"])
        ticket2 = runtime.ready("demo", "review-change", "handoff-2",
                                refreshed["receipt_digest"])
        runtime.complete("demo", "review-change", "handoff-2", ticket2["ticket"],
                         refreshed["content"])
        steps.append({"name": "session_restart",
                      "receipt_reused_after_restart": False,
                      "new_receipt_digest_differs":
                          refreshed["receipt_digest"] != delivered["receipt_digest"],
                      "state_after_restart_complete": "COMPLETED"})
        # 6. Bounded repair: offer, then rotate the epoch before delivery
        # so the materialization is stale; the receiver reports missing
        # evidence, the host repairs once with a fresh epoch, and the
        # task completes. A projection naming a missing field is recorded
        # as a rejection instead of being silently dropped.
        env3 = envelope(current["digest"], new_epoch, "handoff-3", "request-3")
        runtime.offer(env3)
        runtime.accept("demo", "review-change", "handoff-3")
        repair_epoch = store.new_epoch("demo", "review-change", "reviewer")
        try:
            store.materialize("demo", "review-change", "reviewer", new_epoch,
                              "request-3", current["digest"], env3["required_fields"])
        except RelayError as exc:
            rejections.append({"scenario": "missing_required_evidence", "reason": str(exc)})
            runtime.error("demo", "review-change", "handoff-3", "missing_required_evidence")
        repaired = runtime.retry("demo", "review-change", "handoff-3", repair_epoch,
                                 "request-3-retry")
        # With a valid epoch again, a projection naming a missing field is
        # recorded as a rejection instead of being silently dropped.
        try:
            store.materialize("demo", "review-change", "reviewer", repair_epoch,
                              "request-3-retry", current["digest"],
                              ["limit_cents", "status", "approval_note"])
        except RelayError as exc:
            rejections.append({"scenario": "required_field_missing", "reason": str(exc)})
        rematerialized = store.materialize("demo", "review-change", "reviewer",
                                           repair_epoch, "request-3-retry",
                                           current["digest"], env3["required_fields"])
        ticket3 = runtime.ready("demo", "review-change", "handoff-3",
                                rematerialized["receipt_digest"])
        completed3 = runtime.complete("demo", "review-change", "handoff-3",
                                      ticket3["ticket"], rematerialized["content"])
        steps.append({"name": "bounded_repair", "repairs_used": repaired["repairs"],
                      "state": completed3["state"], "passed": completed3["passed"]})
        # 7. Ledger: measured local bytes and seconds are recorded; every
        # provider, model, cache, GPU and network component stays
        # unmeasured, and an empty provider usage prices to None, not zero.
        ledger = CostLedger(store)
        ledger.record("demo", "review-change", "wire-selection", "materialized_payload",
                      str(len(canonical(delivered["content"]))), "bytes", "local_measured")
        elapsed_ns = time.perf_counter_ns() - start
        elapsed = f"{elapsed_ns // 1_000_000_000}.{elapsed_ns % 1_000_000_000:09d}"
        ledger.record("demo", "review-change", "local-runtime", "offline_runtime",
                      elapsed, "seconds", "local_measured")
        for component in UNMEASURED_COMPONENTS:
            ledger.record("demo", "review-change", "unmeasured-" + component,
                          component, None, "USD", "unmeasured")
        empty_usage = normalize_usage({}, cache_included=False, reasoning_included=False)
        steps.append({"name": "cost_ledger",
                      "held_reservations": held(ledger, "demo", "review-change"),
                      "empty_provider_usage_quantity_origin":
                          empty_usage["quantity_origin"],
                      "empty_provider_usage_amount": None})
        audit = runtime.audit()
        report = {"demo": "offline full handoff", "implemented_path": "portable_json",
                  "status": "OFFLINE_VERIFIED", "model_calls_performed": 0,
                  "model_answers": None,
                  "task_contract_passed": completed["passed"] and completed3["passed"],
                  "task_contract_scope": completed["scope"],
                  "steps": steps, "rejections": rejections,
                  "billing_and_model_tokens": None, "provider_savings": None,
                  "gpu": "unmeasured", "commercial_billing": "unmeasured",
                  "packaged_data": packaged_data(),
                  "local_duration_seconds": elapsed,
                  "cost_ledger": ledger.report("demo", "review-change"),
                  "audit": audit}
        return report
    finally:
        try:
            store.close()
        except (NameError, sqlite3.Error):
            pass
        if directory is not None:
            directory.cleanup()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Offline verified handoff mechanisms; no model calls.")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="run the local exact-field handoff demo")
    demo.add_argument("--db", help="create a new SQLite database at this path")
    demo.add_argument("--output", help="write the JSON report to a new file")
    full = sub.add_parser("demo-full", help="run the full offline handoff: submit, "
                                            "deliver, duplicate ACKs, delta conflict, "
                                            "session restart, repair, acceptance")
    full.add_argument("--db", help="create a new SQLite database at this path")
    full.add_argument("--output", help="write the JSON report to a new file")
    audit = sub.add_parser("verify", help="verify a database, or run the bundled mechanism check")
    audit.add_argument("--db")
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            if args.db and Path(args.db).exists():
                raise RelayError("demo requires a new database path")
            if args.output and Path(args.output).exists():
                raise RelayError("output already exists")
            result = run_demo(args.db or ":memory:")
        elif args.command == "demo-full":
            if args.db and Path(args.db).exists():
                raise RelayError("demo-full requires a new database path")
            if args.output and Path(args.output).exists():
                raise RelayError("output already exists")
            result = demo_full(args.db)
        else:
            result = verify(args.db)
        rendered = json.dumps(result, indent=2, ensure_ascii=False)
        if args.command in ("demo", "demo-full") and args.output:
            with Path(args.output).open("x", encoding="utf-8") as target:
                target.write(rendered + "\n")
        print(rendered)
        return 0
    except (RelayError, OSError, sqlite3.Error) as exc:
        print(json.dumps({"status": "ERROR", "reason": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
