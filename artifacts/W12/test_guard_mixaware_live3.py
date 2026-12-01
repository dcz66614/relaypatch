"""Offline tests for the per-cell mix-aware cost guards (run_live3.py).

No spend, no model calls, no network: the Runner is built (it reads
key files for shape only and opens the ledger read-only in practice),
and the guards are exercised on the real live3_runs.jsonl seed (the
48,876 carried live2 openai records) plus synthetic states. Run with
`timeout 120` from the handoff root:
    relaypatch/.venv-probe/bin/python artifacts/W12/test_guard_mixaware_live3.py

What is covered:
1. load_resume_state() reproduces the carried 48,876-record seed,
   cross-checked against an independent re-scan of the JSONL.
2. The real trailing window (1,000 protocol/openai, mean $0.0000663)
   has ratio ~1.006 against its cell-expected mean — under the 2x
   line; the seeded extrapolation is ~$12.13 (openai only, deepseek
   $0), far under $100.
3. A pure-openai-structured window does NOT trip even after the
   deepseek cells have accumulated $0 calls: the per-cell expected
   mean uses the openai structured cell mean, not a family mean
   diluted by free deepseek calls (a family-only guard would see
   ratio ~2.0 and false-trip on exactly this mix).
4. A genuinely expensive window DOES trip: synthetic state with ratio
   ~2.5 trips guard (b) through the real Runner._check_guards path.
5. Guard (a) is per-cell mix-aware: the seeded extrapolation is
   ~$12.13, and a synthetic expensive state trips (a) above $100.
6. Progress output carries the new per-cell mix-aware fields.
7. Cell-mean fallbacks: a deepseek cell with no samples is $0 by
   design (relay credit 0, verified); an openai cell with no samples
   falls back to the overall mean, never zero.
"""
import json
import sys
from collections import Counter, deque
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))
sys.path.insert(0, str(ROOT / "artifacts" / "W12"))
import run_live3  # noqa: E402

RUNS = ROOT / "artifacts" / "W12" / "results" / "live3_runs.jsonl"
TMP_PROGRESS = Path("/tmp/test_mixaware_live3_progress.json")
FULL_SCOPE = {("protocol", "openai"): 70002,
              ("structured", "openai"): 52488,
              ("protocol", "deepseek"): 70002,
              ("structured", "deepseek"): 52488}


def independent_scan():
    """Recompute the seed numbers with a separate loop (not the code
    under test) so the seed check is a real cross-check."""
    cell_spent = {(f, p): Decimal("0") for f in ("protocol", "structured")
                  for p in ("openai", "deepseek")}
    cell_calls = {(f, p): 0 for f in ("protocol", "structured")
                  for p in ("openai", "deepseek")}
    cell_jobs = dict(cell_calls)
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
        cell = ("protocol" if r["task_id"].startswith("P") else "structured",
                r["provider"])
        cell_jobs[cell] += 1
        if r["status"] == "completed":
            done += 1
        else:
            failed += 1
        for a in r.get("attempts", []):
            if a.get("outcome") == "success" and a.get("priced_usd"):
                amt = Decimal(a["priced_usd"])
                spent += amt
                priced += 1
                cell_spent[cell] += amt
                cell_calls[cell] += 1
                window.append((amt, cell[0], cell[1]))
    return {"keys": keys, "spent": spent, "priced": priced, "done": done,
            "failed": failed, "cell_spent": cell_spent,
            "cell_calls": cell_calls, "cell_jobs": cell_jobs,
            "window": window[-1000:]}


def test_seed_matches_independent_scan():
    completed, seed = run_live3.load_resume_state()
    ind = independent_scan()
    assert completed == ind["keys"], "key set differs"
    assert len(completed) == 48876, len(completed)
    assert seed["done"] == ind["done"] == 48876, seed["done"]
    assert seed["failed"] == ind["failed"] == 0, seed["failed"]
    assert seed["spent"] == ind["spent"] == Decimal("4.5853060"), seed["spent"]
    assert seed["priced_calls"] == ind["priced"] == 48876
    assert seed["cell_jobs"] == ind["cell_jobs"] == {
        ("protocol", "openai"): 31236, ("protocol", "deepseek"): 0,
        ("structured", "openai"): 17640, ("structured", "deepseek"): 0}
    assert seed["cell_calls"] == ind["cell_calls"]
    assert seed["cell_spent"] == ind["cell_spent"] == {
        ("protocol", "openai"): Decimal("2.0602890"),
        ("protocol", "deepseek"): Decimal("0"),
        ("structured", "openai"): Decimal("2.5250170"),
        ("structured", "deepseek"): Decimal("0")}
    assert seed["window"] == ind["window"]
    cells = Counter((f, p) for _, f, p in seed["window"])
    assert cells == {("protocol", "openai"): 1000}, cells
    print("seed matches independent scan: 48,876 carried openai keys, "
          "spent $4.5853060, window 1,000 protocol/openai")


def test_real_window_no_trip_and_extrapolation():
    """The real trailing window replayed through the guard: ratio ~1.006."""
    _, seed = run_live3.load_resume_state()
    guard = run_live3.MixAwareGuard()
    guard.spent = seed["spent"]
    guard.priced_calls = seed["priced_calls"]
    guard.cell_spent = dict(seed["cell_spent"])
    guard.cell_calls = dict(seed["cell_calls"])
    for amount, family, provider in seed["window"]:
        guard.window.append((amount, family, provider))
        guard.window_sum += amount
    mean = guard.window_mean()
    expected = guard.expected_window_mean()
    ratio = guard.rolling_ratio()
    assert mean == Decimal("0.0000663275"), mean
    assert ratio is not None and Decimal("1.0") < ratio < Decimal("1.1"), ratio
    assert expected is not None and ratio < guard.RATIO_LIMIT
    # Per-cell extrapolation: openai only (deepseek $0), ~$12.13.
    remaining = {cell: FULL_SCOPE[cell] - seed["cell_jobs"][cell]
                 for cell in FULL_SCOPE}
    total = guard.extrapolated_total(remaining)
    assert total is not None and Decimal("12.0") < total < Decimal("12.3"), total
    print(f"real window: mean ${mean}, expected ${expected}, "
          f"ratio {ratio:.4f} (< 2, no trip); extrapolated total ${total:.2f}")


def test_runner_no_trip_on_real_state():
    """Real seed through Runner._check_guards: the check fires
    (priced_calls padded to a multiple of 100) and does not trip."""
    run_live3.PROGRESS_FILE = TMP_PROGRESS
    _, seed = run_live3.load_resume_state()
    seed["total_by_cell"] = dict(FULL_SCOPE)
    runner = run_live3.Runner(seed)
    # Pad priced_calls to a multiple of 100 at the protocol/openai
    # mean so the (b) check actually evaluates (48,876 % 100 == 76).
    protocol_mean = (seed["cell_spent"][("protocol", "openai")]
                     / seed["cell_calls"][("protocol", "openai")])
    for _ in range(24):
        runner.guard_state.record(protocol_mean, "protocol", "openai")
    assert runner.priced_calls % 100 == 0, runner.priced_calls
    with runner.guard_lock:
        runner._check_guards()
    assert runner.guard_tripped is None, runner.guard_tripped
    runner._write_progress()
    progress = json.loads(TMP_PROGRESS.read_text())
    assert progress["rolling_1000_ratio_vs_expected"] is not None
    assert Decimal(progress["rolling_1000_ratio_vs_expected"]) < 2
    assert progress["extrapolated_total_basis"] == "mix_aware_per_cell"
    assert Decimal(progress["extrapolated_total_usd"]) < 100
    assert progress["rolling_1000_cells"] == {"protocol/openai": 1000}
    assert progress["cell_means_usd_per_call"]["protocol/deepseek"] == "0"
    assert progress["cell_jobs_done"]["protocol/openai"] == 31236
    print("runner on real state: no trip; progress carries per-cell fields")


def test_pure_openai_structured_window_no_trip():
    """The regression the per-cell guard exists for: after the deepseek
    cells have accumulated $0 calls, a window of pure openai structured
    calls at the openai structured mean must NOT trip. A family-only
    guard would compare it against the structured family mean diluted
    by free deepseek calls (~$0.0000716) and see ratio ~2.0."""
    guard = run_live3.MixAwareGuard()
    # Rounded cell means (7 significant digits): the live2 measured
    # means have 28 significant digits, and accumulating 1,000 of
    # those in Decimal's 28-digit default context loses the last
    # digit — the production priced amounts have far fewer digits, so
    # this is a test-only rounding, not a guard change.
    protocol_mean = Decimal("0.0000659588")
    structured_mean = Decimal("0.0001431416")
    for _ in range(10000):
        guard.record(protocol_mean, "protocol", "openai")
        guard.record(structured_mean, "structured", "openai")
        guard.record("0", "protocol", "deepseek")
        guard.record("0", "structured", "deepseek")
    for _ in range(1000):
        guard.record(structured_mean, "structured", "openai")
    assert guard.window_cells() == {("structured", "openai"): 1000}
    assert guard.window_mean() == structured_mean
    assert guard.expected_window_mean() == structured_mean
    assert guard.rolling_ratio() == 1
    # Through the real Runner path (priced_calls 41,000 % 100 == 0,
    # jobs_done 41,000 % 100 == 0, so both guards evaluate).
    run_live3.PROGRESS_FILE = TMP_PROGRESS
    seed = {
        "done": 41000, "failed": 0,
        "cell_jobs": {("protocol", "openai"): 10000,
                      ("structured", "openai"): 11000,
                      ("protocol", "deepseek"): 10000,
                      ("structured", "deepseek"): 10000},
        "spent": guard.spent, "priced_calls": guard.priced_calls,
        "cell_spent": dict(guard.cell_spent),
        "cell_calls": dict(guard.cell_calls),
        "window": list(guard.window),
        "total_by_cell": dict(FULL_SCOPE),
    }
    runner = run_live3.Runner(seed)
    with runner.guard_lock:
        runner._check_guards()
    assert runner.guard_tripped is None, runner.guard_tripped
    print("pure openai structured window after deepseek $0 calls: "
          "ratio 1.00, no trip (family-only guard would false-trip)")


def test_all_deepseek_window_no_trip():
    """A window of only deepseek ($0) calls has an undefined ratio
    (expected mean $0) and cannot trip (b); guard (a) is the backstop."""
    guard = run_live3.MixAwareGuard()
    for _ in range(1000):
        guard.record("0", "structured", "deepseek")
    assert guard.window_mean() == 0
    assert guard.expected_window_mean() == 0
    assert guard.rolling_ratio() is None
    print("all-deepseek window: ratio undefined, no (b) trip")


def test_runner_trips_on_expensive_window():
    """Synthetic state, ratio ~2.5: guard (b) trips through the real path."""
    run_live3.PROGRESS_FILE = TMP_PROGRESS
    structured_mean = Decimal("0.0001431415532879818594104308390")
    window = [(Decimal("0.0003"), "structured", "openai")] * 1000
    seed = {
        "done": 21000, "failed": 0,
        "cell_jobs": {("protocol", "openai"): 10000,
                      ("structured", "openai"): 11000,
                      ("protocol", "deepseek"): 0,
                      ("structured", "deepseek"): 0},
        "spent": Decimal("1.80"), "priced_calls": 21000,
        "cell_spent": {("protocol", "openai"): Decimal("0.50"),
                       ("structured", "openai"): Decimal("1.30"),
                       ("protocol", "deepseek"): Decimal("0"),
                       ("structured", "deepseek"): Decimal("0")},
        "cell_calls": {("protocol", "openai"): 10000,
                       ("structured", "openai"): 11000,
                       ("protocol", "deepseek"): 0,
                       ("structured", "deepseek"): 0},
        "window": window,
        "total_by_cell": {("protocol", "openai"): 10100,
                          ("structured", "openai"): 11100,
                          ("protocol", "deepseek"): 100,
                          ("structured", "deepseek"): 100},
    }
    runner = run_live3.Runner(seed)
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
    """Synthetic state: per-cell extrapolation > $100 trips guard (a)."""
    run_live3.PROGRESS_FILE = TMP_PROGRESS
    seed = {
        "done": 900, "failed": 100,
        "cell_jobs": {("protocol", "openai"): 900,
                      ("structured", "openai"): 100,
                      ("protocol", "deepseek"): 0,
                      ("structured", "deepseek"): 0},
        "spent": Decimal("50"), "priced_calls": 1000,
        "cell_spent": {("protocol", "openai"): Decimal("0.90"),
                       ("structured", "openai"): Decimal("49.10"),
                       ("protocol", "deepseek"): Decimal("0"),
                       ("structured", "deepseek"): Decimal("0")},
        "cell_calls": {("protocol", "openai"): 900,
                       ("structured", "openai"): 100,
                       ("protocol", "deepseek"): 0,
                       ("structured", "deepseek"): 0},
        "window": [],
        "total_by_cell": dict(FULL_SCOPE),
    }
    runner = run_live3.Runner(seed)
    extrapolated = runner.guard_state.extrapolated_total(
        runner._remaining_by_cell())
    assert extrapolated is not None and extrapolated > 100, extrapolated
    with runner.guard_lock:
        runner._check_guards()
    assert runner.guard_tripped is not None, "expensive total did not trip"
    assert "extrapolated_mix_aware" in runner.guard_tripped
    print(f"guard (a) trips: extrapolated ${extrapolated:.2f} > $100")


def test_cell_mean_fallbacks():
    guard = run_live3.MixAwareGuard()
    assert guard.cell_mean("protocol", "openai") is None
    # A deepseek cell with no samples is $0 by design (relay credit 0,
    # verified by real calls) — a measured zero, not an unknown.
    assert guard.cell_mean("protocol", "deepseek") == Decimal("0")
    assert guard.cell_mean("structured", "deepseek") == Decimal("0")
    assert guard.extrapolated_total({("protocol", "openai"): 10}) is None
    guard.record("0.0002", "protocol", "openai")
    # An openai cell with no samples falls back to the overall mean.
    assert guard.cell_mean("structured", "openai") == Decimal("0.0002")
    # The deepseek cells keep the design $0 prior, never the mean.
    assert guard.cell_mean("structured", "deepseek") == Decimal("0")
    print("cell_mean fallbacks: deepseek $0 by design, openai -> overall mean")


def main():
    test_seed_matches_independent_scan()
    test_real_window_no_trip_and_extrapolation()
    test_runner_no_trip_on_real_state()
    test_pure_openai_structured_window_no_trip()
    test_all_deepseek_window_no_trip()
    test_runner_trips_on_expensive_window()
    test_guard_a_trips_when_expensive()
    test_cell_mean_fallbacks()
    print("ALL LIVE3 MIX-AWARE GUARD TESTS PASSED")


if __name__ == "__main__":
    main()
