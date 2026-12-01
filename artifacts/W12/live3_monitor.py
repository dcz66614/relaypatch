#!/usr/bin/env python3
"""Monitor for the live3 run (RP-W12-20261128-live3).

Polls every 5 min, logs to live3_monitor.log, writes a status snapshot to
live3_monitor_status.json each poll. Exits (with a JSON summary on stdout)
when the run completes or when a problem needs the coordinator:
  COMPLETE, GUARD_TRIPPED, RUNNER_DEAD, ARM_FAIL, ARM_STALL, STALLED,
  FD_LEAK, TIMEOUT.
It never restarts anything and never touches the run: the watchdog cron
owns runner restarts.
"""
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
PROGRESS = os.path.join(ROOT, "live3_progress.json")
JSONL = os.path.join(ROOT, "results", "live3_runs.jsonl")
LOG = os.path.join(ROOT, "live3_monitor.log")
STATUS = os.path.join(ROOT, "live3_monitor_status.json")
POLL_SECONDS = 300
STALL_POLLS = 6          # 30 min of no movement
DEAD_POLLS = 2           # 10 min of runner absence (watchdog should revive in ~5)
MAX_SECONDS = 6 * 3600   # 6 h cap
PLANNED = 244980
DEEPSEEK_PLANNED = 122490
FD_ALERT = 500


def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def runner_pid():
    try:
        out = subprocess.run(
            ["pgrep", "-f", "[r]un_live3.py"],
            capture_output=True, text=True, timeout=15).stdout.strip()
    except Exception:
        return None
    pids = [int(x) for x in out.split() if x.strip()]
    return pids[0] if pids else None


def fd_count(pid):
    try:
        return len(os.listdir(f"/proc/{pid}/fd"))
    except Exception:
        return None


def jsonl_lines():
    try:
        out = subprocess.run(
            ["wc", "-l", JSONL], capture_output=True, text=True, timeout=60
        ).stdout.strip()
        return int(out.split()[0])
    except Exception:
        return None


def read_progress():
    try:
        with open(PROGRESS) as f:
            return json.load(f)
    except Exception:
        return None


def main():
    start = time.time()
    log("monitor started")
    fd_baseline = None
    last_jobs = None
    last_ds = None
    last_oa = None
    still_polls = 0
    dead_polls = 0
    ds_stall_polls = 0
    arm_bad_polls = 0
    poll = 0
    outcome = None

    while True:
        poll += 1
        now = time.time()
        if now - start > MAX_SECONDS:
            outcome = {"outcome": "TIMEOUT", "polls": poll}
            break

        pid = runner_pid()
        fds = fd_count(pid) if pid else None
        if fds is not None and fd_baseline is None:
            fd_baseline = fds
        p = read_progress()
        lines = jsonl_lines()

        snap = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "poll": poll,
            "runner_pid": pid,
            "fd_count": fds,
            "fd_baseline": fd_baseline,
            "jsonl_lines": lines,
            "progress": p,
        }
        with open(STATUS, "w") as f:
            json.dump(snap, f, indent=1)

        if p is None:
            log("WARN progress file unreadable this poll")
        else:
            jobs = p.get("jobs_done")
            guard = p.get("guard_tripped")
            arms = p.get("arm_status") or {}
            cells = p.get("cell_jobs_done") or {}
            ds = (cells.get("protocol/deepseek") or 0) + (cells.get("structured/deepseek") or 0)
            oa = (cells.get("protocol/openai") or 0) + (cells.get("structured/openai") or 0)
            log(f"poll {poll}: jobs {jobs}/{PLANNED} spent ${p.get('spent_usd')} "
                f"extrap ${p.get('extrapolated_total_usd')} guard={guard} arms={arms} "
                f"pid={pid} fds={fds} jsonl={lines} failed={p.get('failed')}")

            if guard:
                outcome = {"outcome": "GUARD_TRIPPED", "guard": guard,
                           "jobs_done": jobs, "spent_usd": p.get("spent_usd"),
                           "extrapolated_total_usd": p.get("extrapolated_total_usd")}
                break
            if jobs is not None and jobs >= PLANNED:
                outcome = {"outcome": "COMPLETE", "jobs_done": jobs,
                           "spent_usd": p.get("spent_usd"),
                           "extrapolated_total_usd": p.get("extrapolated_total_usd"),
                           "failed": p.get("failed"),
                           "arm_status": arms}
                break
            if arms and any(v != "ok" for v in arms.values()):
                arm_bad_polls += 1
                if arm_bad_polls >= 2:
                    outcome = {"outcome": "ARM_FAIL", "arm_status": arms,
                               "jobs_done": jobs}
                    break
            else:
                arm_bad_polls = 0

            # DeepSeek stall: no deepseek progress for 30 min while openai advances,
            # and the deepseek arm is not finished.
            if last_ds is not None and ds == last_ds and ds < DEEPSEEK_PLANNED:
                if last_oa is not None and oa > last_oa:
                    ds_stall_polls += 1
                else:
                    ds_stall_polls = 0
            else:
                ds_stall_polls = 0
            if ds_stall_polls >= STALL_POLLS:
                outcome = {"outcome": "ARM_STALL", "arm": "deepseek",
                           "deepseek_jobs": ds, "openai_jobs": oa,
                           "jobs_done": jobs}
                break

            # Overall stall: no progress at all for 30 min while runner alive.
            if last_jobs is not None and jobs == last_jobs and pid is not None:
                still_polls += 1
            else:
                still_polls = 0
            if still_polls >= STALL_POLLS:
                outcome = {"outcome": "STALLED", "jobs_done": jobs,
                           "runner_pid": pid}
                break
            last_jobs = jobs
            last_ds = ds
            last_oa = oa

        # Runner absence: watchdog should revive within ~5 min; 10 min grace.
        if pid is None:
            dead_polls += 1
            log(f"WARN runner not found ({dead_polls}/{DEAD_POLLS})")
        else:
            dead_polls = 0
        if dead_polls >= DEAD_POLLS:
            outcome = {"outcome": "RUNNER_DEAD", "dead_polls": dead_polls}
            break

        # FD leak: alert on a high absolute count or big growth vs baseline.
        if fds is not None and fd_baseline is not None:
            if fds > FD_ALERT or fds - fd_baseline > 300:
                outcome = {"outcome": "FD_LEAK", "fd_count": fds,
                           "fd_baseline": fd_baseline, "runner_pid": pid}
                break

        time.sleep(POLL_SECONDS)

    log(f"monitor exiting: {json.dumps(outcome)}")
    print(json.dumps(outcome, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
