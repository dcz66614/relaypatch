"""W13: build the local report and replayable export from the live3 evidence.

Run from the handoff root (no network, no model calls, no spend):

    python3 artifacts/W13/build_report.py

Writes artifacts/W13/report.json and relaypatch/examples/report.html.
The report builder cross-checks every headline number against the raw
run records and refuses to write a report on any mismatch.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "relaypatch"
sys.path.insert(0, str(PROJECT))

from relaypatch.report import build_report, render_html  # noqa: E402


def main() -> int:
    w12 = ROOT / "artifacts" / "W12"
    report = build_report(
        run_path=w12 / "results" / "live3_run.json",
        verdict_path=w12 / "results" / "live3_verdict.json",
        prereg_path=w12 / "live3_preregistration.json",
        tasks_path=w12 / "live2_tasks.json",
        runs_jsonl_path=w12 / "results" / "live3_runs.jsonl",
        trace_task_id="P07_missing_base",
        stderr_archives=[
            w12 / "live3_run.stderr.20261128-182702",
            w12 / "live3_run.stderr.20261128-173440",
        ],
    )
    out_json = ROOT / "artifacts" / "W13" / "report.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(
        __import__("json").dumps(report, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    out_html = PROJECT / "examples" / "report.html"
    out_html.write_text(render_html(report), encoding="utf-8")
    print(f"report.json: {out_json}")
    print(f"report.html: {out_html}")
    print(f"verdict: {report['verdict']['verdict']}")
    print("trace replay all match:",
          all(run_["replay"]["payload_bytes_match"]
              and run_["replay"]["score_match"]
              and run_["replay"]["control_match"]
              for run_ in report["trace"]["runs"]))
    print("events:", [(e["kind"], e["start_utc"], e["end_utc"])
                      for e in report["events"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
