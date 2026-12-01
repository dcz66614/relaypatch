#!/bin/bash
# live2 watchdog supervisor (RP-W12-20261128-live2).
# Run by cron every 5 minutes. Short-lived: it only checks and, if the
# run is down AND allowed to continue, relaunches the runner detached.
# It NEVER relaunches past a stop condition:
#   - openai arm complete (122,490 openai records in live2_runs.jsonl) -> exit
#   - cost guard tripped (live2_progress.json guard_tripped) -> exit
#   - an arm stopped (live2_progress.json arm_status) -> exit
#   - a runner is already alive (pgrep) -> exit
# SCOPE CHANGE 2026-11-28 ~16:12 GMT: openai ONLY. The deepseek arm was
# stopped that day for balance (official balance CNY 67.64 vs ~$26.50
# still needed) and must NOT be relaunched by this watchdog: the
# relaunch below passes --providers openai, and the completion check
# counts openai records only. Re-enable deepseek only on a fresh
# decision (see live2_cost_note.md §7). The runner itself also takes
# an exclusive flock on live2_run.lock at startup, so two launches in
# the same minute cannot double-run.
set -u
ROOT="$HOME/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff"
W12="$ROOT/artifacts/W12"
RUNS="$W12/results/live2_runs.jsonl"
PROGRESS="$W12/live2_progress.json"
TOTAL_OPENAI=122490

# 1. OpenAI arm complete?
if [ -f "$RUNS" ]; then
    n=$(grep -c '"provider": "openai"' "$RUNS")
    if [ "$n" -ge "$TOTAL_OPENAI" ]; then
        echo "live2 openai arm complete ($n/$TOTAL_OPENAI); watchdog idle"
        exit 0
    fi
fi

# 2. Stopped on purpose? (guard tripped or an arm stopped)
if [ -f "$PROGRESS" ]; then
    if python3 - "$PROGRESS" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
if d.get("guard_tripped"):
    sys.exit(10)
for v in (d.get("arm_status") or {}).values():
    if isinstance(v, str) and v.startswith("stopped"):
        sys.exit(10)
sys.exit(0)
EOF
    then
        :
    else
        echo "live2 stopped on purpose (guard/arm); watchdog will not relaunch"
        exit 0
    fi
fi

# 3. Already running?
if pgrep -f "run_live2.py" >/dev/null 2>&1; then
    echo "live2 runner alive; watchdog idle"
    exit 0
fi

# 4. Relaunch detached, openai only (the runner takes the flock at
# startup). Deepseek is never relaunched from here (see scope note).
echo "live2 openai runner down; relaunching (openai only)"
cd "$ROOT" || exit 1
setsid nohup "$ROOT/relaypatch/.venv-probe/bin/python" \
    artifacts/W12/run_live2.py --workers 64 --providers openai \
    > artifacts/W12/live2_run.stdout 2> artifacts/W12/live2_run.stderr \
    < /dev/null &
disown
echo "relaunched pid $!"
