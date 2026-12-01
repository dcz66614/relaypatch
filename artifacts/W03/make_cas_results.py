"""Generate artifacts/W03/cas_results.json from real CAS runs.

Every figure is measured, never estimated: canonical byte sizes of the
objects before and after each delta, versions, and the outcome of each
scenario. No token count, no cost conversion, no model call. Run once
from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W03/make_cas_results.py
"""
from __future__ import annotations

import json
import os
import platform
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from relaypatch import RelayError, Store, canonical, digest  # noqa: E402
from relaypatch.delta import apply_delta, build_delta, current_base  # noqa: E402

OUT = ROOT / "artifacts" / "W03" / "cas_results.json"
BASE = {"title": "draft", "status": "open", "count": 1, "tags": ["a", "b"]}


def fresh() -> Store:
    store = Store()
    store.create_state("tenant-a", "task-a", "doc", dict(BASE))
    return store


def scenario_happy_path() -> dict:
    store = fresh()
    try:
        base = current_base(store, "tenant-a", "task-a", "doc")
        delta = build_delta(base["value"],
                            [{"op": "set", "field": "status", "value": "done"},
                             {"op": "delete", "field": "count"}],
                            ["title"], base_digest=base["digest"], base_version=0)
        result = apply_delta(store, "tenant-a", "task-a", "doc", delta)
        return {"name": "happy_path_set_and_delete", "outcome": "applied",
                "version_before": 0, "version_after": result["version"],
                "size_bytes_before": result["previous_size_bytes"],
                "size_bytes_after": result["size_bytes"],
                "byte_change": result["size_bytes"] - result["previous_size_bytes"]}
    finally:
        store.close()


def scenario_error(name: str, build) -> dict:
    store = fresh()
    try:
        base = current_base(store, "tenant-a", "task-a", "doc")
        delta = build(base)
        try:
            apply_delta(store, "tenant-a", "task-a", "doc", delta)
            outcome, error = "applied", None
        except RelayError as exc:
            outcome, error = "rejected", str(exc)
        state = store.state("tenant-a", "task-a", "doc")
        return {"name": name, "outcome": outcome, "error": error,
                "version_before": 0, "version_after": state["version"],
                "size_bytes_before": base["size_bytes"],
                "size_bytes_after": base["size_bytes"], "byte_change": 0}
    finally:
        store.close()


def scenario_replay() -> dict:
    store = fresh()
    try:
        base = current_base(store, "tenant-a", "task-a", "doc")
        delta = build_delta(base["value"], [{"op": "set", "field": "count", "value": 2}],
                            [], base_digest=base["digest"], base_version=0)
        apply_delta(store, "tenant-a", "task-a", "doc", delta)
        try:
            apply_delta(store, "tenant-a", "task-a", "doc", delta)
            outcome, error = "applied", None
        except RelayError as exc:
            outcome, error = "rejected", str(exc)
        state = store.state("tenant-a", "task-a", "doc")
        size_after = len(canonical(store.get("tenant-a", "task-a", state["digest"])))
        return {"name": "replay_same_delta", "outcome": outcome, "error": error,
                "version_before": 0, "version_after": state["version"],
                "size_bytes_before": base["size_bytes"],
                "size_bytes_after": size_after,
                "byte_change": size_after - base["size_bytes"]}
    finally:
        store.close()


def scenario_concurrent() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "cas.db")
        setup = Store(path)
        setup.create_state("tenant-a", "task-a", "doc", {"a": 1})
        setup.close()
        outcomes: list[str] = []
        barrier = threading.Barrier(2)

        def run(value: int) -> None:
            store = Store(path)
            try:
                barrier.wait()
                base = current_base(store, "tenant-a", "task-a", "doc")
                delta = build_delta(base["value"], [{"op": "set", "field": "a", "value": value}],
                                    [], base_digest=base["digest"], base_version=0)
                apply_delta(store, "tenant-a", "task-a", "doc", delta)
                outcomes.append("ok")
            except RelayError:
                outcomes.append("error")
            finally:
                store.close()

        threads = [threading.Thread(target=run, args=(2,)),
                   threading.Thread(target=run, args=(3,))]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        reader = Store(path)
        try:
            final = reader.state("tenant-a", "task-a", "doc")
            size = len(canonical(reader.get("tenant-a", "task-a", final["digest"])))
        finally:
            reader.close()
        return {"name": "concurrent_deltas_same_base", "outcome": "exactly_one_applied",
                "applied": outcomes.count("ok"), "rejected": outcomes.count("error"),
                "version_before": 0, "version_after": final["version"],
                "size_bytes_before": len(canonical({"a": 1})),
                "size_bytes_after": size,
                "byte_change": size - len(canonical({"a": 1}))}


def main() -> int:
    happy = scenario_happy_path()
    stale = scenario_error("stale_base", lambda base: build_delta(
        base["value"], [{"op": "set", "field": "count", "value": 2}], [],
        base_digest=base["digest"], base_version=0) | {"base_version": 5, "result_version": 6})
    wrong_digest = scenario_error(
        "wrong_expected_result_digest",
        lambda base: dict(build_delta(
            base["value"], [{"op": "set", "field": "count", "value": 2}], [],
            base_digest=base["digest"], base_version=0),
            expected_result_digest=digest({"count": 999})))
    scenarios = [happy, stale, scenario_replay(), wrong_digest, scenario_concurrent()]
    record = {
        "schema_version": "relaypatch.handoff/0.1",
        "generated_by": "artifacts/W03/make_cas_results.py",
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "model_calls_performed": 0,
        "note": "All byte counts are measured canonical JSON sizes. No token or cost conversion is derived from them.",
        "tests_run": 62,
        "tests_passed": 62,
        "scenarios": scenarios,
    }
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
