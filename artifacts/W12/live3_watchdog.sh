#!/bin/bash
# live3 watchdog supervisor (RP-W12-20261128-live3).
# Run by cron every 5 minutes. Short-lived: it only checks and, if the
# run is down AND allowed to continue, relaunches the runner detached.
# It NEVER relaunches past a stop condition:
#   - run complete (244,980 records in live3_runs.jsonl) -> exit
#   - cost guard tripped (live3_progress.json guard_tripped) -> exit
#   - an arm stopped with an authentication_error -> exit (credential
#     problem; relaunching would burn the same error)
#   - a runner is already alive (pgrep) -> exit
# The relay route depends on Sam's PC being on. If the PC is off, the
# deepseek arm's calls fail with transport errors and the circuit
# breaker stops the arm — that is NOT a failure of the run, it waits.
# So before relaunching while the deepseek arm is incomplete, this
# script checks the relay /health through the 3130 tunnel proxy: if
# the relay is unreachable, it waits (no relaunch, no failed records
# burned); when the PC is back on, the next tick relaunches and the
# runner resumes from live3_runs.jsonl. The openai arm needs no relay
# and is never blocked by this check. The runner itself also takes an
# exclusive flock on live3_run.lock at startup, so two launches in
# the same minute cannot double-run.
set -u
ROOT="$HOME/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff"
W12="$ROOT/artifacts/W12"
RUNS="$W12/results/live3_runs.jsonl"
PROGRESS="$W12/live3_progress.json"
TOTAL_JOBS=244980
RELAY="http://100.94.215.83:5390"

# 1. Run complete?
if [ -f "$RUNS" ]; then
    n=$(wc -l < "$RUNS")
    if [ "$n" -ge "$TOTAL_JOBS" ]; then
        echo "live3 complete ($n/$TOTAL_JOBS); watchdog idle"
        exit 0
    fi
fi

# 2. Stopped on purpose? (guard tripped or an auth-error arm stop)
if [ -f "$PROGRESS" ]; then
    if python3 - "$PROGRESS" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
if d.get("guard_tripped"):
    sys.exit(10)
for v in (d.get("arm_status") or {}).values():
    if isinstance(v, str) and "authentication_error" in v:
        sys.exit(10)
sys.exit(0)
EOF
    then
        :
    else
        echo "live3 stopped on purpose (guard/auth); watchdog will not relaunch"
        exit 0
    fi
fi

# 3. Already running?
if pgrep -f "run_live3.py" >/dev/null 2>&1; then
    echo "live3 runner alive; watchdog idle"
    exit 0
fi

# 4. DeepSeek arm incomplete? Then the relay must be up before a
# relaunch is useful (otherwise the run would burn transport failures
# and stop the arm again). /health ok only proves the PC is on; a
# real call proves the model route (the runner does that itself).
deepseek_done=0
if [ -f "$RUNS" ]; then
    deepseek_done=$(grep -c '"provider": "deepseek"' "$RUNS")
fi
if [ "$deepseek_done" -lt 122490 ]; then
    if [ -n "${HTTPS_PROXY:-}" ]; then
        tunnel_proxy="${HTTPS_PROXY%:*}:3130"
        if ! curl -s -m 10 --proxy "$tunnel_proxy" "$RELAY/health" \
                | grep -q '"status":"ok"'; then
            echo "relay unreachable (deepseek $deepseek_done/122490); waiting, no relaunch"
            exit 0
        fi
    else
        echo "HTTPS_PROXY unset; cannot check relay, relaunching anyway"
    fi
fi

# 5. Relaunch detached (the runner takes the flock at startup).
# BEFORE relaunching, archive the dead run's stdout/stderr with a
# timestamp: the relaunch truncates both files, and the 2026-11-28
# ~17:21 GMT death lost its death-time stderr exactly this way
# (no traceback survived, so the cause could not be read off the
# log). The archive preserves the evidence for the next death.
echo "live3 runner down; relaunching"
cd "$ROOT" || exit 1
ts=$(date -u +%Y%m%d-%H%M%S)
for f in live3_run.stdout live3_run.stderr; do
    if [ -s "artifacts/W12/$f" ]; then
        cp "artifacts/W12/$f" "artifacts/W12/${f}.${ts}" || true
    fi
done
setsid nohup "$ROOT/relaypatch/.venv-probe/bin/python" \
    artifacts/W12/run_live3.py --workers 64 \
    > artifacts/W12/live3_run.stdout 2> artifacts/W12/live3_run.stderr \
    < /dev/null &
disown
echo "relaunched pid $! (previous logs archived as *.${ts})"
