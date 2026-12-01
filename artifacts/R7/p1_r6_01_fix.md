# R7 — P1-R6-01: Sub-netns Process Escape Killed by a PID Namespace

Date: 2026-11-29. Worker A.
Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no ChatGPT, no browser task, no
live calls, no GitHub upload, no API keys read, `~/MEMORY.md` untouched.

P1-R6-01 PATH: (a)
P1-R6-01 OUTCOME: PID namespace kills all descendants on PID 1 exit; verified normal + timeout

GPT R6 verdict (new conversation, round 1, `artifacts/R2/gpt_r6_verdict.md`,
10,970 B): FINAL_VERDICT: FAIL. The decisive new blocker was P1-R6-01:
R6's `test_sub_netns_escape_survives_sweep` proved that a child doing
`os.unshare(CLONE_NEWNET)` + `os.setsid()` and spawning a 30 s
grandchild outlived a normally completed run (`exit_code == 0`,
`stragglers_killed == 0`, grandchild alive). `_sweep_netns()` only
scans the run's own netns. GPT required (a) a real PID-namespace or
cgroup termination mechanism with nested-netns + setsid regression
tests proving no residue on normal completion and on timeout, or (b)
a formal withdrawal of the whole-tree termination promise. This round
does (a). live3 remains INCONCLUSIVE (unchanged, not re-litigated here).

## 0. Baseline (measured on disk, this round)

- Before changes: full suite **Ran 284, OK (skipped=1)** (R6).
- `verifiers.py` SHA256 before:
  `25e0e21c9756537faf991fa4bddcc20f6ead37c0f380b32d1af18aa30287a8aa`
  (56,251 B, 1331 lines).
- `test_recovery.py` SHA256 before:
  `1b22ab148334225595e320857f4b3dca508947fb2e6cb1195846faab9aadc7d7`
  (64,463 B, 1415 lines).
- Host: root (uid 0), Python 3.12.3. Host root tasks at probe time:
  21 processes / 52 threads.

## 1. Design: PID namespace with a PID-1 supervisor launcher

- `_SANDBOX_PREFIX_CANDIDATES` gains `-p -f` on both tiers:
  `unshare -U -r -m -n -p -f` (full) and `unshare -U -n -p -f`
  (degraded). The whole run lives in a fresh PID namespace.
- The launcher (`_LAUNCHER_SOURCE`) is the PID namespace's PID 1.
  After the mount covers and the netns-file write, it forks the
  command once and waits, reaping every child (orphaned descendants
  reparent to PID 1 here). When the command exits, the launcher
  writes its exact wait status to `$RELAYPATCH_CMD_STATUS_FILE`
  (`exit:N` / `signal:S`) and exits with the command's code
  (128+signal for a signal death). Its exit as PID 1 makes the
  kernel SIGKILL every remaining process in the PID namespace —
  including a descendant that unshared into a nested netns and
  detached with setsid, which is still in the run's PID namespace.
  The netns sweep stays as a backup and normally finds nothing.
- The command itself is deliberately NOT PID 1 (see §2.1): a
  PID-namespace init ignores signals sent from inside its own
  namespace, so a command run as PID 1 would not die by
  SIGXCPU/SIGKILL as expected. The command runs as PID 2, where
  signals and resource limits behave exactly as before.
- `_run_restricted` reads the status file after a normal
  `communicate()` and reports a signal death as a negative exit
  code (a CPU-limit kill still shows as `-9`); when the file is
  missing (launcher killed before the command exited, e.g. on
  timeout) it falls back to the unshare process's return code.
  Timeout behaviour is unchanged in shape: killpg, then the
  launcher's death as PID 1 kills the rest, then the backup sweep.
- Cgroup was measured and NOT used (see §2.2).

## 2. Feasibility measurements (all live, this round)

Scripts: `~/workspace/r7-scratch/probe_pidns.py`,
`probe_pidns2.py`, `probe_pidns3.py`, `probe_pidns4.py`,
`probe_cgroup.py`, `probe_cgroup2.py`, `probe_nproc.py`,
`probe_nproc2.py`, `proto_driver.py`, `proto_escape.py`
(standalone prototype of the supervisor launcher, before porting).

### 2.1 PID namespace

| # | Probe | Result |
|---|---|---|
| T1 | `unshare -U -r -m -n -p -f -- python3 -c 'print(os.getpid())'` | PID 1 inside, exit 0; a second run exiting 42 propagated rc 42 |
| T2 | Busy loop as PID 1, CPU limit 2 s set inside the child | rc **1**, stderr `unshare: sigprocmask unblock failed: Invalid argument` — the command-as-PID-1 shape is broken for the CPU limit, which is why the launcher supervises instead |
| T3 | Self-SIGTERM / self-SIGKILL as PID 1 (`os.kill(os.getpid(), ...)`) | Both returned normally, rc 0 — PID 1 ignores signals from inside its own namespace (handler-installed signals excepted: a SIGXCPU handler installed in the child did run, exit 99) |
| T4 | `sleep 30` as PID 1, killpg SIGKILL from the host | Unshare parent rc −9, no residual `sleep` process — an ancestor-namespace SIGKILL does reach PID 1, so the timeout killpg works |
| T5 | `unshare -p -f` combined with `preexec_fn` setsid / rlimits | All variants rc 0, PID 1 — the earlier `sigprocmask` error is specific to the CPU-limit kill of a PID-1 command (T2), not to preexec |
| T6 | As user `nobody`: full tier `-U -r -m -n -p -f` | Fails, rc 1, stderr `unshare: write failed /proc/self/uid_map: Operation not permitted` — contains `uid_map`, so the probe's full→degraded fallback still triggers |
| T7 | As user `nobody`: degraded tier `-U -n -p -f -- python3 -c` | rc 0, PID 1 — degraded-tier detection is preserved with `-p -f` |

### 2.2 Cgroup (measured, not used)

| # | Probe | Result |
|---|---|---|
| C1 | Host as root: `mkdir /sys/fs/cgroup/relaypatch-test`, write `cgroup.procs` | Works (mkdir + procs write succeed) |
| C2 | Inside `unshare -U -r -m -n`: mkdir a child cgroup, move self in via `cgroup.procs`, write `cgroup.kill` | mkdir ok, `cgroup.procs` write ok, `cgroup.kill` killed the shell (rc −9) — kill via cgroup works even inside the user namespace |
| C3 | Same, `memory.max` | `Permission denied`, and the file does not exist in the new cgroup — the memory controller is not enabled on this host's cgroup v2 tree, so cgroup-based memory limits are unavailable here |
| C4 | As user `nobody`, host and inside `unshare -U -n`: mkdir a child cgroup | `Permission denied`, rc 1, both — cgroup creation is unavailable to non-root, so a cgroup mechanism would be host-privilege-dependent |
| C5 | Cleanup | All probe cgroups removed afterwards; none remain (`ls /sys/fs/cgroup/rp-*` / `relaypatch-test*`: no such file) |

Conclusion: a cgroup kill would work on this host as root, but it
cannot provide the memory limit, cannot be created by a non-root
user, and needs host-side per-run lifecycle and cleanup (leaked
cgroups on crash). The PID namespace gives the same kill guarantee
with no host-side state, so it is the mechanism; no cgroup code was
added.

### 2.3 Prototype escape scenarios (supervisor launcher, before porting)

| # | Scenario | Result |
|---|---|---|
| E1 | Nested-netns + setsid grandchild (`sleep 30`), normal completion | rc 0, `status_file=exit:0`, no residual process (pgrep empty) |
| E2 | Same shape, main sleeps 30, run timeout 2 s | `timed_out=True`, rc −9, `status_file=None`, no residual |
| E3 | Same-netns setsid daemon, normal completion | rc 0, no residual |
| E4 | E1 repeated ×3 | rc 0 each time, no residual each time |
| S1–S4 | Normal exit 0, exit 42, CPU-limit busy loop, `sh -c` netns probe | rc 0 / 42 / 137 with `status_file=signal:9` (host maps to −9) / netns differs from host, all as expected |

## 3. Files changed

Only the two assigned files were modified (plus this evidence file).
Nothing else was touched (no `report.py`, `validate_report.py`,
`report.json`, `report.html`, wheel, `MANIFEST.sha256`, frozen W12
artifacts, `release_decision.md`, `test_report.py`).

| File | SHA256 after | Size | Lines |
|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `52c9bab3763ac6e646b5c87e2821ef5a83129750f824ab243a14c39dc2be418e` | 62,555 B | 1452 (was 1331) |
| `relaypatch/tests/test_recovery.py` | `002b6e3600ece20c41ce167dbf6e6b081e4195b69196702171ded5eadd052097` | 69,263 B | 1509 (was 1415) |

Code changes in `verifiers.py`: `-p -f` on both sandbox prefixes;
launcher rewritten as a PID-1 supervisor (fork + wait + reap +
status file) instead of `execvpe`; `_read_cmd_status()` added and
wired into `_run_restricted`; `_PROCESS_TREE_KILL` comment updated
to the new semantics; module docstring, R5 comment block,
`_terminate_process_tree` and `verify_code_task` docstrings updated
from "process-group + netns sweep" to "PID namespace, sweep as
backup". No change to the R3 socket blocker, the probe, the mount
cover targets, or the resource-limit values.

## 4. Tests

### 4.1 Changed test (1 replaced by 2)

`test_sub_netns_escape_survives_sweep` (R6) is **replaced**, not
kept: its asserted survival was the bug. The replacement tests use
`R7_SUBNETNS_PROBE_TEMPLATE` (the R6 template is removed), in which
the grandchild writes a proof file before sleeping, so "no residual"
cannot be vacuous — the proof file proves the escapee really
started, and the absent process proves the PID namespace killed it.

| # | Test | What it proves |
|---|---|---|
| 1 | `test_sub_netns_escape_is_killed_on_normal_exit` | Nested-netns + setsid grandchild, run completes normally: `passed`, exit 0, `stragglers_killed == 0`, proof file exists with content `spawned`, no residual process (polled for absence up to 5 s) |
| 2 | `test_sub_netns_escape_is_killed_on_timeout` | Same escape shape, main sleeps 30 s, run timeout 2 s: `timed_out`, exit `None`, proof file exists, no residual process |

### 4.2 Changed assertions (3, all consequences of the mechanism)

- `test_timeout_kills_process_tree`: no longer asserts
  `stragglers_killed`. On the timeout path the backup sweep races
  the kernel PID-namespace kill, so the count is timing-dependent
  (observed 3 once, 0 other times); the assertion that matters —
  no residual for either marker — is kept.
- `test_detached_daemon_does_not_outlive_completed_run`:
  `assertGreaterEqual(stragglers_killed, 1)` →
  `assertEqual(stragglers_killed, 0)`. The kernel kill on PID 1
  exit, not the sweep, removes the daemon, so the sweep finds
  nothing. (Mutation D confirms this assertion itself detects the
  PID namespace: without `-p -f` it reads 1 and fails.)
- `test_process_limit_blocks_fork_bomb`: the fixed cap of 16 is
  replaced by a host-calibrated cap (current per-uid task count +
  20). Measured: RLIMIT_NPROC counts threads host-wide for the
  real uid (21 root processes / 52 root threads here; the new
  prefix's first fork fails below a cap of ~64, works at 64).
  A fixed 16 is already below the host's own count, so the
  sandbox itself could not start (`unshare: fork failed: Resource
  temporarily unavailable` → RelayError). The calibrated cap still
  leaves the probe 20 forks of headroom against 40 attempted, so
  it must still hit EAGAIN (`FORK_BLOCKED`, exit 42); the record
  asserts `max_processes` equals the calibrated limit. A new
  helper `_uid_task_count()` counts the host's per-uid threads
  from `/proc`.

### 4.3 Results

- `ExecutionSafetyTests` alone: **Ran 18, OK** (11.0 s; was 17 in R6).
- Full suite: `cd relaypatch && python3 -m unittest discover -s tests`
  → **Ran 297, OK (skipped=1)** (18.5 s), re-run once more with the
  same result. R6 baseline was 284; the +13 over baseline is +1 net
  in `test_recovery.py` (59 tests in that file: the sub-netns
  replacement 1→2) and +12 from Worker B's concurrent R7 work in
  `test_report.py` (22 tests there). No regressions; every other
  module's tests pass unchanged, including the CPU-limit test
  (exit −9 via the status file), the memory/FD limits, the file
  cover, and the three degraded-tier refusal tests.
- No residual `RELAYPATCH_R5_*` / `RELAYPATCH_R7_*` processes and no
  leftover proof files after the runs (checked with `pgrep -f`
  and `ls`).

### 4.4 Mutation validation

Scripts `~/workspace/r7-scratch/r7_mutation.py`,
`r7_mutation2.py`, `r7_mutation3.py` (monkeypatch the module,
re-run the 18 `ExecutionSafetyTests`, restore; probe cache warmed
up first). The first full run was interrupted by an exec-session
SIGKILL (VM memory pressure, 139 MB free at the time); its
per-mutation lines were lost, but its last run's detail file
(`/tmp/r7_mut_out.txt`) survived and the B/C expectations were
corrected and re-run cleanly (see below). Final results:

| Mutation | Mechanism disabled | Tests that failed (expected) | Result |
|---|---|---|---|
| A | file cover (`_SANDBOX_COVERS = []`) | `test_file_cover_hides_home_secret`, `test_full_tier_cover_hides_new_sensitive_paths` (2) | as expected |
| B | degraded refusal bypassed (`_get_sandbox_file_mode` → `"mount_cover"` + forced degraded prefix) | the 3 degraded tests + `test_file_cover_hides_home_secret`, `test_full_tier_cover_hides_new_sensitive_paths`, `test_detached_daemon_does_not_outlive_completed_run`, both sub-netns tests (8) | as expected on re-run (the first run's expectation list was too narrow: the bypass also removes the covers and the PID namespace, so every test that depends on them must fail — all 5 extra failures are genuine consequences, verified by re-running with the corrected list) |
| C | tree kill (`_PROCESS_TREE_KILL = False`) | `test_timeout_kills_process_tree`, `test_sub_netns_escape_is_killed_on_timeout` (2) | as expected on re-run (the first run's list missed the timeout escape test, which also depends on the timeout kill; the normal-completion escape test still passes under C, as designed — the kernel PID-ns kill covers normal completion without the flag) |
| D | PID namespace removed (old prefixes, probe cache reset) | both sub-netns tests + `test_detached_daemon_does_not_outlive_completed_run` (3; the daemon test fails on `stragglers_killed == 1`, the sweep doing the killing the kernel used to do) | as expected |

Final: **MUTATION CHECK: ALL AS EXPECTED** (A and D on the first
run, B and C on the corrected re-run). The new tests are not
mirror-implementation tests: each has a positive side (the proof
file proves the escapee started; the run itself passes) and a
negative side (the mutation run proves the same test fails when
the mechanism is removed).

## 5. Degraded tier (non-root) — fail-closed behaviour preserved

- The three degraded-tier refusal tests pass unchanged (forced
  degraded globals → `RelayError` with `isolation_violation` +
  `filesystem.mode == none` + `degraded`, fixture never runs).
- Measured as user `nobody`: the full tier with `-p -f` still
  fails on the `uid_map` write (T6 above), so the probe still
  falls back to the degraded tier; the degraded tier with `-p -f`
  still works (T7 above), so a non-root host stays diagnosable
  instead of failing the probe outright — and `_run_restricted`
  still refuses to execute there.

## 6. Frozen files untouched

- Root `MANIFEST.sha256`: `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645`
  (unchanged, matches R6 acceptance).
- `artifacts/W12/results/live3_run.json`:
  `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa`
  (unchanged).
- `artifacts/W12/make_live3_results.py`:
  `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180`
  (unchanged).

## 7. Scratch / cleanup

- Probe, prototype and mutation scripts live in
  `~/workspace/r7-scratch/` (`probe_pidns*.py`, `probe_cgroup*.py`,
  `probe_nproc*.py`, `proto_driver.py`, `proto_escape.py`,
  `launcher_proto.py`, `r7_mutation*.py`, `r7_mutation_results*.txt`).
  They are scratch, not part of the deliverable.
- One exec session was SIGKILLed during the first mutation run
  (VM memory pressure; the detached script itself survived and
  finished). No test result was taken from a killed run: the
  mutation verdicts above come from the completed detached runs.
- `relaypatch/build/` left alone (stale generated artifact, R4/R5/R6
  precedent).

## Remaining limitations

1. **`/tmp` outside the worktree is still not covered.** A sentinel
   file elsewhere under `/tmp` stays readable inside a run
   (`test_tmp_outside_worktree_sentinel_still_visible`, unchanged).
   Any sensitive file under `/tmp` outside the worktree is readable;
   the PID namespace does not change file visibility.
2. **File-system boundary is still a named-path cover, not a full
   filesystem.** 20 paths are covered (R6 list, unchanged). Anything
   outside them — including `/etc/passwd`, `/etc/group`, and the
   runtime files listed in `verifiers.py` — stays visible by design.
3. **No seccomp, no cgroup.** CPU is a per-process CPU-time cap
   (120 s), memory an address-space cap (2 GiB); there is no I/O,
   wall-clock (beyond the run timeout), or bandwidth limit. The
   cgroup mechanism was measured (see §2.2) and deliberately not
   added: `memory.max` is unavailable on this host and creation
   fails for non-root users.
4. **NPROC is counted host-wide per uid, in threads.** The sandbox
   needs two forks of its own before the command starts
   (`unshare -f`, then the launcher), so a host whose per-uid
   thread count is already near the configured cap cannot start a
   run at all (setup refusal, not a silent unisolated run). At the
   production cap of 256 with ~52 host root threads there is ample
   headroom; the fork-bomb test is calibrated to the host for this
   reason (§4.2).
5. **Timeout-path `stragglers_killed` is timing-dependent.** The
   backup sweep races the kernel PID-namespace kill, so the count
   on a timed-out run is 0 or more depending on timing; only the
   no-residual assertion is meaningful there (§4.2).
6. **Degraded hosts still refuse all verification.** On a host
   where only the degraded tier exists, `verify_code_task` always
   raises `RelayError: isolation_violation`. That is the intended
   fail-closed behaviour, but RelayPatch verification remains
   unusable on such a host until a full tier is available.
7. **`/etc/crontab` cover still unexercised on this host.** It does
   not exist here (R6 §3.4, unchanged); the launcher skips it and
   the cover is live only where the file exists.
8. **The PID-namespace guarantee is per run, not per host.** It
   kills descendants of a run when that run ends; it does not track
   or clean up processes from earlier crashed runs, and a process
   that escapes the run by means other than forking inside it
   (e.g. one started before the run) is out of scope.
9. **The launcher is one more Python process per run.** It forks
   the command once, so a run has one extra process under the
   NPROC cap and a small extra memory footprint (a bare `python3
   -S` interpreter) under the address-space cap; both are
   negligible at the production limits and are covered by the
   existing limit tests.
