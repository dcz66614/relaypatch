# R12 P1-R8-02: lease lifecycle fail-closed fix — evidence

## Scope and verdict

- Verdict under repair: `artifacts/R11/gpt_r11_verdict.md` (11,352 B,
  SHA-256 `bee94b99c6ac89b1a9714a76855e9e9edbcae52da13fa624a64ec6e7ca2cfc6e`),
  `FINAL_VERDICT: FAIL`, new ChatGPT conversation round 1/5, sent
  2026-11-29 ~19:55 GMT, GPT-6.2 Extra High, 14 min 46 s, 29 Drive links
  all opened. IPC namespace (`-i` + `/dev/mqueue` remount), POSIX MQ,
  System V IPC, residual-scan fail-closed are CLOSED and were not redone.
  The only open blocker was the lease lifecycle (P1-R8-02), fixed here.
- R11 wheel `ab753a97…` (160,100 B) is the provisional RC baseline; the
  changes below go into a new R12 wheel built by another worker.
- This worker owned ONLY `relaypatch/relaypatch/verification/verifiers.py`,
  `relaypatch/tests/test_recovery.py`, and this file. Nothing else was
  touched: no `release_decision.md`, `review_package.md`, evidence index,
  `progress.json`, `NEXT_ACTION.md`, or `artifacts/R11` file; no rewrite
  of the root `MANIFEST.sha256` or the frozen `live3_run.json` /
  `make_live3_results.py`. All work offline, zero model calls.

## Files changed

| File | R11 baseline | R12 (this fix) |
| --- | --- | --- |
| `relaypatch/relaypatch/verification/verifiers.py` | 3,979 lines, 183,123 B, SHA-256 `2757cb4191e9888c7eb3f42b83ed28315044d7d9f259b374644506457a14f3bf` | 4,477 lines, 205,923 B, SHA-256 `9a4689c73f2d09da0f6a70550ec4c6688a375508733088dd38954d3603d6b0bf` |
| `relaypatch/tests/test_recovery.py` | 4,589 lines, 221,352 B, SHA-256 `9c72f8fabbf69afc64baa60a9c150c40da819fc93dc37082b693893c1b4b199b` | 5,957 lines, 283,621 B, SHA-256 `cf4f8df94003a30df95957a04f228b189f817758c2d81c382059a02deb9e9f36` |
| `artifacts/R12/p1_r8_02_lease_failclosed_fix.md` | — | this file |

Baseline suite (R11): 336 tests (skipped=2), ExecutionSafetyTests 57
(skipped=1), report validator 20/20. New tests added: 25 (all in
ExecutionSafetyTests). Final counts are in §8 below.

## Test method

Tests were written first, run against the untouched R11 product (pre-fix
reproduction), then the product was fixed and the same tests re-run
(post-fix verification). Tests run from inside `relaypatch/` as
`python3 -m unittest discover -s tests -k r12 -v`. Transcripts:

- Pre-fix: `artifacts/R12/r12_prefix_transcript.txt` (SHA-256
  `0c857d6493ad0bd1c2e9e6a5588eda5459c6e791be9567a16f080d0071a58aa8`),
  `Ran 25 tests in 295.044s — FAILED (failures=21)`.
- Post-fix: `artifacts/R12/r12_postfix_transcript.txt` (SHA-256
  `daf29c82692cf86ad360b78966048584ddcf7c76876f282b90e70bed248cffee`),
  `Ran 25 tests in 129.708s — OK`.
- Full suite: `artifacts/R12/r12_full_suite_transcript.txt` (see §8).

The four pre-fix passes were the two controls
(`test_r12_pipe_valid_pipe_runs`,
`test_r12_caller_pid_correct_allows_preexec`), which are expected to pass
on either version, plus `test_r12_kill_caller_before_bootstrap_fork`
(R11 was already fail-closed at that point — deterministic coverage, not
a fix demonstration) and `test_r12_kill_asap_loop_no_orphans` (0/20
orphans on the pre-fix run — at a ~3% per-iteration rate P(0 in 20) ≈
54%, so this does NOT prove the pre-fix code good; see §7 limitations).

---

## R12-01 — parent-death pipe fail-closed

### Verdict items

(a) Pipe-creation failure set both FDs to `None` and ran on; (b) no pipe
fell back to a `getppid()` comparison (vacuous — the launcher is PID 1
of a new PID namespace, `getppid()` is always 0); (c) any other OSError
on pipe read was silently ignored; (d) the continued parent-PID
comparison went with (b).

### Pre-fix reproduction (production path)

`test_r12_pipe_creation_failure_refuses_run` — forced pipe-creation
failure, production path through `_run_restricted`:

```
FAIL: test_r12_pipe_creation_failure_refuses_run
    with self.assertRaises(RelayError) as ctx:
AssertionError: RelayError not raised
```

The run proceeded without a pipe. The other five mechanism tests failed
the same way (run proceeded / launcher exited 0 instead of 125):

- `test_r12_pipe_creation_failure_refuses_bootstrap` — FAIL
- `test_r12_pipe_invalid_fd_refuses_run` — FAIL
- `test_r12_pipe_invalid_fd_refuses_launcher` — FAIL
- `test_r12_pipe_read_error_refuses_run` — FAIL
- `test_r12_pipe_read_error_refuses_launcher` — FAIL
- `test_r12_pipe_missing_refuses_launcher` — FAIL

7 of the 8 R12-01 tests failed pre-fix; the control
(`test_r12_pipe_valid_pipe_runs`) passed.

### Fix (`verifiers.py`)

- Bootstrap (`_BOOTSTRAP_SOURCE`): any `os.pipe()` failure — real
  OSError or the fault seam `"create"` — now prints
  `relaypatch-sandbox-setup-failed: parent-death pipe: …` and returns
  125, refusing the run. The stale comment claiming the launcher "falls
  back to its getppid() check" was removed. Fault seam
  `RELAYPATCH_PARENT_PIPE_FAULT` (`"create" | "badfd" | "readerror"`,
  carried by `_run_restricted` from the module seam
  `_SANDBOX_PARENT_PIPE_FAULT`, line 872): `"badfd"` publishes
  R=999999/W=999998; `"readerror"` publishes a directory fd
  (`os.open("/", O_RDONLY | O_DIRECTORY)`, inheritable) as the read end
  — a directory fd reads as `OSError` EISDIR, the real read-error shape.
  The seam only ever forces a refusal. Bootstrap pipe code ~1107–1165;
  module seams ~860–873.
- Launcher (`_LAUNCHER_SOURCE`): missing/unparsable pipe env vars now
  `_fail("parent-death pipe missing: …")`; the `elif os.getppid() !=
  _parent_pid` branch is deleted entirely (with the now-unused
  `_parent_pid = os.getppid()` line); any `os.read` OSError other than
  `BlockingIOError` now `_fail("parent-death pipe read failed: …")`;
  a read returning `b""` fails (parent died) and a read returning data
  fails (the pipe never carries data). The write-end close (EBADF
  swallowed — in the full tier that fd was already closed pre-exec) is
  kept. Launcher pipe check ~1595–1670.
- Launcher pipe-monitor thread (also the R12-03 continuous guarantee,
  §R12-03): after the one-shot check the read end is kept open and a
  daemon thread does one blocking `os.read` on it for the life of the
  run; any return (EOF / data) or OSError exits the launcher with
  `os._exit(137)` — PID 1 exiting makes the kernel SIGKILL the whole
  namespace. A `threading.Event` handshake set just before the read is
  waited on for up to 5 s, else `_fail`. Launcher imports gained
  `threading` and `signal` (the timeout kill) and `time`.
- Bootstrap forked child: its `RELAYPATCH_BOOTSTRAP_PID` check is now
  fail-closed too — a missing/unparsable pid refuses (exit 125) instead
  of falling back to the before/after `getppid()` comparison; the
  now-unused `_parent_pid` line there was removed (~1260–1290). This
  was the last `getppid()` fallback in the startup chain; a grep for
  `RELAYPATCH_CALLER_PID` and `_parent_pid` in `verifiers.py` now
  returns nothing.

### Post-fix verification (production path)

All 8 R12-01 tests pass (`r12_postfix_transcript.txt`):

```
test_r12_pipe_creation_failure_refuses_run ... ok
test_r12_pipe_creation_failure_refuses_bootstrap ... ok
test_r12_pipe_invalid_fd_refuses_run ... ok
test_r12_pipe_invalid_fd_refuses_launcher ... ok
test_r12_pipe_read_error_refuses_run ... ok
test_r12_pipe_read_error_refuses_launcher ... ok
test_r12_pipe_missing_refuses_launcher ... ok
test_r12_pipe_valid_pipe_runs ... ok
```

### Mutation tests

- The pre-fix run is the mutant for every R12-01 item (mechanism
  absent → run proceeds / launcher exits 0 → test fails); post-fix all
  pass. No separate mutation variant was needed: the fault seams
  (`"create"` / `"badfd"` / `"readerror"`) are themselves the
  deterministic fault injection, and the standalone launcher/bootstrap
  tests exercise the same code without the production path.
- The control `test_r12_pipe_valid_pipe_runs` (real pipe, write end
  held open) passes pre-fix and post-fix, proving the refusal is
  specific to the fault, not a blanket breakage of the pipe path.

---

## R12-02 — caller PID via a per-call channel, never the global environ

### Verdict items

`_popen_sandbox()` mutated process-global `os.environ` to publish
`RELAYPATCH_CALLER_PID` and restored it in `finally`; under concurrent
calls one call could restore it before another call's preexec read it,
falling back to the vacuous `getppid()` comparison. Every read path
had to be fixed the same way; a missing caller PID must be fail-closed.

### Pre-fix reproduction (production path)

- `test_r12_caller_pid_absent_refuses_preexec` — FAIL (preexec ran on
  with no known parent pid).
- `test_r12_caller_pid_wrong_refuses_preexec` — FAIL (wrong pid
  accepted).
- `test_r12_caller_pid_fault_refuses_run` — FAIL (production run with
  the caller-pid fault did not refuse with "no known parent pid").
- `test_r12_concurrent_runs_never_publish_caller_pid_env` — FAIL (the
  monitor observed `RELAYPATCH_CALLER_PID` in `os.environ` during
  concurrent runs; the pre-fix run also lost run 5 to exit 137, see
  §7).

4 of the 5 R12-02 tests failed pre-fix; the control
(`test_r12_caller_pid_correct_allows_preexec`) passed.

### Fix (`verifiers.py`)

- `_restricted_preexec(expected_parent: int | None = None)` (line
  1997): the expected parent pid is now a parameter. Missing (`None`)
  writes `relaypatch-sandbox-setup-failed: no known parent pid (caller
  pid unavailable); refusing to run` and `os._exit(127)`; a mismatched
  pid writes the existing "parent died before PDEATHSIG was set" marker
  and exits 127. The before/after `getppid()` fallback and the
  `_parent_before` read are gone.
- `_popen_sandbox` (line 2112): passes
  `preexec_fn=lambda: _restricted_preexec(_expected_parent)` where
  `_expected_parent` is `os.getpid()` bound per call (or `None` when
  the fault seam `_SANDBOX_CALLER_PID_FAULT == "absent"`, line 873 —
  a fail-closed-only seam). All `os.environ` mutation/read of
  `RELAYPATCH_CALLER_PID` is removed; a grep for the name in
  `verifiers.py` now returns nothing. Concurrent calls cannot interfere
  because the value lives in a per-call closure, not in shared state.
- The bootstrap forked child's `RELAYPATCH_BOOTSTRAP_PID` read path was
  fixed the same way (see R12-01 above): missing/unparsable now refuses
  instead of falling back to `getppid()`.

### Post-fix verification (production path)

All 5 R12-02 tests pass:

```
test_r12_caller_pid_absent_refuses_preexec ... ok
test_r12_caller_pid_wrong_refuses_preexec ... ok
test_r12_caller_pid_correct_allows_preexec ... ok
test_r12_caller_pid_fault_refuses_run ... ok
test_r12_concurrent_runs_never_publish_caller_pid_env ... ok
```

### Mutation tests

- The pre-fix run is the mutant (global-env publication + `getppid()`
  fallback → monitor observes the variable, absent/wrong pid accepted).
- `test_r12_caller_pid_wrong_refuses_preexec` (pid `os.getpid() +
  1000000`) is the wrong-value mutant: it must refuse, and does.
- `test_r12_caller_pid_correct_allows_preexec` is the control: the
  closure passes the right pid and the preexec succeeds, pre-fix and
  post-fix.
- The concurrent test's monitor assertion is the load-bearing detector:
  it samples `os.environ` every 1 ms across the whole test, and pre-fix
  the variable is set during every Popen call, so it is observed
  whatever the start staggering (§7).

---

## R12-03 — lease bound to the verifiable whole tree; stale fail-closed

### Verdict items

The lease recorded one bootstrap pid, not the whole tree; `_lease_is_stale`
could call a lease stale when caller and recorded `sandbox_pid` were both
dead; `_live_ids_in_proc()` returned an empty set when `/proc` could not
be read; past expires + 300 s a lease was unconditionally reclaimable
even while a damaged run still executed; the command timeout was
caller-side `proc.communicate(timeout=...)`, which dies with the caller.

### Pre-fix reproduction (production path)

- `test_r12_lease_binds_sandbox_tree_namespaces` — FAIL:
  `AssertionError: False is not true : lease never bound a pidns: None`
  (the lease carried no pidns/netns at all).
- `test_r12_lease_live_when_bootstrap_dead_but_tree_alive` — FAIL.
- `test_r12_lease_live_when_proc_scan_fails` — FAIL.
- `test_r12_expired_lease_live_while_tree_alive` — FAIL.
- `test_r12_expired_lease_not_reused_when_proc_scan_fails` — FAIL
  (after the test fix described below; first version passed
  spuriously — see the note).
- `test_r12_launcher_timeout_bounds_orphan` — FAIL (no sandbox-side
  timeout existed).

6 of 6 R12-03 tests failed pre-fix.

Note on `test_r12_expired_lease_not_reused_when_proc_scan_fails`: its
first version passed pre-fix spuriously — with PDEATHSIG off the
bootstrap survived the driver kill, so the pre-fix stale rule judged
the lease live via the live `sandbox_pid`, and the test-process grace
was the default 300 s, not 2 s, so the expiry+grace rule never
triggered. The test was fixed (not the product): it now also kills the
bootstrap + its unshare child after killing the driver, and sets the
test process's `_SANDBOX_LEASE_TTL_SECONDS=2` /
`_SANDBOX_LEASE_GRACE_SECONDS=2` around the second acquire. Re-run
pre-fix it then failed genuinely:
`AssertionError: 60000 == 60000: second acquire reused a live tree's
identity on a failed /proc scan`. That corrected version is the one in
the final 25-test pre-fix transcript (21 failures).

### Fix (`verifiers.py`)

- Launcher writes its PID-namespace id to a new
  `RELAYPATCH_PIDNS_FILE` (run-dir `pidns`, right after the existing
  netns-file write, `os.readlink("/proc/self/ns/pid")`, OSError
  swallowed like the netns write) — the pidns covers launcher +
  command + descendants (verified live in a probe before coding:
  command pid 17789, `ns/pid → pid:[4026532458]`,
  `NSpid: 17789 2`; the unshare parent is in a different pidns).
  Launcher pidns write ~1795–1805.
- `_run_restricted` sets `env["RELAYPATCH_PIDNS_FILE"]` and
  `env["RELAYPATCH_CMD_TIMEOUT_SECONDS"] = str(timeout_seconds)` (lines
  4155, 4162), then after Popen polls for the pidns file with the new
  `_wait_for_pidns_file(pidns_file, proc, timeout=30)` (line 2415;
  returns the `pid:[…]` string, or `None` if the proc already exited;
  raises `RelayError` — killing the proc — if the proc is alive and no
  file appears, or if the file names the host PID namespace, via the
  new `_host_pidns_id()`, line 2362). It then binds with the new
  `_SandboxLease.bind_sandbox_tree(proc.pid, pidns, netns)` (line 3458;
  `bind_sandbox_pid` stays as a thin wrapper), where netns comes from
  the existing `_read_netns_id` (`None` tolerated; pidns is primary).
  `_content` records `pidns`/`netns` when set; `_read_lease` (line
  3223) validates them as `str`.
- New strict helpers (lines 2655–2800): `_pid_alive_strict(pid) ->
  True/False/None` (zombie = dead; unexpected OSError = `None`, never
  dead); `_live_ids_in_proc_strict(kind) -> set | None` (`None` when
  `/proc` cannot be listed; `_live_ids_in_proc` is now a wrapper
  returning `set()` on `None`, preserving its best-effort contract);
  `_sandbox_tree_alive(data) -> True/False/None` (`True` if any process
  is in the recorded pidns/netns or the bootstrap pid is alive; `False`
  only on a completed scan finding nothing AND namespaces recorded;
  `None` when there are no identifiers, the scan failed, or only a
  `sandbox_pid` is known and it is dead — a bootstrap pid alone can
  prove life, never death); `_lease_identity_from_path` and
  `_lease_identity_holder_dead` (strict uid/gid scan; unparsable
  filename or failed scan = not dead).
- `_lease_is_stale` (line 3260) rewritten; the R11 rule "past expiry +
  grace → stale whatever is alive" is **deleted**. New rules, in
  order: tree provably alive → LIVE whatever the expiry; caller alive
  + tree bound + tree provably dead → LIVE (caller mid-run/finally);
  caller alive + never bound + past expires+grace → STALE (the
  acquire-layer reclaim for a lease whose run never started a sandbox
  — preserves the R11 `test_lease_renewal_disabled_allows_takeover`
  acquire-level test); caller dead + tree provably dead → STALE;
  caller dead + tree unknown + namespaces recorded (scan failed) →
  LIVE, no expiry reclaim; caller dead + tree unknown + no namespaces
  → STALE only if the recorded sandbox pid is dead/absent AND now is
  past expiry AND no live process holds the lease's identity (strict
  scan); caller liveness undeterminable → LIVE. Unparsable file keeps
  the mtime+TTL rule; missing file stays stale. The lease-constants
  comment block (~828–900) documents the new rules.
- Launcher-side command timeout (`_LAUNCHER_SOURCE` wait loop,
  ~1925–1965): the blocking `waitpid(-1, 0)` is now a `WNOHANG` poll
  (0.05 s); deadline = `time.monotonic() + timeout + 10.0` s from
  `RELAYPATCH_CMD_TIMEOUT_SECONDS` (absent/unparsable/≤0 → no deadline,
  e.g. the probe path). Past the deadline the launcher SIGKILLs the
  command once and keeps reaping until it is reaped. The +10 s grace
  lets the caller's `communicate(timeout)` win while the caller is
  alive, so `timed_out` semantics do not change; the launcher timeout
  is the only bound when the caller is dead.
- The old `_pid_alive` (kill-0 based) is no longer used by
  `_lease_is_stale`; it is left defined in place (harmless, minimal
  diff — no unrelated code was touched).

### Post-fix verification (production path)

All 6 R12-03 tests pass:

```
test_r12_lease_binds_sandbox_tree_namespaces ... ok
test_r12_lease_live_when_bootstrap_dead_but_tree_alive ... ok
test_r12_lease_live_when_proc_scan_fails ... ok
test_r12_expired_lease_live_while_tree_alive ... ok
test_r12_expired_lease_not_reused_when_proc_scan_fails ... ok
test_r12_launcher_timeout_bounds_orphan ... ok
```

`test_r12_lease_binds_sandbox_tree_namespaces` additionally proves the
bound pidns actually contains the run's command (it reads the lease
during a live run and checks a process in that pidns).

### Mutation tests

- The pre-fix run is the mutant for every R12-03 item (no pidns/netns
  binding, expiry+grace reclaim whatever is alive, best-effort scan).
- `test_r12_lease_live_when_proc_scan_fails` contains its own control:
  with readable `/proc` the crafted lease is stale; with
  `os.listdir("/proc")` monkeypatched to raise OSError it must be live.
- `test_r12_launcher_timeout_bounds_orphan` is the timeout mutant's
  counterpart: driver PDEATHSIG off, sleep 60, timeout 5, driver
  killed at ~1 s — the command must die by ~15 s (asserted gone
  within 25 s). Pre-fix the command survived (no sandbox-side bound).

---

## R12-04 — deterministic startup-window death tests

### Verdict items

Kill the caller before/after the bootstrap fork; during unshare
creation; before the launcher sets PDEATHSIG; forced pipe-creation
failure, invalid FD, read error; forced `RELAYPATCH_CALLER_PID`
absence; a second run must NOT take an identity still used by
startup-window processes; after lease expiry + grace, while the
sandbox is still alive, identity reuse must NOT be allowed on the
basis of a failed `/proc` scan. No wait-for-stable dodge (the R11
`_caller_death_scenario()` waited for the victim uid to start the
command plus 0.5 s before SIGKILLing the caller, so its 9/9 pass only
proved post-stabilisation handling).

### Pre-fix reproduction (production path)

- `test_r12_kill_caller_before_bootstrap_fork` — ok (R11 already
  fail-closed here; deterministic coverage, not a fix demonstration).
- `test_r12_kill_caller_during_unshare_creation` — FAIL (setup: the
  pause file never appeared within 30 s — the synchronisation seam
  did not exist yet in the R11 product).
- `test_r12_kill_caller_during_unshare_creation_without_pdeathsig_leaves_orphan`
  — FAIL (same setup failure).
- `test_r12_kill_caller_before_launcher_pdeathsig` — FAIL (same setup
  failure).
- `test_r12_kill_caller_before_launcher_pdeathsig_without_pdeathsig_leaves_orphan`
  — FAIL (same setup failure).
- `test_r12_kill_asap_loop_no_orphans` — ok (0/20 orphans pre-fix —
  probabilistic luck, P(0 in 20) ≈ 54% at a ~3% rate; not a proof).

The four pause-seam failures pre-fix are setup failures (missing seam),
not mechanism failures; they are reported precisely as such. The
mutation variants are what prove the mechanism is load-bearing (below).

### Fix (`verifiers.py` + tests)

- Pause seams (tests only, 120 s bound, poll every 0.05 s):
  bootstrap child, after `os.unshare(CLONE_NEWUSER)` + the setgroups
  clear and before writing ready, honours
  `RELAYPATCH_BOOTSTRAP_UNSHARE_PAUSE_FILE` (writes `PAUSED <pid>`,
  waits for removal) (~1320–1345; bootstrap source gained
  `import time`); launcher, at the very top of `_main()` before
  PDEATHSIG, honours `RELAYPATCH_LAUNCHER_PAUSE_FILE` (~1528–1545).
  Both travel in the ambient environ through `_run_restricted`'s env
  copy. The bootstrap child is already PDEATHSIG-bound when it pauses,
  so a caller death still kills it while paused; the launcher is NOT
  PDEATHSIG-bound while it pauses (that is the point of the test — the
  parent-death pipe, checked immediately after, is what must refuse
  it).
- The R12 driver (`R12_LEASE_DRIVER_SOURCE` in `test_recovery.py`)
  runs a real `_run_restricted_simple` in a subprocess with
  `pdeathsig=9|none, ttl, interval, grace, renewal=on|off, sleep,
  timeout` keys, plus an `acquire-only` mode (leases, prints
  `ACQUIRED uid-<N>.lease <run_id>`, waits to be killed, never forks a
  bootstrap) for the before-fork kill point.
- The kill-asap loop (20 iterations, kill the moment the bootstrap
  appears, no wait-for-stable) is probabilistic support only, not the
  proof; the proof is the pause-seam tests.

### Post-fix verification (production path)

All 6 R12-04 tests pass:

```
test_r12_kill_caller_before_bootstrap_fork ... ok
test_r12_kill_caller_during_unshare_creation ... ok
test_r12_kill_caller_during_unshare_creation_without_pdeathsig_leaves_orphan ... ok
test_r12_kill_caller_before_launcher_pdeathsig ... ok
test_r12_kill_caller_before_launcher_pdeathsig_without_pdeathsig_leaves_orphan ... ok
test_r12_kill_asap_loop_no_orphans ... ok
```

### Mutation tests

- The two `..._without_pdeathsig_leaves_orphan` variants PASS post-fix
  by asserting the orphan DOES appear when PDEATHSIG is off — i.e.
  the mechanism is load-bearing: remove it and the test's subject
  (a surviving command after a startup-window caller death) appears.
  Pre-fix they failed on setup (no pause seam), so the pair
  (mechanism test passes + mutation test passes) is the complete
  argument, not either alone.
- The kill-asap loop post-fix is 0/20 orphans; pre-fix it was also
  0/20 (luck, see above). It is reported as probabilistic support
  only, never as the proof.

---

## Incident found during post-fix verification: the probe poisoned by the fault seams

The first post-fix run of the 25 tests came back `FAILED (failures=11,
errors=1)` in 513.233 s — every failure the same message:

```
RelayError: isolation_violation: restricted execution environment
unavailable (sandbox could not be built: unshare user+net namespace);
refusing to run untrusted code unisolated
```

Diagnosis (minimal reproduction: the three tests
`test_r12_caller_pid_absent_refuses_preexec`,
`test_r12_caller_pid_correct_allows_preexec`,
`test_r12_caller_pid_fault_refuses_run` in one process — the third
fails in 0.100 s; the same three without the fault test pass):

1. `_run_restricted` probes the sandbox first (`_get_sandbox_prefix`
   → `_probe_sandbox_prefix` → `_popen_sandbox`). The probe's
   bootstrap is a real bootstrap, and `_popen_sandbox` applied the
   module-global `_SANDBOX_CALLER_PID_FAULT` to it too — so with the
   seam set the probe's own bootstrap refused ("no known parent pid"),
   the probe failed, and the failure was cached as
   `_SANDBOX_PREFIX = None`. Every later in-process run then failed
   with "sandbox could not be built" instead of the fault the test
   asked for. (The standalone launcher/bootstrap/preexec tests passed
   throughout — they never call `_run_restricted` — which is how the
   poisoning was isolated to the probe path.)
2. The probe builds `probe_env = dict(os.environ)`, so a pause var set
   for a driver's run (`RELAYPATCH_BOOTSTRAP_UNSHARE_PAUSE_FILE` /
   `RELAYPATCH_LAUNCHER_PAUSE_FILE` via the driver subprocess env)
   made the probe's own bootstrap/launcher pause up to 120 s, blowing
   the probe's 30 s `communicate` timeout and poisoning the cache the
   same way. This is why the driver kill-point tests failed with
   "driver never leased" in that run.

Both are product defects, not test defects: a fault-injection seam
must not break the product's own environment probe, and the probe must
measure the un-faulted production sandbox. Fixed in the product
(`verifiers.py`):

- `_get_sandbox_prefix` (line 2305) now clears both fault seams for
  the probe and restores them in `finally`. `_probe_sandbox_prefix`
  is only ever called from there, so the shield covers every probe.
- `_probe_sandbox_prefix` (line ~2210) now scrubs
  `RELAYPATCH_PARENT_PIPE_FAULT`,
  `RELAYPATCH_BOOTSTRAP_UNSHARE_PAUSE_FILE` and
  `RELAYPATCH_LAUNCHER_PAUSE_FILE` from `probe_env`. The real run
  still receives them through `_run_restricted`'s own env copy.

Re-verification: the same three-test reproduction then passed 4/4
(including `test_r12_pipe_creation_failure_refuses_run`). The second
full 25-test run came back `FAILED (failures=1)` in 126.679 s — the
single remaining failure was the concurrent test's exit 137, a
separate pre-existing peak-load issue (see §7), fixed in the test's
load parameter as documented there. The third full run is `OK` (§8).

---

## Full-suite regressions found and fixed

The first full-suite run came back `Ran 361 tests in 222.908s —
FAILED (failures=2, skipped=2)` (transcript overwritten by the final
passing run; the two failures are recorded here verbatim). Both were
investigated, neither was skipped, and both are fixed in
`test_recovery.py` (no product change for either):

1. `test_launcher_issues_prctl_when_enabled` — deterministic.
   It runs the launcher standalone under `strace` with `/bin/true`
   and expects exit 0. Post-fix the launcher refuses with exit 125:
   `relaypatch-sandbox-setup-failed: parent-death pipe missing: no
   pipe fds in environment`. That refusal is the R12-01 contract
   itself (no pipe → refuse; the launcher cannot distinguish "run
   standalone by a test" from "run via a broken bootstrap"), so the
   test was updated to the new contract, not weakened: it now gives
   the standalone launcher a real parent-death pipe (the test holds
   the write end open, the monitor thread blocks on the read end),
   exactly like the R12-01 control test. Its assertions are
   unchanged (returncode 0; the `prctl(PR_SET_NO_NEW_PRIVS, …)`
   trace lines present/absent per env value). Verified alone: OK.

2. `test_lease_renewal_refuses_to_clobber_live_foreign_lease` —
   order/timing-dependent (passed 5/5 alone, failed in the full
   suite): `AssertionError: 60001 != 60000 : thief did not take the
   victim identity`. Root cause is a pre-existing race in the test's
   own setup, not the product: clearing `go` only stops NEW
   renewals, but a renewal already inside `_renew_lease_files` when
   `go` is cleared recreates the victim lease file after the
   `rmtree`, so the thief's acquire sees a live lease for 60000 and
   takes 60001. (The scan roots are neutralised to an empty dir in
   this test, so a lease file is the only possible blocker.) The
   product renewal path is untouched by R12. Fix: after `go.clear()`
   the test now waits for renewal quiet — no new status for 1.0 s
   (the loop appends exactly one status per renewal and ticks every
   0.5 s, so that proves no renewal is in flight and none can start)
   — and asserts quiet was reached, before deleting the directory.
   Its assertions are unchanged (thief takes the victim identity;
   renewal reports "stolen" and leaves the foreign lease intact).
   Verified alone: OK (3/3 after the fix).

## Full new-test list (25, all in ExecutionSafetyTests)

R12-01 (8):

1. `test_r12_pipe_creation_failure_refuses_run`
2. `test_r12_pipe_creation_failure_refuses_bootstrap`
3. `test_r12_pipe_invalid_fd_refuses_run`
4. `test_r12_pipe_invalid_fd_refuses_launcher`
5. `test_r12_pipe_read_error_refuses_run`
6. `test_r12_pipe_read_error_refuses_launcher`
7. `test_r12_pipe_valid_pipe_runs` (control)
8. `test_r12_pipe_missing_refuses_launcher`

R12-02 (5):

9. `test_r12_caller_pid_absent_refuses_preexec`
10. `test_r12_caller_pid_wrong_refuses_preexec`
11. `test_r12_caller_pid_correct_allows_preexec` (control)
12. `test_r12_caller_pid_fault_refuses_run`
13. `test_r12_concurrent_runs_never_publish_caller_pid_env`

R12-03 (6):

14. `test_r12_lease_binds_sandbox_tree_namespaces`
15. `test_r12_lease_live_when_bootstrap_dead_but_tree_alive`
16. `test_r12_lease_live_when_proc_scan_fails`
17. `test_r12_expired_lease_live_while_tree_alive`
18. `test_r12_expired_lease_not_reused_when_proc_scan_fails`
19. `test_r12_launcher_timeout_bounds_orphan`

R12-04 (6):

20. `test_r12_kill_caller_before_bootstrap_fork`
21. `test_r12_kill_caller_during_unshare_creation`
22. `test_r12_kill_caller_during_unshare_creation_without_pdeathsig_leaves_orphan`
    (mutation)
23. `test_r12_kill_caller_before_launcher_pdeathsig`
24. `test_r12_kill_caller_before_launcher_pdeathsig_without_pdeathsig_leaves_orphan`
    (mutation)
25. `test_r12_kill_asap_loop_no_orphans` (probabilistic support only)

New helpers: `R12_LEASE_DRIVER_SOURCE` (lease driver subprocess),
`_r12_set_seam`, `_r12_write_source`, `_r12_driver`, `_r12_kill`,
`_r12_run_dirs`, `_r12_read_lease`, `_r12_wait_lease`,
`_r12_cleanup_driver`, `_r12_fork_preexec`.

## Full-suite result

`python3 -m unittest discover -s tests` from inside `relaypatch/`:

```
Ran 361 tests in 225.169s

OK (skipped=2)
```

Transcript: `artifacts/R12/r12_full_suite_transcript.txt` (SHA-256
`8523bacbd8f1e9e646563d0942254f6407842c7919a2f15d5d2e75d08ee7e992`).
361 = 336 baseline + 25 new; skipped=2 matches the R11 baseline.
ExecutionSafetyTests counted directly from the loader: 82 total
(57 baseline + 25 R12), of which 25 are `test_r12_*`.
Report validator (`python3 artifacts/W13/validate_report.py`):
20/20 `PASS`, `ALL CHECKS PASSED`.

Two failures appeared in the first full-suite run (361 tests, 2
failures, 222.908 s) and were fixed without skipping — see
"Full-suite regressions found and fixed" above
(`test_launcher_issues_prctl_when_enabled`: the R12-01 no-pipe
contract; `test_lease_renewal_refuses_to_clobber_live_foreign_lease`:
a pre-existing renewal race in the test setup). The final run above
is clean.

## Limitations (honest)

1. **Host privilege.** This VM's host sets `NoNewPrivs: 1` for all
   processes and the VM runs as kuid 131072, not true root. The
   sandbox paths are exercised as this unprivileged user, which is the
   production shape for this project, but no proof here depends on
   real-root behaviour and none was attempted.
2. **Kill-asap loop is probabilistic.** Pre-fix 0/20 and post-fix 0/20
   orphans. At the known ~2–5% per-iteration rate the pre-fix 0/20 has
   probability ≈54%, so the loop alone proves nothing either way. The
   deterministic proof is the pause-seam kill-point tests (§R12-04),
   not the loop.
3. **Pause-seam pre-fix failures were setup failures.** The four
   kill-point tests failed pre-fix because the synchronisation seams
   did not exist (pause file never appeared), not because an orphan
   was observed. Their pre-fix FAIL is "no seam", and the mechanism
   proof is the post-fix pass paired with the PDEATHSIG-off mutation
   variants (which assert the orphan DOES appear without the
   mechanism).
4. **Never-bound lease reclaim rests on the identity-holder scan.**
   When a lease records no namespaces and no sandbox pid, staleness
   requires the recorded bootstrap pid dead/absent AND past expiry AND
   no live process holding the identity (strict `/proc` scan). If
   `/proc` is unreadable at that point the lease is judged live — that
   is the fail-closed trade-off, and it means a never-bound lease can
   block its identity until `/proc` is readable again.
5. **A live tree now protects its identity indefinitely.** The R11
   "past expiry + grace → stale whatever is alive" rule is deleted by
   design (verdict §3). The bound on a damaged run is the renewal
   thread terminating it at the lifetime cap (3600 s) plus the
   launcher-side command timeout. If both were somehow defeated, a
   run could hold its identity indefinitely — the fail-closed trade-off
   chosen per the verdict, not an oversight.
6. **Concurrent test uses a 0.5 s start stagger.** Eight simultaneous
   sandboxes exceed this VM's memory (149 MB free at the time of
   writing) and one or two are SIGKILLed with exit 137 — a
   pre-existing peak-load ceiling, not an R12 defect: the pre-fix run
   of the same test already lost run 5 to exit 137; sequential runs
   pass 8/8; four simultaneous pass 2/2 at 936 MB available but fail
   1/2 at 552 MB available; eight with 0.5 s stagger pass (4/4 probe
   trials, 3/3 as the test). The stagger caps peak live sandboxes at
   ~3. It does not weaken the regression: the monitor assertion
   (samples `os.environ` every 1 ms; pre-fix the variable is set
   during every Popen call) is stagger-independent, and the exit-0
   assertion cannot detect the race pre-fix anyway (the `getppid()`
   fallback passes while the parent lives). No assertion was removed
   or weakened; only the start timing changed, and the reason is
   documented in the test's own comment. Direct OOM-killer
   confirmation was not obtainable from here (`dmesg` restricted, no
   OOM lines in readable logs), so the mechanism is stated as
   "peak-load SIGKILL, most consistent with OOM under this VM's memory
   pressure", not as a proven OOM kill.
7. **Launcher `fork()` warning (cosmetic).** The monitor thread makes
   the launcher multi-threaded, so CPython prints
   `DeprecationWarning: This process (pid=1) is multi-threaded, use of
   fork() may lead to deadlocks in the child` at the command fork
   (`launcher.py:322`). It appears in the run's stderr; the command
   still runs. No action taken — it is a warning, not a failure.
8. **Two ResourceWarnings in the pre-fix transcript** (unclosed driver
   stdout/stderr pipes in the test harness for
   `test_r12_kill_caller_before_bootstrap_fork`; an unclosed file at
   `verifiers.py:2558` in pre-existing product code). Cosmetic,
   out of scope, not fixed.
9. **Exact micro-race of the ~2–5% kill-asap orphan was not isolated
   from first principles.** Each R11 mechanism is sound in isolation
   (PDEATHSIG at three points, the parent-death pipe one-shot check);
   the R12 answer is structural, not a patch to one race: a continuous
   monitor thread on the pipe (any EOF/data/error exits PID 1, which
   the kernel turns into SIGKILL for the namespace) plus a fail-closed
   pipe check at every point, plus deterministic kill-point tests at
   each startup stage. The kill-asap loop (0/20 post-fix) is supporting
   evidence only.
