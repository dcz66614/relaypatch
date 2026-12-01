"""Offline tests for the mix-aware cost guards (run_live2.py).

No spend, no model calls, no network: the Runner is built (it reads
key files for shape only and opens the ledger read-only in practice),
and the guards are exercised on the real live2_runs.jsonl seed plus
synthetic states. Run with `timeout 120` from the handoff root:
    relaypatch/.venv-probe/bin/python artifacts/W12/test_guard_mixaware.py

What is covered:
1. load_resume_state() reproduces the 50,319-record checkpoint, cross-
   checked against an independent re-scan of the JSONL.
2. The 2026-11-28 false trip does NOT recur: the real trailing window
   (1 protocol / 999 structured, mean $0.000372) has ratio ~1.10
   against its mix-expected mean — under the 2x line.
3. A genuinely expensive window DOES trip: synthetic state with ratio
   ~2.5 trips guard (b) through the real Runner._check_guards path.
4. Guard (a) is mix-aware: the seeded extrapolation is ~$46.09, and a
   synthetic expensive state trips (a) above $100.
5. Progress output carries the new mix-aware fields.
"""
import json
import sys
from collections import deque
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))
sys.path.insert(0, str(ROOT / "artifacts" / "W12"))
import run_live2  # noqa: E402

RUNS = ROOT / "artifacts" / "W12" / "results" / "live2_runs.jsonl"
TMP_PROGRESS = Path("/tmp/test_mixaware_progress.json")


def independent_scan():
    """Recompute the seed numbers with a separate loop (not the code
    under test) so the seed check is a real cross-check."""
    fam_spent = {"protocol": Decimal("0"), "structured": Decimal("0")}
    fam_calls = {"protocol": 0, "structured": 0}
    fam_jobs = {"protocol": 0, "structured": 0}
    spent = Decimal("0")
    priced = 0
    done = failed = 0
    window = []
    keys = set()
    for line in RUNS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        keys.add(r["key"])
        fam = "protocol" if r["task_id"].startswith("P") else "structured"
        fam_jobs[fam] += 1
        if r["status"] == "completed":
            done += 1
        else:
            failed += 1
        for a in r.get("attempts", []):
            if a.get("outcome") == "success" and a.get("priced_usd"):
                amt = Decimal(a["priced_usd"])
                spent += amt
                priced += 1
                fam_spent[fam] += amt
                fam_calls[fam] += 1
                window.append((amt, fam))
    return {"keys": keys, "spent": spent, "priced": priced, "done": done,
            "failed": failed, "fam_spent": fam_spent, "fam_calls": fam_calls,
            "fam_jobs": fam_jobs, "window": window[-1000:]}


def test_seed_matches_independent_scan():
    completed, seed = run_live2.load_resume_state()
    ind = independent_scan()
    assert completed == ind["keys"], "key set differs"
    assert len(completed) == 50319, len(completed)
    assert seed["done"] == ind["done"] == 50312, seed["done"]
    assert seed["failed"] == ind["failed"] == 7, seed["failed"]
    assert seed["spent"] == ind["spent"] == Decimal("4.254795549"), seed["spent"]
    assert seed["priced_calls"] == ind["priced"] == 50312
    assert seed["family_jobs"] == ind["fam_jobs"] == {"protocol": 48720,
                                                      "structured": 1599}
    assert seed["family_calls"] == ind["fam_calls"] == {"protocol": 48713,
                                                        "structured": 1599}
    assert seed["family_spent"] == ind["fam_spent"]
    assert seed["window"] == ind["window"]
    n_p, n_s = sum(1 for _, f in seed["window"] if f == "protocol"), \
        sum(1 for _, f in seed["window"] if f == "structured")
    assert (n_p, n_s) == (1, 999), (n_p, n_s)
    print("seed matches independent scan: 50,319 keys, spent $4.254795549")


def test_false_trip_does_not_recur():
    """The real trailing window replayed through the guard: ratio ~1.10."""
    _, seed = run_live2.load_resume_state()
    guard = run_live2.MixAwareGuard()
    guard.spent = seed["spent"]
    guard.priced_calls = seed["priced_calls"]
    guard.family_spent = dict(seed["family_spent"])
    guard.family_calls = dict(seed["family_calls"])
    for amount, family in seed["window"]:
        guard.window.append((amount, family))
        guard.window_sum += amount
    mean = guard.window_mean()
    expected = guard.expected_window_mean()
    ratio = guard.rolling_ratio()
    assert mean == Decimal("0.000371973936"), mean
    assert ratio is not None and Decimal("1.0") < ratio < Decimal("1.2"), ratio
    assert expected is not None and ratio < guard.RATIO_LIMIT
    # Mix-aware extrapolation matches the parent's $46.09.
    remaining = {"protocol": 140004 - 48720, "structured": 104976 - 1599}
    total = guard.extrapolated_total(remaining)
    assert total is not None and Decimal("46.0") < total < Decimal("46.2"), total
    print(f"false trip replay: window mean ${mean}, expected ${expected}, "
          f"ratio {ratio:.4f} (< 2, no trip); extrapolated total ${total:.2f}")


def test_runner_no_trip_on_real_state():
    """Real seed through Runner._check_guards: the check fires
    (priced_calls padded to a multiple of 100) and does not trip."""
    run_live2.PROGRESS_FILE = TMP_PROGRESS
    _, seed = run_live2.load_resume_state()
    seed["total_by_family"] = {"protocol": 140004, "structured": 104976}
    runner = run_live2.Runner(seed)
    # Pad priced_calls to a multiple of 100 at the structured mean so
    # the (b) check actually evaluates (seeded 50,312 % 100 == 12).
    structured_mean = seed["family_spent"]["structured"] / seed["family_calls"]["structured"]
    for _ in range(88):
        runner.guard_state.record(structured_mean, "structured")
    assert runner.priced_calls % 100 == 0, runner.priced_calls
    with runner.guard_lock:
        runner._check_guards()
    assert runner.guard_tripped is None, runner.guard_tripped
    runner._write_progress()
    progress = json.loads(TMP_PROGRESS.read_text())
    assert progress["rolling_1000_ratio_vs_expected"] is not None
    assert Decimal(progress["rolling_1000_ratio_vs_expected"]) < 2
    assert progress["extrapolated_total_basis"] == "mix_aware"
    assert Decimal(progress["extrapolated_total_usd"]) < 100
    assert progress["rolling_1000_mix"] == {"protocol": 0, "structured": 1000}
    print("runner on real state: no trip; progress carries mix-aware fields")


def test_runner_trips_on_expensive_window():
    """Synthetic state, ratio 3.0: guard (b) trips through the real path."""
    run_live2.PROGRESS_FILE = TMP_PROGRESS
    seed = {
        "done": 20000, "failed": 0,
        "family_jobs": {"protocol": 10000, "structured": 10000},
        "spent": Decimal("1.50"), "priced_calls": 20000,
        "family_spent": {"protocol": Decimal("0.50"),
                         "structured": Decimal("1.00")},
        "family_calls": {"protocol": 10000, "structured": 10000},
        "window": [(Decimal("0.0003"), "structured")] * 1000,
        "total_by_family": {"protocol": 140004, "structured": 104976},
    }
    runner = run_live2.Runner(seed)
    with runner.guard_lock:
        runner._check_guards()
    assert runner.guard_tripped is not None, "expensive window did not trip"
    assert "mix_aware" in runner.guard_tripped, runner.guard_tripped
    assert "rolling_unit" in runner.guard_tripped, runner.guard_tripped
    progress = json.loads(TMP_PROGRESS.read_text())
    assert progress["guard_tripped"] == runner.guard_tripped
    ratio = Decimal(progress["rolling_1000_ratio_vs_expected"])
    assert ratio > 2, ratio
    print(f"runner on expensive window: tripped (b), ratio {ratio:.2f}")


def test_guard_a_trips_when_expensive():
    """Synthetic state: mix-aware extrapolation > $100 trips guard (a)."""
    run_live2.PROGRESS_FILE = TMP_PROGRESS
    seed = {
        "done": 900, "failed": 100,
        "family_jobs": {"protocol": 900, "structured": 100},
        "spent": Decimal("50"), "priced_calls": 1000,
        "family_spent": {"protocol": Decimal("0.90"),
                         "structured": Decimal("49.10")},
        "family_calls": {"protocol": 900, "structured": 100},
        "window": [],
        "total_by_family": {"protocol": 140004, "structured": 104976},
    }
    runner = run_live2.Runner(seed)
    extrapolated = runner.guard_state.extrapolated_total(
        runner._remaining_by_family())
    assert extrapolated is not None and extrapolated > 100, extrapolated
    with runner.guard_lock:
        runner._check_guards()
    assert runner.guard_tripped is not None, "expensive total did not trip"
    assert "extrapolated_mix_aware" in runner.guard_tripped
    print(f"guard (a) trips: extrapolated ${extrapolated:.2f} > $100")


def test_family_mean_fallback():
    guard = run_live2.MixAwareGuard()
    assert guard.family_mean("protocol") is None
    assert guard.extrapolated_total({"protocol": 10}) is None
    guard.record("0.0002", "protocol")
    # Structured has no samples: falls back to the overall mean.
    assert guard.family_mean("structured") == Decimal("0.0002")
    print("family_mean fallback: undefined -> overall mean, never zero")


def main():
    test_seed_matches_independent_scan()
    test_false_trip_does_not_recur()
    test_runner_no_trip_on_real_state()
    test_runner_trips_on_expensive_window()
    test_guard_a_trips_when_expensive()
    test_family_mean_fallback()
    print("ALL MIX-AWARE GUARD TESTS PASSED")


if __name__ == "__main__":
    main()
