#!/usr/bin/env python3
"""Run the W12 live2 arm: the full formal sample through the real providers.

Experiment: RP-W12-20261128-live2 (artifacts/W12/live2_preregistration.json,
frozen; never edited by this script). 6,805 tasks x 6 conditions x 3 repeats
x 2 providers = 244,980 calls. Models frozen: openai gpt-6-luna,
deepseek deepseek-flash. Prompt v2, seed 20261128.

Authorization: Sam 2026-11-26 "没有预算 跑就完了 gpt还是用6luna"
(no budget cap) and 2026-11-28 "继续跑测试 没问题了就提交".
Cost determination (main agent, 2026-11-28, recorded in
artifacts/W12/live2_cost_note.md): the $172.68 pre-run estimate is the
worst-case upper bound at 800 output tokens/call, not the expected cost;
the live1-measured expectation is ~$44 (range $44-59). The $100 estimate
stop-line is replaced by actual-spend monitoring, enforced here
(mix-aware since the 2026-11-28 restart determination,
live2_cost_note.md §5):
  (a) once >=1,000 jobs are done, every 100 jobs: the mix-aware
      extrapolated total — spent so far + remaining jobs per family
      at their live2 measured means — > $100 stops the run;
  (b) once >=1,000 priced calls exist, every 100 priced calls: the
      trailing-1,000-call mean unit cost > 2x the expected mean for
      that window's actual task mix (protocol share x live2 protocol
      mean + structured share x live2 structured mean) stops the run.
Either trip stops both arms at once, keeps every completed sample, and
is reported in the summary and artifacts/W12/live2_progress.json.
This script refuses to spend unless the cost note exists, the frozen
prompt hash matches the preregistration, and the frozen task-list hash
matches it.

Scale adaptations vs the live1 runner (artifacts/W12/run_live.py;
core semantics unchanged — reserve/settle per §12, auth-error arm stop,
Retry-After backoff with bounded retries, deterministic scoring only,
no LLM judge, keys in memory only, fail-closed sk- check before writing):
- no per-job "not_attempted" records for unsubmitted jobs: at this
  scale they would bloat the JSONL by up to ~240k lines. Unsubmitted
  jobs are counted in the summary and progress file; the JSONL holds
  only jobs actually attempted (completed/failed), which is also what
  resume reads.
- the circuit breaker counts only non-rate-limit transport errors
  (threshold 10 consecutive); rate limits have their own bounded
  retry and must not trip the breaker in a burst.
- run_comparison cannot run over 6,805 tasks (its digest(tasks) hits
  canonical()'s 1,048,576-byte / 4,096-item cap), so the offline
  reference is built by replicating run_comparison's per-task loop
  (same seed, same condition-order shuffle, same per-condition caches
  carried across repeats) with run_baseline directly.
- progress is written atomically to artifacts/W12/live2_progress.json
  every 100 jobs, so a VM reboot loses at most the in-flight batch;
  resume skips keys already in live2_runs.jsonl and never re-spends.
- ledger scale: the W06 ledger API is kept (same DB, same entries,
  same final report()/held() verification), but two O(n) costs are
  avoided. (1) settle() re-reads the whole ledger via report() on
  every call to find the reserved amount — O(n) per settle, O(n^2)
  over 244,980 jobs, and it would end up scanning ~735k entries per
  settle. The runner therefore records the same three entries
  directly through CostLedger.record (reservation / settlement /
  reservation_release, identical entry_ids, values, units, bases):
  it already knows the reserved amount (it computed the worst case),
  checks actual <= reserved locally, and record() itself enforces
  the same idempotency/conflict rule (indexed lookup + digest
  compare). Unknown outcomes still write nothing. (2) Every ledger
  commit on this disk costs ~83 ms in SQLite's default delete
  journal (synchronous=FULL) — measured — which would cap the run
  at ~3 jobs/s. Ledger connections therefore use journal_mode=WAL
  with synchronous=NORMAL (measured 0.72 ms per record; report()
  integrity verification still passes). This is a database
  configuration for this run's ledger file, not a change to W06
  code or schema. Durability: the JSONL (fsync per record) is the
  primary evidence and the ledger is fully re-derivable from it;
  VM reboots here are clean shutdowns.

Execution is in waves by repeat (all repeat-1 jobs, then repeat-2,
then repeat-3) so a hot repeat genuinely follows its cold repeat for
each (provider, task, condition); within a wave N workers run in
parallel (default 16; tune with --workers after a pilot).

Run once from the handoff root with the probe venv:
    relaypatch/.venv-probe/bin/python artifacts/W12/run_live2.py [--workers N]
Safe to rerun: it resumes from live2_runs.jsonl.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import random
import re
import sys
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))
sys.path.insert(0, str(ROOT / "artifacts" / "W12"))

from bench.baselines.strategies import CONDITIONS, build_payload, run_baseline  # noqa: E402
from bench.control_ops import run_control_op  # noqa: E402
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
from generate_live2_tasks import list_sha256  # noqa: E402
from relaypatch import RelayError, Store  # noqa: E402
from relaypatch.canonical import identifier  # noqa: E402
from relaypatch.costs import CostLedger, decimal_text  # noqa: E402
from relaypatch.adapters.openai_compatible import (  # noqa: E402
    OpenAICompatibleAdapter,
    parse_structured,
)
from relaypatch.usage import held  # noqa: E402

EXPERIMENT_ID = "RP-W12-20261128-live2"
SEED = 20261128
TOTAL_JOBS = 244980
PREREG = ROOT / "artifacts" / "W12" / "live2_preregistration.json"
COST_NOTE = ROOT / "artifacts" / "W12" / "live2_cost_note.md"
TASKS_FILE = ROOT / "artifacts" / "W12" / "live2_tasks.json"
RUNS_JSONL = ROOT / "artifacts" / "W12" / "results" / "live2_runs.jsonl"
LEDGER_DB = ROOT / "artifacts" / "W12" / "live2_costs.sqlite3"
PROGRESS_FILE = ROOT / "artifacts" / "W12" / "live2_progress.json"
LOCK_FILE = ROOT / "artifacts" / "W12" / "live2_run.lock"
_LOCK_FD = None
KEY_FILES = {
    "openai": Path.home() / "workspace" / "user" / "files" / "openai_apikey.txt",
    "deepseek": Path.home() / "workspace" / "user" / "files" / "deepseek_apikey.txt",
}
DEFAULT_WORKERS = 16
MAX_ATTEMPTS_RATE_LIMITED = 3
MAX_ATTEMPTS_TIMEOUT = 2
MAX_ATTEMPTS_SERVER_ERROR = 2
CIRCUIT_BREAKER_CONSECUTIVE = 10  # non-rate-limit transport errors only
CHUNK_SIZE = 2000
GUARD_MIN_JOBS = 1000
GUARD_MIN_PRICED = 1000
GUARD_CHECK_EVERY = 100
GUARD_EXTRAPOLATED_USD = Decimal("100")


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


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


def build_offline_reference(tasks: list[dict[str, Any]]):
    """Replicate run_comparison's per-task loop for the live2 task list.

    run_comparison itself cannot run here: its digest(tasks) hits
    canonical()'s size cap on 6,805 tasks. This loop consumes the RNG
    identically (one condition-order shuffle per task, in task order,
    seed 20261128 — the same seed job_list uses), carries each
    condition's byte cache across repeats within a task, and returns
    (offline_index, prompts, control_index):
    - offline_index[(task_id, condition, repeat)]: bytes_sent,
      bytes_total, cache_hit_bytes, completeness (the live record's
      offline counterpart, same fields as live1);
    - prompts[(task_id, condition)]: the frozen user evidence string
      (payloads are repeat-independent; B2's cache only changes the
      cache_hit_bytes accounting, never the payload);
    - control_index[task_id]: the shared deterministic control-op
      outcome for protocol tasks (cached by op name; 16 ops).
    Pure offline work: no network, no spend, no model calls.
    """
    rng = random.Random(SEED)
    offline_index: dict[tuple[str, str, int], dict[str, Any]] = {}
    prompts: dict[tuple[str, str], dict[str, str]] = {}
    control_by_op: dict[str, dict[str, Any]] = {}
    control_index: dict[str, dict[str, Any]] = {}
    for task in tasks:
        if task["control_op"] is not None:
            op = task["control_op"]["op"]
            if op not in control_by_op:
                control_by_op[op] = run_control_op(op)
            control_index[task["task_id"]] = control_by_op[op]
        order = list(CONDITIONS)
        rng.shuffle(order)
        caches: dict[str, dict[str, int]] = {c: {} for c in CONDITIONS}
        for repeat in range(1, 4):
            for condition in order:
                record = run_baseline(condition, task, caches[condition])
                offline_index[(task["task_id"], condition, repeat)] = {
                    "bytes_sent": record["bytes_sent"],
                    "bytes_total": record["bytes_total"],
                    "cache_hit_bytes": record["cache_hit_bytes"],
                    "completeness": record["completeness"],
                }
        for condition in CONDITIONS:
            payload, _, _, _ = build_payload(condition, task, {})
            prompts[(task["task_id"], condition)] = {
                "user_evidence": build_user_evidence(task, payload)}
    return offline_index, prompts, control_index


class MixAwareGuard:
    """Mix-aware cost guards for the live2 run (live2_cost_note.md §5).

    Guard (b) used to compare the trailing-1,000-call mean against
    live1's MIXED-task average ($0.000179/call). That misfires once the
    run crosses from protocol tasks (~$0.000076/call) into structured
    tasks (~$0.000337/call): a window of mostly structured tasks
    legitimately costs ~4.4x a protocol window. The 2026-11-28 trip at
    a $0.000372 window mean was exactly that — a task-mix effect, not
    a price anomaly (the window was 1 protocol / 999 structured;
    mix-expected mean $0.000337, ratio 1.10).

    The corrected guards compare like with like:
    (b) trailing-1,000-call mean vs the expected mean for that
        window's actual mix (protocol share x live2 protocol mean +
        structured share x live2 structured mean), tripping only above
        2x the expected mean. Per-family means are the live2 measured
        means to date: seeded from live2_runs.jsonl on resume, then
        updated live with every priced call.
    (a) full-run total extrapolated the same way: spent so far +
        remaining jobs per family at their measured means, tripping
        above $100. The old plain linear extrapolation understated the
        total while the completed sample was protocol-dominated
        ($20.39 at the trip vs $46.09 mix-aware).

    Pure state, no I/O: safe to unit-test offline (see
    test_guard_mixaware.py). All methods are called with the runner's
    guard_lock held.
    """

    WINDOW = 1000
    RATIO_LIMIT = Decimal("2")
    EXTRAPOLATED_LIMIT = Decimal("100")

    def __init__(self) -> None:
        self.window: deque[tuple[Decimal, str]] = deque(maxlen=self.WINDOW)
        self.window_sum = Decimal("0")
        self.spent = Decimal("0")
        self.priced_calls = 0
        self.family_spent = {"protocol": Decimal("0"),
                             "structured": Decimal("0")}
        self.family_calls = {"protocol": 0, "structured": 0}

    @staticmethod
    def family_of(task_id: str) -> str:
        return "protocol" if task_id.startswith("P") else "structured"

    def record(self, amount: str, family: str) -> None:
        amount = Decimal(amount)
        if len(self.window) == self.WINDOW:
            self.window_sum -= self.window[0][0]
        self.window.append((amount, family))
        self.window_sum += amount
        self.spent += amount
        self.priced_calls += 1
        self.family_spent[family] += amount
        self.family_calls[family] += 1

    def family_mean(self, family: str) -> Decimal | None:
        n = self.family_calls[family]
        if n:
            return self.family_spent[family] / n
        # No samples for this family yet: fall back to the overall mean
        # so the guard stays defined. Unknown is never treated as zero.
        if self.priced_calls:
            return self.spent / self.priced_calls
        return None

    def window_mean(self) -> Decimal | None:
        if not self.window:
            return None
        return self.window_sum / len(self.window)

    def window_mix(self) -> tuple[int, int]:
        n_protocol = sum(1 for _, f in self.window if f == "protocol")
        return n_protocol, len(self.window) - n_protocol

    def expected_window_mean(self) -> Decimal | None:
        """Mean the trailing window *should* have, given its mix."""
        if len(self.window) < self.WINDOW:
            return None
        n_protocol, n_structured = self.window_mix()
        mean_protocol = self.family_mean("protocol")
        mean_structured = self.family_mean("structured")
        if mean_protocol is None or mean_structured is None:
            return None
        return (Decimal(n_protocol) * mean_protocol
                + Decimal(n_structured) * mean_structured) / Decimal(self.WINDOW)

    def rolling_ratio(self) -> Decimal | None:
        """Trailing-window mean / mix-expected mean. None if undefined."""
        mean = self.window_mean()
        expected = self.expected_window_mean()
        if mean is None or expected is None or expected == 0:
            return None
        return mean / expected

    def extrapolated_total(self, remaining: dict[str, int]) -> Decimal | None:
        """Spent so far + remaining jobs per family at measured means."""
        total = self.spent
        for family, count in remaining.items():
            mean = self.family_mean(family)
            if mean is None:
                return None
            total += Decimal(count) * mean
        return total


class Runner:
    def __init__(self, seed: dict | None = None) -> None:
        self._k = {p: read_key(p) for p in LIVE_MODELS}
        self.ledger_lock = threading.Lock()
        self.write_lock = threading.Lock()
        self.local = threading.local()
        self.stores: list[Store] = []
        self.stores_lock = threading.Lock()
        self.stop_events = {p: threading.Event() for p in LIVE_MODELS}
        self.stop_reasons: dict[str, str] = {}
        self.global_stop = threading.Event()
        self.guard_tripped: str | None = None
        # RLock, not Lock: _trip_guard is reached from _check_guards
        # while guard_lock is already held, and _trip_guard calls
        # _write_progress, which also takes guard_lock. With a plain
        # Lock that re-acquisition deadlocks the runner on the first
        # guard trip (observed 2026-11-28: trip printed, process
        # stalled with all threads in futex_wait, never exited).
        self.guard_lock = threading.RLock()
        self.consecutive_failures = {p: 0 for p in LIVE_MODELS}
        self.fail_lock = threading.Lock()
        # Cost state lives in the mix-aware guard (single source of
        # truth); spent/priced_calls below are read-only views of it.
        # On resume the guard is seeded from live2_runs.jsonl so the
        # guards and the progress file stay cumulative across restarts
        # instead of resetting to zero mid-run.
        self.guard_state = MixAwareGuard()
        self.done = 0
        self.failed = 0
        self.family_jobs = {"protocol": 0, "structured": 0}
        self.total_by_family = {"protocol": 0, "structured": 0}
        if seed is not None:
            self.done = seed["done"]
            self.failed = seed["failed"]
            self.family_jobs = dict(seed["family_jobs"])
            self.total_by_family = dict(seed["total_by_family"])
            self.guard_state.spent = seed["spent"]
            self.guard_state.priced_calls = seed["priced_calls"]
            self.guard_state.family_spent = dict(seed["family_spent"])
            self.guard_state.family_calls = dict(seed["family_calls"])
            for amount, family in seed["window"]:
                self.guard_state.window.append((amount, family))
                self.guard_state.window_sum += amount
        self.not_attempted = 0
        self.redacted = 0
        self.harness_errors = 0
        self.started_at = _utc_now()
        # Ledger file: WAL mode once, before any worker opens it (see
        # the module docstring; the default delete journal costs
        # ~83 ms per commit on this disk).
        _setup = Store(LEDGER_DB)
        _setup.db.execute("PRAGMA journal_mode=WAL")
        _setup.close()

    # -- cost-state views (single source of truth: guard_state) --------
    @property
    def spent(self) -> Decimal:
        return self.guard_state.spent

    @property
    def priced_calls(self) -> int:
        return self.guard_state.priced_calls

    def _remaining_by_family(self) -> dict[str, int]:
        """Jobs still to run per family (total minus completed)."""
        return {f: self.total_by_family[f] - self.family_jobs[f]
                for f in ("protocol", "structured")}

    # -- adapters (one per thread per provider) -------------------------
    def adapter(self, provider: str) -> OpenAICompatibleAdapter:
        adapters = getattr(self.local, "adapters", None)
        if adapters is None:
            adapters = {}
            self.local.adapters = adapters
        if provider not in adapters:
            config = {"provider": provider, "model": LIVE_MODELS[provider],
                      "timeout_seconds": 60,
                      "api_key_version": "live2-w12-2026-11-28"}
            adapters[provider] = OpenAICompatibleAdapter(
                config, api_key=self._k[provider])
        return adapters[provider]

    # -- ledger: one Store per thread on the same file DB (SQLite
    # connections cannot cross threads), all operations serialized
    # through one lock so only one connection transacts at a time.
    # Ledger connections use WAL + synchronous=NORMAL (see the module
    # docstring): the default delete journal costs ~83 ms per commit
    # on this disk, which would cap the run at ~3 jobs/s. The WAL
    # mode is set once on the file in __init__; synchronous is
    # per-connection and set here for every new Store. ---
    def _ledger(self) -> CostLedger:
        ledger = getattr(self.local, "ledger", None)
        if ledger is None:
            store = Store(LEDGER_DB)
            store.db.execute("PRAGMA synchronous=NORMAL")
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

    def reserve_attempt(self, reservation_id: str, provider: str) -> str:
        """Reserve the worst case before a request is sent. Records the
        same entry usage.reserve would write (identical entry_id,
        component, value, unit, basis) directly through CostLedger
        .record, and returns the reserved worst-case amount for the
        matching settle call. Direct recording avoids settle()'s
        whole-ledger re-read (see the module docstring); the
        idempotency/conflict rule is enforced by record() itself."""
        identifier(reservation_id)
        worst = worst_case_reserve_usd(provider)
        with self.ledger_lock:
            self._ledger().record("demo", "live2-w12",
                                  reservation_id + ":reservation",
                                  "reservation", worst, "USD", "estimate")
        return worst

    def settle_attempt(self, reservation_id: str, worst: str,
                       actual: str | None) -> dict:
        """Settle a reservation against the actual usage. Records the
        same entries usage.settle would write (settlement + release of
        the unused remainder) directly through CostLedger.record, with
        the same actual <= reserved guard checked locally. With an
        unknown actual nothing is written and nothing is released,
        exactly as settle() specifies."""
        identifier(reservation_id)
        if actual is not None:
            decimal_text(actual)
        reserved = Decimal(worst)
        if actual is None:
            return {"reservation_id": reservation_id,
                    "status": "unknown_outcome",
                    "held": decimal_text(format(reserved, "f")),
                    "reason": "outcome unknown; reservation stays held"}
        actual_amount = Decimal(actual)
        if actual_amount > reserved:
            return {"reservation_id": reservation_id,
                    "status": "settlement_failed",
                    "reason": "actual cost exceeds the reserved worst case",
                    "actual": actual}
        with self.ledger_lock:
            try:
                self._ledger().record(
                    "demo", "live2-w12", reservation_id + ":settlement",
                    "settlement", actual, "USD", "provider_actual")
                released = reserved - actual_amount
                if released > 0:
                    self._ledger().record(
                        "demo", "live2-w12", reservation_id + ":release",
                        "reservation_release",
                        decimal_text(format(released, "f")),
                        "USD", "provider_actual")
            except RelayError as exc:
                return {"reservation_id": reservation_id,
                        "status": "settlement_failed",
                        "reason": str(exc), "actual": actual}
        return {"reservation_id": reservation_id, "status": "settled",
                "actual": decimal_text(actual),
                "released": decimal_text(format(reserved - actual_amount, "f"))}

    # -- cost guards (live2_cost_note.md §5, mix-aware) -----------------
    def _check_guards(self) -> None:
        """Evaluate both stop rules. Called with guard_lock held after
        the counters move. First trip wins and stops both arms."""
        if self.guard_tripped is not None:
            return
        jobs_done = self.done + self.failed
        if jobs_done >= GUARD_MIN_JOBS and jobs_done % GUARD_CHECK_EVERY == 0:
            extrapolated = self.guard_state.extrapolated_total(
                self._remaining_by_family())
            if (extrapolated is not None
                    and extrapolated > GUARD_EXTRAPOLATED_USD):
                self._trip_guard(
                    f"cost_guard_extrapolated_mix_aware: spent ${self.spent} "
                    f"plus {self._remaining_by_family()} remaining jobs at "
                    f"measured family means extrapolates to ${extrapolated} "
                    f"> ${GUARD_EXTRAPOLATED_USD}")
                return
        if (self.priced_calls >= GUARD_MIN_PRICED
                and self.priced_calls % GUARD_CHECK_EVERY == 0
                and len(self.guard_state.window) == 1000):
            ratio = self.guard_state.rolling_ratio()
            if ratio is not None and ratio > MixAwareGuard.RATIO_LIMIT:
                mean = self.guard_state.window_mean()
                expected = self.guard_state.expected_window_mean()
                n_protocol, n_structured = self.guard_state.window_mix()
                self._trip_guard(
                    f"cost_guard_rolling_unit_mix_aware: trailing-1000-call "
                    f"mean ${mean}/call is {ratio}x the mix-expected "
                    f"${expected}/call (window: {n_protocol} protocol / "
                    f"{n_structured} structured)")

    def _trip_guard(self, reason: str) -> None:
        self.guard_tripped = reason
        self.global_stop.set()
        for provider in LIVE_MODELS:
            self.stop_events[provider].set()
            self.stop_reasons.setdefault(provider, reason)
        print("COST GUARD TRIPPED: " + reason, file=sys.stderr)
        self._write_progress()

    def _write_progress(self) -> None:
        # The whole write (snapshot + render + tmp write + replace) is
        # serialized under guard_lock: concurrent progress writes share
        # one .tmp path, and an unserialized pair can publish a torn or
        # stale file. Safe to call while guard_lock is already held
        # (RLock; _trip_guard does exactly that).
        with self.guard_lock:
            jobs_done = self.done + self.failed
            spent = self.spent
            priced = self.priced_calls
            rolling_mean = self.guard_state.window_mean()
            expected_mean = self.guard_state.expected_window_mean()
            ratio = self.guard_state.rolling_ratio()
            n_protocol, n_structured = self.guard_state.window_mix()
            extrapolated = self.guard_state.extrapolated_total(
                self._remaining_by_family())
            progress = {
                "experiment_id": EXPERIMENT_ID,
                "started_at": self.started_at,
                "updated_at": _utc_now(),
                "jobs_planned": TOTAL_JOBS,
                "jobs_done": jobs_done,
                "task_passed": self.done,
                "failed": self.failed,
                "not_attempted": self.not_attempted,
                "harness_errors": self.harness_errors,
                "priced_calls": priced,
                "spent_usd": format(spent, "f"),
                # Mix-aware extrapolation (live2_cost_note.md §5): spent
                # + remaining jobs per family at measured family means.
                "extrapolated_total_usd": (
                    format(extrapolated, "f") if extrapolated is not None else None),
                "extrapolated_total_basis": "mix_aware",
                "rolling_1000_mean_usd_per_call": (
                    format(rolling_mean, "f") if rolling_mean is not None else None),
                "rolling_1000_expected_mean_usd_per_call": (
                    format(expected_mean, "f") if expected_mean is not None else None),
                "rolling_1000_ratio_vs_expected": (
                    format(ratio, "f") if ratio is not None else None),
                "rolling_1000_mix": {"protocol": n_protocol,
                                     "structured": n_structured},
                "family_means_usd_per_call": {
                    f: (format(self.guard_state.family_mean(f), "f")
                        if self.guard_state.family_mean(f) is not None else None)
                    for f in ("protocol", "structured")},
                "family_jobs_done": dict(self.family_jobs),
                "guard_tripped": self.guard_tripped,
                "arm_status": {
                    p: ("stopped: " + self.stop_reasons[p]
                        if self.stop_events[p].is_set() else "ok")
                    for p in LIVE_MODELS},
            }
            rendered = json.dumps(progress, ensure_ascii=False, indent=2)
            tmp = PROGRESS_FILE.with_suffix(".tmp")
            tmp.write_text(rendered + "\n", encoding="utf-8")
            os.replace(tmp, PROGRESS_FILE)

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
        if record.get("status") == "completed":
            self.done += 1
        elif record.get("status") == "failed":
            self.failed += 1
        if record.get("status") in ("completed", "failed"):
            self.family_jobs[MixAwareGuard.family_of(record["task_id"])] += 1
        jobs_done = self.done + self.failed
        with self.guard_lock:
            self._check_guards()
        if jobs_done % GUARD_CHECK_EVERY == 0:
            self._write_progress()

    # -- one job ----------------------------------------------------------
    def run_job(self, job: dict, prompt: dict, offline: dict,
                control: dict | None) -> None:
        provider = job["provider"]
        if self.global_stop.is_set() or self.stop_events[provider].is_set():
            self.not_attempted += 1
            return
        attempts: list[dict] = []
        adapter = self.adapter(provider)
        record: dict[str, Any] = {
            "schema_version": "relaypatch.handoff/0.1",
            "experiment_id": EXPERIMENT_ID,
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
            if self.global_stop.is_set():
                self.not_attempted += 1
                return
            attempt_no += 1
            reservation_id = (f"live2-{provider}-{job['task_id']}-"
                              f"{job['condition']}-r{job['repeat']}-a{attempt_no}")
            now = datetime.datetime.now(datetime.timezone.utc)
            slot = deepseek_rate_slot(now) if provider == "deepseek" else None
            worst = self.reserve_attempt(reservation_id, provider)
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
                settlement = self.settle_attempt(reservation_id, worst, None)
                attempts.append({
                    "attempt": attempt_no,
                    "utc_time": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "rate_slot": slot, "outcome": "transport_error",
                    "error_code": code, "error": str(exc),
                    "latency_seconds": latency,
                    "reservation_id": reservation_id,
                    "settlement": settlement})
                if code == "authentication_error":
                    self.stop_arm(provider, "authentication_error: credential invalid; arm stopped, no retry")
                    record["status"] = "failed"
                    record["reason"] = "authentication_error"
                    record["attempts"] = attempts
                    record["task_passed"] = False
                    self.append_record(record)
                    return
                if code == "rate_limited":
                    # Bounded retry with Retry-After; rate limits do not
                    # count toward the circuit breaker.
                    if attempt_no < MAX_ATTEMPTS_RATE_LIMITED:
                        time.sleep(_retry_after_seconds(str(exc)))
                        continue
                elif code == "timeout":
                    with self.fail_lock:
                        self.consecutive_failures[provider] += 1
                    if attempt_no < MAX_ATTEMPTS_TIMEOUT:
                        time.sleep(5)
                        continue
                elif code == "server_error":
                    with self.fail_lock:
                        self.consecutive_failures[provider] += 1
                    if attempt_no < MAX_ATTEMPTS_SERVER_ERROR:
                        time.sleep(10)
                        continue
                else:
                    with self.fail_lock:
                        self.consecutive_failures[provider] += 1
                if self.consecutive_failures[provider] >= CIRCUIT_BREAKER_CONSECUTIVE:
                    self.stop_arm(provider, f"{CIRCUIT_BREAKER_CONSECUTIVE} consecutive non-rate-limit transport failures")
                record["status"] = "failed"
                record["reason"] = "transport_error:" + code
                record["attempts"] = attempts
                record["task_passed"] = False
                self.append_record(record)
                return
            latency = round(time.perf_counter() - start, 3)
            with self.fail_lock:
                self.consecutive_failures[provider] = 0
            usage = completed["normalized_usage"]
            priced = price_attempt(provider, usage, slot)
            settlement = self.settle_attempt(reservation_id, worst,
                                             priced["amount"])
            with self.guard_lock:
                self.guard_state.record(
                    priced["amount"],
                    MixAwareGuard.family_of(job["task_id"]))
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
                self.append_record(record)
                return
            record["answer"] = answer
            task = TASK_BY_ID[job["task_id"]]
            record["score"] = score_live_answer(task, answer, control)
            record["task_passed"] = bool(record["score"]["passed"])
            record["status"] = "completed"
            self.append_record(record)
            return

    def safe_run_job(self, job: dict, prompt: dict, offline: dict,
                     control: dict | None) -> None:
        """A harness error is a failed run with a named reason, never a
        crash that loses the wave: the record is written and the run
        continues (preregistration: excluded only if the harness errors,
        listed with reasons)."""
        try:
            self.run_job(job, prompt, offline, control)
        except Exception as exc:  # noqa: BLE001 - harness failure path
            self.harness_errors += 1
            print(f"HARNESS ERROR {job['key']}: {type(exc).__name__}: {exc}",
                  file=sys.stderr)
            try:
                self.append_record({
                    "schema_version": "relaypatch.handoff/0.1",
                    "experiment_id": EXPERIMENT_ID,
                    "provider": job["provider"],
                    "configured_model": LIVE_MODELS[job["provider"]],
                    "task_id": job["task_id"], "condition": job["condition"],
                    "repeat": job["repeat"], "stratum": job["stratum"],
                    "key": job["key"], "status": "failed",
                    "reason": f"harness_error: {type(exc).__name__}: {exc}",
                    "attempts": [], "task_passed": False})
            except Exception as exc2:  # noqa: BLE001 - record unwritable
                print(f"HARNESS ERROR record unwritable for {job['key']}: {exc2}",
                      file=sys.stderr)

    def stop_arm(self, provider: str, reason: str) -> None:
        self.stop_reasons[provider] = reason
        self.stop_events[provider].set()
        print(f"ARM STOPPED {provider}: {reason}", file=sys.stderr)


TASK_BY_ID: dict[str, dict[str, Any]] = {}


def load_resume_state() -> tuple[set[str], dict]:
    """Single pass over live2_runs.jsonl for resume: the completed keys
    plus the cost state the mix-aware guards need (per-family spent and
    counts, trailing-1,000 priced window, done/failed counts). The 62
    orphaned settlements in the ledger have no JSONL record, so they
    are correctly absent here: their keys resume and are re-run, and
    their old settlements stay out of every total (see
    live2_cost_note.md §6)."""
    completed: set[str] = set()
    seed: dict = {
        "done": 0, "failed": 0,
        "family_jobs": {"protocol": 0, "structured": 0},
        "spent": Decimal("0"), "priced_calls": 0,
        "family_spent": {"protocol": Decimal("0"),
                         "structured": Decimal("0")},
        "family_calls": {"protocol": 0, "structured": 0},
        "window": [],  # list of (Decimal amount, family), last 1,000 priced
        "total_by_family": {"protocol": 0, "structured": 0},
    }
    if RUNS_JSONL.is_file():
        for line in RUNS_JSONL.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("status") not in ("completed", "failed"):
                continue
            completed.add(record["key"])
            family = MixAwareGuard.family_of(record["task_id"])
            seed["family_jobs"][family] += 1
            if record["status"] == "completed":
                seed["done"] += 1
            else:
                seed["failed"] += 1
            for attempt in record.get("attempts", []):
                if (attempt.get("outcome") == "success"
                        and attempt.get("priced_usd")):
                    amount = Decimal(attempt["priced_usd"])
                    seed["spent"] += amount
                    seed["priced_calls"] += 1
                    seed["family_spent"][family] += amount
                    seed["family_calls"][family] += 1
                    seed["window"].append((amount, family))
    seed["window"] = seed["window"][-MixAwareGuard.WINDOW:]
    return completed, seed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the W12 live2 arm.")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS,
                        help="parallel workers (default 16)")
    parser.add_argument("--providers", nargs="*", default=None,
                        choices=["openai", "deepseek"],
                        help="run only these providers (default: both). "
                        "Lets one arm be stopped without touching the "
                        "other; the frozen preregistration is unchanged "
                        "and the stopped arm's jobs simply stay unrun.")
    parser.add_argument("--limit", type=int, default=None,
                        help="run only the first N jobs (resuming still applies)")
    parser.add_argument("--smoke", action="store_true",
                        help="run 8 jobs only: P01+S01 x B1+B5 x repeat 1 x both providers")
    args = parser.parse_args(argv)
    # -- single instance: a second invocation must never run beside a
    # live one (it would resume the same jobs and double-spend). The
    # lock is held for the process lifetime; the watchdog supervisor
    # also checks pgrep before launching. ---
    global _LOCK_FD
    import fcntl
    _LOCK_FD = open(LOCK_FILE, "w", encoding="utf-8")
    try:
        fcntl.flock(_LOCK_FD.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("another live2 runner is already running; refusing to start",
              file=sys.stderr)
        return 2
    # -- pre-flight: frozen design, cost-note authorization, keys --------
    if not PREREG.is_file():
        print("live2 preregistration missing; refusing to spend", file=sys.stderr)
        return 2
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    if prereg.get("experiment_id") != EXPERIMENT_ID:
        print("preregistration experiment_id mismatch; refusing to spend",
              file=sys.stderr)
        return 2
    if prompt_hash() != prereg["prompt"]["system_prompt_sha256"]:
        print("frozen prompt changed since the preregistration; refusing to spend",
              file=sys.stderr)
        return 2
    if not COST_NOTE.is_file():
        print("live2 cost note missing; refusing to spend", file=sys.stderr)
        return 2
    if not TASKS_FILE.is_file():
        print("live2 task list missing; refusing to spend", file=sys.stderr)
        return 2
    tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
    if list_sha256(tasks) != prereg["task_list_sha256"]:
        print("live2 task list hash mismatch; refusing to spend", file=sys.stderr)
        return 2
    global TASK_BY_ID
    TASK_BY_ID = {t["task_id"]: t for t in tasks}
    if len(TASK_BY_ID) != len(tasks):
        print("duplicate task ids; refusing to spend", file=sys.stderr)
        return 2
    RUNS_JSONL.parent.mkdir(parents=True, exist_ok=True)
    completed, seed = load_resume_state()
    print(f"resuming: {len(completed)} runs already recorded "
          f"(spent ${seed['spent']}, priced {seed['priced_calls']}; "
          f"protocol mean ${seed['family_spent']['protocol'] / seed['family_calls']['protocol'] if seed['family_calls']['protocol'] else 'n/a'}/call, "
          f"structured mean ${seed['family_spent']['structured'] / seed['family_calls']['structured'] if seed['family_calls']['structured'] else 'n/a'}/call)",
          file=sys.stderr)
    print("building offline reference (no spend)...", file=sys.stderr)
    t0 = time.perf_counter()
    offline_index, prompts, control_index = build_offline_reference(tasks)
    print(f"offline reference built in {time.perf_counter() - t0:.1f}s: "
          f"{len(offline_index)} records, {len(prompts)} prompts",
          file=sys.stderr)
    jobs = [j for j in job_list(tasks, seed=SEED, repeats=3)
            if j["key"] not in completed]
    if args.providers:
        jobs = [j for j in jobs if j["provider"] in args.providers]
        print(f"provider filter: only {args.providers} "
              f"({len(jobs)} jobs in scope)", file=sys.stderr)
    # Total jobs per family *in scope for this invocation*: completed
    # jobs (seeded) plus the jobs this run will attempt. For a full run
    # that is the frozen 244,980; for a --providers subset it is only
    # that subset, so the mix-aware extrapolated-total guard (a) does
    # not count jobs this run will never attempt.
    for family in ("protocol", "structured"):
        seed["total_by_family"][family] = seed["family_jobs"][family]
    for job in jobs:
        seed["total_by_family"][
            MixAwareGuard.family_of(job["task_id"])] += 1
    if args.smoke:
        smoke_keys = {
            run_key(p, t, c, 1)
            for p in ("openai", "deepseek")
            for t in ("P01_repeat_ack", "S01_tax_gbp")
            for c in ("B1_native_handoff", "B5_relaypatch")}
        jobs = [j for j in jobs if j["key"] in smoke_keys]
    if args.limit is not None:
        jobs = jobs[: args.limit]
    print(f"jobs to run: {len(jobs)} of {TOTAL_JOBS} "
          f"({len(completed)} already recorded)", file=sys.stderr)
    runner = Runner(seed)
    try:
        for repeat in (1, 2, 3):
            if runner.global_stop.is_set():
                break
            wave = [j for j in jobs if j["repeat"] == repeat]
            if not wave:
                continue
            print(f"wave repeat={repeat}: {len(wave)} jobs", file=sys.stderr)
            for chunk_start in range(0, len(wave), CHUNK_SIZE):
                if runner.global_stop.is_set():
                    break
                chunk = wave[chunk_start:chunk_start + CHUNK_SIZE]
                with ThreadPoolExecutor(max_workers=args.workers) as pool:
                    futures = [pool.submit(
                        runner.safe_run_job, job,
                        prompts[(job["task_id"], job["condition"])],
                        offline_index[(job["task_id"], job["condition"],
                                       job["repeat"])],
                        control_index.get(job["task_id"]))
                        for job in chunk]
                    for future in futures:
                        future.result()
                jobs_done = runner.done + runner.failed
                print(f"progress: {jobs_done} done "
                      f"(passed {runner.done}, failed {runner.failed}, "
                      f"not_attempted {runner.not_attempted}), "
                      f"spent ${runner.spent}", file=sys.stderr)
        with runner.ledger_lock:
            ledger_report = runner._ledger().report("demo", "live2-w12")
            held_reservations = held(runner._ledger(), "demo", "live2-w12")
    finally:
        runner.close_stores()
    runner._write_progress()
    summary = {"status": "LIVE2_RUN_DONE",
               "experiment_id": EXPERIMENT_ID,
               "jobs_attempted": len(jobs),
               "task_passed": runner.done, "failed": runner.failed,
               "not_attempted": runner.not_attempted,
               "harness_errors": runner.harness_errors,
               "redacted_records": runner.redacted,
               "spent_usd": format(runner.spent, "f"),
               "priced_calls": runner.priced_calls,
               "guard_tripped": runner.guard_tripped,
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
    return 0 if runner.guard_tripped is None else 3


if __name__ == "__main__":
    raise SystemExit(main())
