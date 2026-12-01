"""Run the W12 live arm: every frozen job through the real providers.

Authorization: Sam, RelayPatch side chat, 2026-11-26 20:11 GMT —
"没有预算 跑就完了 gpt还是用6luna" (no budget cap; run it; OpenAI
model gpt-6-luna; DeepSeek deepseek-flash per W09). The pre-run
estimate (artifacts/W12/estimate_live_cost.py) must pass the $20 guard
before this script spends anything; this script re-checks the estimate
file's guard flag and refuses to start without it.

Jobs: 28 tasks x 6 conditions x 3 repeats x 2 providers = 1008 calls.
Execution is in waves by repeat (all repeat-1 jobs, then repeat-2,
then repeat-3) so a hot repeat genuinely follows its cold repeat for
each (provider, task, condition); within a wave 4 workers run in
parallel. Every completed run is appended to
artifacts/W12/results/live_runs.jsonl at once (flush + fsync), so a VM
reboot loses nothing; a rerun skips keys already present and never
re-spends. Keys are read once into memory, shape-validated, never
printed, logged or written; every rendered record is checked for
"sk-" before it is written (a hit redacts the model text instead of
writing key material).

Money (§12): each attempt reserves its worst case before sending and
settles on its actual provider-reported usage; a timeout settles
unknown_outcome and the reservation stays held. An authentication
error stops that provider's arm at once, never retries the credential.
Rate limits respect Retry-After (max 3 attempts); 5 consecutive
transport failures stop the arm; systematic errors keep the completed
samples and stop.

Run once from the handoff root with the probe venv:
    relaypatch/.venv-probe/bin/python artifacts/W12/run_live.py
Safe to rerun: it resumes from live_runs.jsonl.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from bench.baselines.strategies import build_payload  # noqa: E402
from bench.compare import run_comparison  # noqa: E402
from bench.live import (  # noqa: E402
    LIVE_MODELS,
    SYSTEM_PROMPT,
    build_user_evidence,
    contains_key_material,
    deepseek_rate_slot,
    job_list,
    price_attempt,
    prompt_hash,
    run_key,
    score_live_answer,
    worst_case_reserve_usd,
)
from bench.tasks import TASKS, task_by_id  # noqa: E402
from relaypatch import RelayError, Store  # noqa: E402
from relaypatch.adapters.openai_compatible import (  # noqa: E402
    OpenAICompatibleAdapter,
    parse_structured,
)
from relaypatch.costs import CostLedger  # noqa: E402
from relaypatch.usage import held, reserve, settle  # noqa: E402

ADDENDUM = ROOT / "artifacts" / "W12" / "live_preregistration_addendum.json"
ESTIMATE = ROOT / "artifacts" / "W12" / "live_estimate.stdout"
RUNS_JSONL = ROOT / "artifacts" / "W12" / "results" / "live_runs.jsonl"
LEDGER_DB = ROOT / "artifacts" / "W12" / "live_costs.sqlite3"
KEY_FILES = {
    "openai": Path.home() / "workspace" / "user" / "files" / "openai_apikey.txt",
    "deepseek": Path.home() / "workspace" / "user" / "files" / "deepseek_apikey.txt",
}
MAX_WORKERS = 4
MAX_ATTEMPTS_RATE_LIMITED = 3
MAX_ATTEMPTS_TIMEOUT = 2
MAX_ATTEMPTS_SERVER_ERROR = 2
CIRCUIT_BREAKER_CONSECUTIVE = 5


def read_key(provider: str) -> str:
    """Read one key file. Only shape is ever reported, never the key."""
    path = KEY_FILES[provider]
    if not path.is_file():
        raise SystemExit("key file missing for " + provider + ": " + str(path))
    key = path.read_text(encoding="utf-8").strip()
    if not key.startswith("sk-") or len(key.split()) != 1:
        raise SystemExit("key file for " + provider + " is not a single sk- key")
    return key


def _scrub(value):
    """Replace any string containing 'sk-' with a redaction marker,
    recursively. Used only if a rendered record trips the key check."""
    if isinstance(value, str):
        return "[redacted: possible key material]" if "sk-" in value else value
    if isinstance(value, dict):
        return {k: _scrub(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub(v) for v in value]
    return value


def _retry_after_seconds(message: str, default: int = 30) -> int:
    match = re.search(r"retry[^0-9]{0,20}(\d+)\s*s", message, re.IGNORECASE)
    if match:
        return max(1, min(120, int(match.group(1))))
    return default


class Runner:
    def __init__(self) -> None:
        self.keys = {p: read_key(p) for p in LIVE_MODELS}
        self.ledger_lock = threading.Lock()
        self.write_lock = threading.Lock()
        self.local = threading.local()
        self.stores: list[Store] = []
        self.stores_lock = threading.Lock()
        self.stop_events = {p: threading.Event() for p in LIVE_MODELS}
        self.stop_reasons: dict[str, str] = {}
        self.consecutive_failures = {p: 0 for p in LIVE_MODELS}
        self.fail_lock = threading.Lock()
        self.done = 0
        self.failed = 0
        self.not_attempted = 0
        self.redacted = 0

    # -- adapters (one per thread per provider) -------------------------
    def adapter(self, provider: str) -> OpenAICompatibleAdapter:
        adapters = getattr(self.local, "adapters", None)
        if adapters is None:
            adapters = {}
            self.local.adapters = adapters
        if provider not in adapters:
            config = {"provider": provider, "model": LIVE_MODELS[provider],
                      "timeout_seconds": 60,
                      "api_key_version": "live-w12-2026-11-26"}
            adapters[provider] = OpenAICompatibleAdapter(
                config, api_key=self.keys[provider])
        return adapters[provider]

    # -- ledger: one Store per thread on the same file DB (SQLite
    # connections cannot cross threads), all operations serialized
    # through one lock so only one connection transacts at a time. ---
    def _ledger(self) -> CostLedger:
        ledger = getattr(self.local, "ledger", None)
        if ledger is None:
            store = Store(LEDGER_DB)
            with self.stores_lock:
                self.stores.append(store)
            ledger = CostLedger(store)
            self.local.ledger = ledger
        return ledger

    def close_stores(self) -> None:
        with self.stores_lock:
            for store in self.stores:
                try:
                    store.close()
                except Exception:  # noqa: BLE001 - best-effort close
                    pass

    def reserve_attempt(self, reservation_id: str, provider: str) -> None:
        with self.ledger_lock:
            reserve(self._ledger(), "demo", "live-w12", reservation_id,
                    worst_case_reserve_usd(provider), "USD")

    def settle_attempt(self, reservation_id: str, actual: str | None) -> dict:
        with self.ledger_lock:
            try:
                return settle(self._ledger(), "demo", "live-w12",
                              reservation_id, actual)
            except RelayError as exc:
                return {"reservation_id": reservation_id,
                        "status": "settlement_failed",
                        "reason": str(exc), "actual": actual}

    # -- jsonl (serialized, fsync per record) ----------------------------
    def append_record(self, record: dict) -> None:
        rendered = json.dumps(record, ensure_ascii=False)
        if contains_key_material(rendered):
            record = _scrub(record)
            record["text_redacted"] = True
            self.redacted += 1
            rendered = json.dumps(record, ensure_ascii=False)
            if contains_key_material(rendered):
                print("DROPPED record with key material for " + record["key"],
                      file=sys.stderr)
                return
        with self.write_lock:
            with open(RUNS_JSONL, "a", encoding="utf-8") as target:
                target.write(rendered + "\n")
                target.flush()
                os.fsync(target.fileno())

    # -- one job ----------------------------------------------------------
    def run_job(self, job: dict, prompt: dict, offline: dict,
                control: dict | None) -> None:
        provider = job["provider"]
        if self.stop_events[provider].is_set():
            self.not_attempted += 1
            self.append_record({
                "schema_version": "relaypatch.handoff/0.1",
                "experiment_id": "RP-W12-20261125",
                "provider": provider, "configured_model": LIVE_MODELS[provider],
                "task_id": job["task_id"], "condition": job["condition"],
                "repeat": job["repeat"], "stratum": job["stratum"],
                "key": job["key"], "status": "not_attempted",
                "reason": self.stop_reasons.get(provider, "arm stopped"),
                "attempts": [], "task_passed": None})
            return
        attempts: list[dict] = []
        adapter = self.adapter(provider)
        record: dict[str, Any] = {
            "schema_version": "relaypatch.handoff/0.1",
            "experiment_id": "RP-W12-20261125",
            "provider": provider, "configured_model": LIVE_MODELS[provider],
            "task_id": job["task_id"], "condition": job["condition"],
            "repeat": job["repeat"], "stratum": job["stratum"],
            "key": job["key"],
            "offline_bytes_sent": offline["bytes_sent"],
            "offline_bytes_total": offline["bytes_total"],
            "offline_cache_hit_bytes": offline["cache_hit_bytes"],
            "offline_completeness": offline["completeness"],
            "control": control,
        }
        attempt_no = 0
        while True:
            attempt_no += 1
            reservation_id = (f"live-{provider}-{job['task_id']}-"
                              f"{job['condition']}-r{job['repeat']}-a{attempt_no}")
            now = datetime.datetime.now(datetime.timezone.utc)
            slot = deepseek_rate_slot(now) if provider == "deepseek" else None
            self.reserve_attempt(reservation_id, provider)
            start = time.perf_counter()
            try:
                completed = adapter.complete(
                    {"system_prompt": SYSTEM_PROMPT,
                     "user_evidence": prompt["user_evidence"],
                     "model": LIVE_MODELS[provider]},
                    response_format={"type": "json_object"})
            except RelayError as exc:
                latency = round(time.perf_counter() - start, 3)
                code = str(exc).split(": ", 1)[0]
                settlement = self.settle_attempt(reservation_id, None)
                attempts.append({
                    "attempt": attempt_no,
                    "utc_time": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "rate_slot": slot, "outcome": "transport_error",
                    "error_code": code, "error": str(exc),
                    "latency_seconds": latency,
                    "reservation_id": reservation_id,
                    "settlement": settlement})
                with self.fail_lock:
                    self.consecutive_failures[provider] += 1
                if code == "authentication_error":
                    self.stop_arm(provider, "authentication_error: credential invalid; arm stopped, no retry")
                    record["status"] = "failed"
                    record["reason"] = "authentication_error"
                    record["attempts"] = attempts
                    record["task_passed"] = False
                    self.failed += 1
                    self.append_record(record)
                    return
                if code == "rate_limited" and attempt_no < MAX_ATTEMPTS_RATE_LIMITED:
                    time.sleep(_retry_after_seconds(str(exc)))
                    continue
                if code == "timeout" and attempt_no < MAX_ATTEMPTS_TIMEOUT:
                    time.sleep(5)
                    continue
                if code == "server_error" and attempt_no < MAX_ATTEMPTS_SERVER_ERROR:
                    time.sleep(10)
                    continue
                if self.consecutive_failures[provider] >= CIRCUIT_BREAKER_CONSECUTIVE:
                    self.stop_arm(provider, f"{CIRCUIT_BREAKER_CONSECUTIVE} consecutive transport failures")
                record["status"] = "failed"
                record["reason"] = "transport_error:" + code
                record["attempts"] = attempts
                record["task_passed"] = False
                self.failed += 1
                self.append_record(record)
                return
            latency = round(time.perf_counter() - start, 3)
            with self.fail_lock:
                self.consecutive_failures[provider] = 0
            usage = completed["normalized_usage"]
            priced = price_attempt(provider, usage, slot)
            settlement = self.settle_attempt(reservation_id, priced["amount"])
            attempt = {
                "attempt": attempt_no,
                "utc_time": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "rate_slot": slot, "outcome": "success",
                "latency_seconds": latency,
                "returned_model": completed["returned_model"],
                "provider_request_id": completed["provider_request_id"],
                "resolved_revision": completed["resolved_revision"],
                "revision_visibility": completed["revision_visibility"],
                "usage_verbatim": completed["provider_usage_verbatim"],
                "normalized_usage": usage,
                "priced_usd": priced["amount"],
                "price_table": ("openai" if provider == "openai"
                                else "deepseek_" + (slot or "peak")),
                "money_origin": "list_price_estimate",
                "reservation_id": reservation_id,
                "settlement": settlement}
            attempts.append(attempt)
            record["attempts"] = attempts
            record["returned_model"] = completed["returned_model"]
            record["provider_request_id"] = completed["provider_request_id"]
            record["model_text"] = completed["text"]
            try:
                answer = parse_structured(completed["text"])
            except RelayError as exc:
                record["status"] = "failed"
                record["reason"] = "structured_parse_error: " + str(exc)
                record["task_passed"] = False
                self.failed += 1
                self.append_record(record)
                return
            record["answer"] = answer
            task = task_by_id(job["task_id"])
            record["score"] = score_live_answer(task, answer, control)
            record["task_passed"] = bool(record["score"]["passed"])
            record["status"] = "completed"
            if record["task_passed"]:
                self.done += 1
            else:
                self.failed += 1
            self.append_record(record)
            return

    def stop_arm(self, provider: str, reason: str) -> None:
        self.stop_reasons[provider] = reason
        self.stop_events[provider].set()
        print(f"ARM STOPPED {provider}: {reason}", file=sys.stderr)


def load_completed() -> set[str]:
    completed: set[str] = set()
    if RUNS_JSONL.is_file():
        for line in RUNS_JSONL.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("status") in ("completed", "failed"):
                completed.add(record["key"])
    return completed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the W12 live arm.")
    parser.add_argument("--limit", type=int, default=None,
                        help="run only the first N jobs (resuming still applies)")
    parser.add_argument("--smoke", action="store_true",
                        help="run 8 jobs only: P01+S01 x B1+B5 x repeat 1 x both providers")
    args = parser.parse_args(argv)
    if not ADDENDUM.is_file():
        print("live addendum missing; refusing to spend", file=sys.stderr)
        return 2
    addendum = json.loads(ADDENDUM.read_text(encoding="utf-8"))
    if addendum["prompt"]["system_prompt_sha256"] != prompt_hash():
        print("frozen prompt changed since the addendum; refusing to spend",
              file=sys.stderr)
        return 2
    if not ESTIMATE.is_file():
        print("pre-run estimate missing; refusing to spend", file=sys.stderr)
        return 2
    estimate = json.loads(ESTIMATE.read_text(encoding="utf-8"))
    if not estimate.get("guard_passed"):
        print("pre-run estimate exceeds the $20 guard; refusing to spend",
              file=sys.stderr)
        return 2
    RUNS_JSONL.parent.mkdir(parents=True, exist_ok=True)
    completed = load_completed()
    print(f"resuming: {len(completed)} runs already recorded", file=sys.stderr)
    # Offline reference: bytes, completeness and the shared control
    # outcomes, indexed by (task, condition, repeat). No network.
    from relaypatch.canonical import digest as _digest

    prereg_raw = (ROOT / "artifacts" / "W12" / "preregistration.json").read_bytes()
    offline = run_comparison(TASKS, seed=20261125, repeats=3,
                             preregistration_sha=_digest(json.loads(prereg_raw)))
    offline_index = {(r["task_id"], r["condition"], r["repeat"]): r
                     for r in offline["runs"]}
    control_index = {}
    for task in TASKS:
        if task["control_op"] is not None:
            control_index[task["task_id"]] = next(
                r["control"] for r in offline["runs"]
                if r["task_id"] == task["task_id"])
    prompts: dict[tuple[str, str], dict[str, str]] = {}
    for task in TASKS:
        for condition in ("B0_single_agent", "B1_native_handoff",
                          "B2_native_cache", "B3_rule_reference",
                          "B5_relaypatch", "naive_full_history"):
            payload, _, _, _ = build_payload(condition, task, {})
            prompts[(task["task_id"], condition)] = {
                "user_evidence": build_user_evidence(task, payload)}
    jobs = [j for j in job_list(TASKS) if j["key"] not in completed]
    if args.smoke:
        smoke_keys = {
            run_key(p, t, c, 1)
            for p in ("openai", "deepseek")
            for t in ("P01_repeat_ack", "S01_tax_gbp")
            for c in ("B1_native_handoff", "B5_relaypatch")}
        jobs = [j for j in jobs if j["key"] in smoke_keys]
    if args.limit is not None:
        jobs = jobs[: args.limit]
    print(f"jobs to run: {len(jobs)} of {len(job_list(TASKS))}",
          file=sys.stderr)
    runner = Runner()
    try:
        for repeat in (1, 2, 3):
            wave = [j for j in jobs if j["repeat"] == repeat]
            if not wave:
                continue
            print(f"wave repeat={repeat}: {len(wave)} jobs", file=sys.stderr)
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
                futures = [pool.submit(
                    runner.run_job, job,
                    prompts[(job["task_id"], job["condition"])],
                    offline_index[(job["task_id"], job["condition"],
                                   job["repeat"])],
                    control_index.get(job["task_id"]))
                    for job in wave]
                for future in futures:
                    future.result()
        with runner.ledger_lock:
            ledger_report = runner._ledger().report("demo", "live-w12")
            held_reservations = held(runner._ledger(), "demo", "live-w12")
    finally:
        runner.close_stores()
    summary = {"status": "LIVE_RUN_DONE",
               "jobs_attempted": len(jobs),
               "task_passed": runner.done, "failed": runner.failed,
               "not_attempted": runner.not_attempted,
               "redacted_records": runner.redacted,
               "arm_status": {p: ("stopped: " + runner.stop_reasons[p]
                                  if runner.stop_events[p].is_set() else "ok")
                              for p in LIVE_MODELS},
               "ledger_report": ledger_report,
               "held_reservations": held_reservations,
               "runs_file": str(RUNS_JSONL)}
    rendered = json.dumps(summary, ensure_ascii=False, indent=2)
    if contains_key_material(rendered):
        raise SystemExit("key material detected in the summary; refusing to print")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
