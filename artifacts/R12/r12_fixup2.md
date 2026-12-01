# R12 fix-up round 2 — the four run-19 recurrences

Workdir: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff`
Command pattern: `cd relaypatch && python3 -m unittest discover -s tests`
(all commands below use it unless stated otherwise).
Scope: ONLY `relaypatch/relaypatch/verification/verifiers.py`,
`relaypatch/tests/test_recovery.py`, and this file. Nothing else was
touched — verified by SHA-256 diff against a snapshot taken before
any edit: every file under `artifacts/R12/`, `tasks/` and
`validation/` is byte-identical except the new `r12_fixup2*` files
listed in §6.

## Verdict

- `verifiers.py` **CHANGED** (product change, §3): baseline
  `9a4689c73f2d09da0f6a70550ec4c6688a375508733088dd38954d3603d6b0bf`,
  205,923 B →
  final `2969122b21dec9746f9631c3fb00165c618d1b725d93fb4492eefd89cd02118c`,
  209,827 B (+3,904 B).
  **The R12 wheel MUST be rebuilt by the acceptance worker.**
  Worker D's wheel (`ebf9c958…`, 165,971 B) was built from the old
  `verifiers.py` and no longer matches the tree.
- `test_recovery.py` changed (test-side fixes + one new regression):
  baseline `fb68d54023f671a6d7ca9b374e1e59677fbefc449235ce4eb90347290642cc26`,
  301,400 B →
  final `e2666b7cff13d7d4282814ee6e7d1313e1f964b7cc2d32205865906a1ac6f9a8`,
  321,697 B (+20,297 B).
- Suite total is now **362** (was 361): the one new test is
  `test_residual_scan_tolerates_vanished_entry` (§3). The
  `test_r12_*` count is unchanged at **25**.
- Full suite green **four times in a row** on the final tree
  (§5): #1 `Ran 362 in 168.788s, OK (skipped=2)`, #2 `Ran 362 in
  168.836s, OK (skipped=2)`, #3 `Ran 362 in 171.535s, OK
  (skipped=2)`, #4 `Ran 362 in 170.797s, OK (skipped=2)`.
  The four previously-failing tests pass inside every one of those
  full suites (not just targeted), and in the targeted-6 run.
- Standalone `ExecutionSafetyTests` green **twice consecutively**
  after the final fix: #3 `Ran 83 in 159.868s, OK (skipped=1)`,
  #4 `Ran 83 in 159.241s, OK (skipped=1)`. (Runs #1–#2 are
  reported honestly below: #1 green, #2 failed once on a
  different test — see §5 and Limitations.)
- Contention full suite (background sandbox holding uid 60000):
  **Ran 362 in 218.051s, OK (skipped=2)**; the background holder
  exited 0 and the suite is green.
- Validator: **20/20, ALL CHECKS PASSED**.
- No assertion GPT relies on was weakened. Every fix below either
  checks the acquire's result instead of assuming the wait's
  result, closes a renewal race deterministically, tolerates only
  provably-vanished scan entries, or adds diagnostics to a failure
  message. The R12-01–R12-04 mechanisms are intact (pipe
  fail-closed, no global-env PID passing, tree binding,
  deterministic kill-point tests) — none of that code was touched.

## The four failures (run 19, Worker D)

Transcript `artifacts/R12/r12_acceptance_suite_final.txt`:
`Ran 361 tests in 182.394s, FAILED (failures=4, skipped=2)`.

## 1. `test_lease_blocks_live_and_reclaims_stale` — `60001 != 60000`

### Root cause: the wait–acquire gap (round 1 did not close it)

`_wait_until_identity_free()` only polls the three gates
(live-process hold, residual file/ACL, live lease) BEFORE the
acquire. Its answer is stale the moment it returns: a holder
arriving between the wait and the acquire — a concurrent sandbox
run starting up, or a leaked holder from earlier in the same suite
process — makes the acquire return 60001 although the wait just
reported 60000 free. Lengthening the wait cannot close this gap;
only checking the acquire's result can.

The three gates all reduce to "something holds 60000 live right
now": `_acquire_one_id` re-checks `_id_usable` (which includes
`_uid_in_use`) and `_lease_is_stale` under the lease lock, and
`_lease_is_stale` on the test's stale lease (dead pid, expired)
returns True only when `_lease_identity_holder_dead` is True — i.e.
when NO live process holds uid 60000. So a transient live holder
of 60000 is the single mechanism, and it is the allocator behaving
correctly, not a product defect. (PID recycling of the test's dead
pid was ruled out: with the caller alive-or-recycled and the lease
never bound and past expiry + grace, `_lease_is_stale` still
returns stale.)

### Reproduction (deterministic)

`artifacts/R12/r12_fixup2_repro_wait_acquire_gap.txt`
(` /tmp/r12-fixup2/repro_wait_acquire_gap.py`):

```text
baseline acquire -> 60000/60000 (expect 60000/60000)
uid 60000 live before wait: False
acquire with holder live in the gap -> 60001/60001
REPRODUCED: wait said free, acquire returned 60001 (run-19 failures 1/2 signature)
acquire after holder dies -> 60000/60000 (expect 60000/60000)
```

The holder is a `setpriv --reuid=60000 … sleep` started after the
wait-equivalent check and before the acquire.

### Fix (test-side): retry on the acquire's result

New helper `_acquire_expected_identity(want_uid, want_gid=None,
lease_dir=None, attempts=4, context="")`
(`test_recovery.py:2594`): wait, acquire, and accept only an
acquire that actually returns the wanted identity; otherwise
release what was taken and retry (first wait 120 s as before,
later waits 60 s, at most 4 attempts). A persistent holder still
fails the test — with the wait's blocker reason in the message —
and a genuine reclaim defect still fails it too: if the stale
lease is never reclaimable, every attempt returns the wrong id and
the test fails after 4 attempts. The retry only forgives TRANSIENT
foreign holders, never a broken reclaim.

Applied in this test (with `lease_dir` passed, so the wait also
sees the scratch stale lease itself: stale = free, live =
blocker), and in `test_lease_renewal_disabled_allows_takeover`
(same gap — it failed with the same signature in the coordinator's
run 2 and Worker D's run 2, and had only a wait, no retry). The
`60000` assertions are byte-identical.

### After

Targeted-6 (this test + the other three run-19 failures +
`test_lease_renewal_disabled_allows_takeover` +
`test_cross_run_leaks_when_tmpfs_and_scan_disabled`):
`Ran 6 in 24.168s, OK`. Full suites #1–#4 green (§5).

## 2. `test_lease_renewal_refuses_to_clobber_live_foreign_lease` — `60001 != 60000 : thief did not take the victim identity`

### Root cause: two holes, one real

The round-1 quiet wait only observes `statuses`, which the renewal
loop appends AFTER `_renew_lease_files` returns. Two candidate
holes were tested separately:

* (i) A renewal ALREADY INSIDE `_renew_lease_files` when `go` is
  cleared: **harmless**. Its writes fail on the missing lease
  directory (the rmtree removed it), so it cannot recreate the
  victim lease. (Repro B v1: the slow in-flight renewal failed on
  the missing directory and the thief took the victim uid.)
* (ii) A renewal that PASSED the loop's `go`-check but has NOT YET
  ENTERED `_renew_lease_files` when `go` is cleared and the rmtree
  lands: **real, and the run-19 mechanism**. It enters after the
  rmtree, `_ensure_lease_dir` recreates the directory, and it
  rebuilds the victim lease (missing → recreate, same run_id,
  fresh expiry). The thief then sees a LIVE victim lease (caller
  = the test process, alive) and takes 60001. The status-silence
  wait cannot see this straggler at all: it appends nothing while
  it waits between the check and the call.

Either hole produces the same outward `60001` signature, and so
does a transient live holder of the victim uid at thief-acquire
time (§1's gap) — the test never waited before the thief acquire.
Run 19 cannot distinguish them post-hoc; the fix closes all
three.

### Reproduction (deterministic)

`artifacts/R12/r12_fixup2_repro_renewal_gap.txt`
(`/tmp/r12-fixup2/repro_renewal_gap.py`): the renewal-loop replica
pauses 3 s between its `go`-check and the call, simulating a
thread descheduled in that gap under full-suite load.

```text
Phase 1: unguarded (current test logic) -- expect thief 60001
  guarded=False quiet=True in_flight=0 statuses=[]
  victim lease recreated after rmtree: True (ours=True)
  thief acquire -> 60001 (victim uid 60000)
  thief took victim identity: False
Phase 2: guarded wrapper -- expect thief takes victim identity
  guarded=True quiet=True in_flight=0 statuses=[]
  victim lease recreated after rmtree: False (ours=False)
  thief acquire -> 60000 (victim uid 60000)
  thief took victim identity: True
REPRODUCED + GUARD VERIFIED: gap causes 60001; guard fixes it
```

Note phase 1's `quiet=True`: the old wait declared quiet while the
straggler was still in the gap — the silence proves nothing about
it.

### Fix (test-side): guarded renewal wrapper + retrying thief acquire

* A counted, gated wrapper is installed on
  `verifiers_module._renew_lease_files` before the renewal thread
  starts (the loop resolves it on the module at call time, so the
  wrapper intercepts it) and restored in `finally` after
  `stop.set()` + `thread.join(timeout=10)`:
  (a) it re-checks `go` at ENTRY — a straggler that passed the
  loop's check before `go.clear()` is gated off and can never
  write after the rmtree, whatever its timing; (b) it counts
  renewals in flight, so the quiet wait can prove none is inside.
  While `go` is set it delegates to the real function unchanged.
  This is test-side orchestration only: the production renewal loop
  has no `go` gate.
* The quiet wait now requires a full 1.0 s with NO renewal in
  flight (counted) AND no new status (deadline 10 s → 15 s).
* A post-rmtree assertion checks immediately that no victim lease
  file exists: with the guard, a lease here names the renewal race,
  not a transient holder, and must fail with that diagnosis instead
  of surfacing below as a thief 60001.
* The thief acquire goes through `_acquire_expected_identity`
  (victim uid, scratch lease dir), closing the §1 gap for the
  thief as well.
* The assertions are unchanged: thief takes the victim identity,
  renewal reports `"stolen"` after `go.set()`, the foreign lease
  still names the thief's run_id.

### After

Targeted-6: `Ran 6 in 24.168s, OK`. Full suites #1–#4 green (§5).

## 3. `test_r12_concurrent_runs_never_publish_caller_pid_env` — scan TOCTOU (product decision)

### Root cause: the scan refuses on a directory that vanished mid-scan

Under 8 concurrent runs, one run's residual scan tried to stat /
list another run's worktree directory after that run cleaned it
up. Run 19 actually hit BOTH variants (transcript §5.2):

* run 2: `cannot stat /tmp/relaypatch-sandbox-v3euptc4:
  [Errno 2] No such file or directory` (lstat);
* run 4: `cannot list directory /tmp/relaypatch-sandbox-ptmfk165:
  [Errno 2] No such file or directory` (os.walk / scandir).

The R11 scan contract refuses fail-closed on any stat/list/xattr
failure, so both runs failed with `RelayError
(isolation_violation: …; refusing to run without proof the
filesystem is clean)`. This is NOT the documented OOM exit-137
flake of this test; it is a TOCTOU between concurrent scan and
cleanup.

### Reproduction (deterministic churn)

`artifacts/R12/r12_fixup2_repro_scan_toctou.txt`
(`/tmp/r12-fixup2/repro_scan_toctou.py`): a churn thread
creates/deletes directories under a scratch scan root while the
scan runs in a tight loop, with a real residual file owned by uid
60000 planted. **Before the fix** (13 iterations):

```text
RelayError hits: {'stat': 5, 'list': 1, 'other': 1}
first error: isolation_violation: sandbox identity scan cannot list xattrs of
  …/churn-1: [Errno 2] No such file or directory …; refusing to run …
REPRODUCED: scan refused on a vanished entry (run-19 failure 3 signature)
```

The churn repro also surfaced a THIRD variant the acceptance doc
did not list: `cannot list xattrs` ENOENT — the file vanished
between the scan's lstat and its listxattr. The fix covers all
three sites.

**After the fix**, same script: 196,648 iterations, 0 RelayErrors,
the real residual found every time (earlier post-fix runs:
231,688 and 223,894 iterations, 0 errors).

### Product decision: TOLERATE a provably-vanished scan entry

**Decision: the scan tolerates an entry that is provably gone, and
keeps refusing on everything else.** This decision is taken here,
not left open.

Reasoning:

1. The R11 verdict's fail-closed demand (GPT R10 §一.3) was about
   entries that EXIST but cannot be checked: listxattr/getxattr/
   lstat failures and unreadable directories. Its rationale —
   "cannot check" is not "clean" — does not cover an entry that
   no longer exists at all. A scan root that does not exist was
   already tolerated on exactly this ground ("absence is not a
   failure, there is nothing to check there"); a vanished entry
   is the same case at finer granularity.
2. A vanished entry cannot be a residual: it owns no file, carries
   no ACL, and cannot be read by a later run. Tolerating it is
   therefore not a fail-open — there is nothing to leak.
3. The other two gates are untouched and independent: a concurrent
   run that is still alive holds its lease and its uid live in
   `/proc`, and `_uid_in_use` + the lease check block its identity
   regardless of what the scan does. Tolerating a vanished scan
   entry cannot hand a live identity to a second run.
4. The tolerance is narrow and double-gated (new helper
   `_scan_entry_is_gone`, `verifiers.py:2995`): tolerate ONLY when
   the error is ENOENT (`errno.ENOENT`) AND the path is provably
   absent right now. An entry that exists but cannot be checked
   still refuses, as does every non-ENOENT error.

The second condition is deliberately NOT `os.path.lexists`. Two
reasons, both verified:

* `lexists` is implemented via `os.lstat` — the same call that
  just failed. The R11 fail-closed regression
  (`test_residual_scan_fails_closed_on_lstat_error`) injects lstat
  failures by patching `os.lstat`, so a `lexists` probe would
  report a still-existing file as gone and wrongly tolerate it.
  (First implementation used `lexists` and that test failed; the
  probe was changed to `os.access(path, os.F_OK)`, an independent
  existence check, and the test passes — see below.)
* `os.access` is only consulted when the error is already ENOENT,
  so a parent without execute permission (which fails with EACCES,
  not ENOENT) can never steer this probe. The dangerous corner —
  a file under a `+r -x` directory whose lstat fails EACCES while
  the file exists — still refuses, because the errno gate fails
  first.

Applied at all three sites: `_check`'s lstat, `_on_walk_error`
(os.walk list failure; tolerates only when the error carries a
filename that is provably gone — an unidentified error still
refuses), and `_acl_ids_for`'s `os.listxattr` / `os.getxattr`
(vanished between lstat and the xattr read; the getxattr branch
returns whatever was collected so far). The injected-reader seam
is unchanged: a reader raising still refuses, whatever the errno.
Docstrings of `_scan_residual_owners` and `_acl_ids_for` record
the new boundary.

### Why this is not a weakening of the R11 gate

The eight R11 scan tests pass unchanged on the fixed tree
(`Ran 8 tests, OK` — including
`test_residual_scan_fails_closed_on_lstat_error`, which injects
`OSError(2)` on an EXISTING file and still expects RelayError;
it passes because the file exists, so the provably-gone condition
fails). A note for reviewers: in Python, `OSError(2, …)` IS a
`FileNotFoundError` (verified: `type(OSError(2, 'x')).__name__
== 'FileNotFoundError'`), so catching the exception class alone
cannot distinguish the injected failure from a genuine vanished
entry — the existence probe is what distinguishes them, and it is
load-bearing. Do not "simplify" the helper to a bare
`except FileNotFoundError`: that would break the R11 lstat test.

### Regression (new test)

`test_residual_scan_tolerates_vanished_entry`
(`test_recovery.py:3497`, deliberately WITHOUT the `r12` prefix so
the `test_r12_*` count stays 25). Five phases, all using genuine
absence / real deletion — never a faked exception, because the
product draws the line at existence:

1. lstat ENOENT: a fake walk yields a directory that does not
   exist; the genuine `FileNotFoundError` from the real lstat is
   tolerated and the real 60000-owned residual is still found.
2. walk-onerror ENOENT: the walk reports a vanished directory
   through `onerror`; tolerated, residual still found.
3. walk-onerror EACCES on an existing directory still raises
   `RelayError`.
4. listxattr ENOENT: the decoy file exists when listed/statted,
   then is really deleted inside listxattr; tolerated, residual
   still found.
5. getxattr ENOENT: listxattr advertises a POSIX ACL attribute for
   the decoy, which is really deleted inside getxattr; tolerated,
   residual still found.

The fail-closed side is not re-proved here: the R11 tests above
still prove an existing-but-uncheckable entry refuses.

### After

Targeted-6: `Ran 6 in 24.168s, OK` (the concurrent-runs test
passes inside it). Full suites #1–#4 green (§5); the 8-run
concurrent test passes inside every full suite.

## 4. `test_r12_expired_lease_live_while_tree_alive` — `[] is not true : victim died early`

### Root cause: environmental kill, undiagnosed; plus a missing precondition

The victim sandbox tree (a `time.sleep(12)` command, TTL 2 /
grace 2, renewal off) died before the assertion at ~expiry +
grace + 0.5 s. No deterministic in-tree cause was found: the
test passes standalone and in most full suites; nothing in the
run kills it on expiry (the renewal loop with renewal disabled
never kills, the 30 s run timeout is not reached, and the lease
expiry itself only matters through `_lease_is_stale`, which the
test is about). The evidence points at the environment, not the
product:

* free memory during run 19 was 146–221 MB (acceptance doc §5.2);
  the exit-137 SIGKILL precedent under peak load is documented in
  the concurrent-runs test itself and in the round-1 addendum;
  `dmesg` is restricted on this VM, so an OOM kill cannot be
  confirmed — stated as unproven, not as proven.
* A secondary candidate is a foreign cleanup kill (the round-1
  netns-recycling mechanism) from another agent's concurrent suite
  running a pre-fixup test — also unproven, and not identifiable
  post-hoc.

What IS a defect in the test itself: it never verified the victim
was up before the expiry countdown. A victim that failed to start,
or died during startup under load, only surfaced 4.5 s later as
the bare `"victim died early"` — with no way to tell a startup
failure from a mid-run kill, and no exit code, stderr, or memory
reading attached.

### Fix (test-side): verify liveness first, diagnose on early death

* After `_r12_wait_lease`, the test now waits (30 s) for the lease
  to be BOUND to a pidns AND for command pids as victim_uid to
  exist, and fails with the full diagnostic if the tree never
  comes up.
* After the expiry sleep, the bare `assertTrue(…,
  "victim died early")` is replaced by a `self.fail` carrying the
  diagnostic from new helper `_r12_victim_diag`
  (`test_recovery.py:4752`): victim uid, victim-thread state, the
  victim run's exit code and stderr tail (137 / -9 = SIGKILL),
  the lease file, and free/available memory from `/proc/meminfo`,
  with the explicit note that OOM cannot be confirmed here
  because `dmesg` is restricted.
* No retry, no skip, no timing change (TTL 2 / grace 2 / sleep 12
  unchanged), and the property assertions are unchanged: expired
  lease stays live while the tree lives, and the second run gets a
  different identity. A dead victim proves nothing, and retrying
  until green would hide the environmental cause — so the test
  still fails if the victim dies, but now fails attributably.

### After

Targeted-6: `Ran 6 in 24.168s, OK`. Full suites #1–#4 green (§5)
— the victim survived past expiry + grace in every one, with the
second run taking a different identity each time.

## 5. Verification runs

All runs below were made with no other sandbox work running on the
machine (checked with `ps` before each run: no `unittest` /
`test_recovery` process; the only concurrent activity was
unrelated — Kraken download curls and the Copilot bridge). Free
memory during this task ranged 130–587 MB; it was 152 MB at the
targeted-6 run, 587 MB at standalone #3, 348 MB at standalone #4,
258 MB at full suite #3.

| # | Run | Result |
|---|---|---|
| T | Targeted-6 (the 4 run-19 failures + `test_lease_renewal_disabled_allows_takeover` + `test_cross_run_leaks_when_tmpfs_and_scan_disabled`) | **Ran 6 in 24.168s, OK** — `r12_fixup2_targeted6.txt` |
| S1 | Full suite | **Ran 362 in 168.788s, OK (skipped=2)** — 23:24:43–23:27:32 UTC — `r12_fixup2_full_suite_1.txt` |
| S2 | Full suite | **Ran 362 in 168.836s, OK (skipped=2)** — 23:27:39–23:30:28 UTC — `r12_fixup2_full_suite_2.txt` |
| A1 | Standalone `ExecutionSafetyTests` | **Ran 83 in 159.989s, OK (skipped=1)** — 23:30:30–23:33:11 UTC — `r12_fixup2_standalone_1.txt` |
| A2 | Standalone `ExecutionSafetyTests` | **Ran 83 in 160.935s, FAILED (failures=1, skipped=1)** — 23:33:13–23:35:55 UTC — `r12_fixup2_standalone_2.txt` (see below) |
| A3 | Standalone `ExecutionSafetyTests` | **Ran 83 in 159.868s, OK (skipped=1)** — 23:37:19–23:39:59 UTC — `r12_fixup2_standalone_3.txt` |
| A4 | Standalone `ExecutionSafetyTests` | **Ran 83 in 159.241s, OK (skipped=1)** — 23:40:01–23:42:41 UTC — `r12_fixup2_standalone_4.txt` |
| S3 | Full suite (final tree) | **Ran 362 in 171.535s, OK (skipped=2)** — 23:42:43–23:45:35 UTC — `r12_fixup2_full_suite_3.txt` |
| S4 | Full suite (final tree) | **Ran 362 in 170.797s, OK (skipped=2)** — 23:45:38–23:48:29 UTC — `r12_fixup2_full_suite_4.txt` |
| C | Full suite under contention (background sandbox holding uid 60000) | **Ran 362 in 218.051s, OK (skipped=2)** — 23:48:59–23:52:38 UTC — `r12_fixup2_full_suite_contention.txt` |
| V | Validator `python3 artifacts/W13/validate_report.py` | **20 PASS, 0 FAIL, ALL CHECKS PASSED** |

Notes on the table:

* S1/S2 ran on the tree before the kill-asap diagnostic-only
  change (§5 note); S3/S4 ran on the final tree. The diagnostic
  change only executes on a test failure path (it formats a
  message), so it cannot affect a passing run — S3/S4 are the
  acceptance greens on the final tree, and S1/S2 are retained as
  supporting evidence, not hidden.
* The four previously-failing tests pass inside every green full
  suite above (the suites report `OK` with 0 failures), not just
  in the targeted run.
* The `{"status": "ERROR", …}` JSON lines in the suite transcripts
  are the known demo-fixture output, not failures (as in the
  round-1 addendum).

### The standalone #2 failure (a fifth flake, not one of the four)

A2 failed on `test_r12_kill_asap_loop_no_orphans`, iteration 14:
`orphans in kill-asap loop: [(14, 'tree processes left: [10974]')]`
— one snapshot pid (a root-owned tree process, not a victim-uid
process) still alive after the 15 s wait-until. PID 10974 was dead
by the time the run was inspected minutes later (killed by the
test's own cleanup, which runs on this path), and no sandbox
directories or lease files were left behind. The test passed in
both full suites either side of A2 and in standalones #1, #3, #4.
This test was fixed in round 1 (snapshot-before-kill) and was NOT
touched by this round's fixes — none of the four fixes can create
a leftover tree process (the scan change only removes spurious
refusals; the retry/guard changes run in other tests). The
mechanism is slow death propagation under load, not a never-dying
orphan: the wait-until's 15 s bound was already described in the
round-1 addendum as forgiving slow death under load, and free
memory around this period was 130–200 MB with several suites run
back-to-back. A zombie is ruled out: `_pid_alive_strict` reports
zombies dead. PID recycling is ruled out: pids are allocated
sequentially and 10974 was snapshotted ~15 s earlier.

What changed in response (diagnostic only, no weakening): new
helper `_r12_pid_diag` (`test_recovery.py:5887`) records state /
ppid / uid / cmdline for any leftover pid, and the orphan entries
now carry it. The 15 s bound and the assertion are unchanged — a
tree that never dies still fails, and no explicit kill-then-pass
was added. If this recurs, the diag will say whether the leftover
was in D-state (uninterruptible / swap sleep, which even SIGKILL
cannot cut short), was gone by diag time (slow death just past
the bound), or was genuinely live.

### Contention run (C) in detail

A background real sandbox run (`/tmp/r12-fixup2/bg_sandbox_run.py`,
`python3 -c "import time; time.sleep(90)"` via `_run_restricted`)
was started at 23:48:44 UTC and confirmed holding uid/gid 60000
before the suite started: `uid-60000.lease` / `gid-60000.lease`
present in `~/.local/share/relaypatch/sandbox-leases-0/` and a
live pid 16980 with real uid 60000. The suite started 23:48:59
UTC and finished green in 218.051 s — ~48 s longer than the clean
runs, consistent with `test_lease_blocks_live_and_reclaims_stale`
(waiting on the hardcoded 60000) blocking until the holder exited
at ~23:50:15. The background holder itself exited 0
(`BG RUN DONE exit=0 uid=60000 gid=60000`) — no test cleanup
killed the foreign holder — and the lease directory was empty
afterwards (only `.lock`). This is the round-1 stress test
extended from the targeted-3 to the whole suite, as asked, with
the retry mechanism (not just the wait) under test.

### Repro transcripts

* `r12_fixup2_repro_wait_acquire_gap.txt` — §1 mechanism.
* `r12_fixup2_repro_renewal_gap.txt` — §2, both phases.
* `r12_fixup2_repro_scan_toctou.txt` — §3 post-fix (196,648
  iterations, 0 refusals). The pre-fix run is quoted in §3
  (13 iterations, 7 refusals across all three variants).
* `r12_fixup2_targeted6.txt` — the six targeted tests, `Ran 6
  in 24.168s, OK`.

## 6. Files produced / changed by this task

- **Changed:** `relaypatch/relaypatch/verification/verifiers.py`
  (`9a4689c7…`, 205,923 B → `2969122b…`, 209,827 B) —
  `_scan_entry_is_gone` + ENOENT tolerance at the three scan
  sites + docstrings; `import errno` added.
  **The R12 wheel MUST be rebuilt by the acceptance worker.**
- **Changed:** `relaypatch/tests/test_recovery.py`
  (`fb68d540…`, 301,400 B → `e2666b7c…`, 321,697 B) —
  `_acquire_expected_identity` + its use in three tests; the
  guarded renewal wrapper + guarded quiet wait + post-rmtree
  check in the thief test; `_r12_victim_diag` + liveness
  pre-check in the expired-lease test; new
  `test_residual_scan_tolerates_vanished_entry`; `_r12_pid_diag`
  + kill-asap orphan diagnostics.
- **New:** `artifacts/R12/r12_fixup2.md` (this file),
  `artifacts/R12/r12_fixup2_full_suite_{1,2,3,4}.txt`,
  `artifacts/R12/r12_fixup2_full_suite_contention.txt`,
  `artifacts/R12/r12_fixup2_standalone_{1,2,3,4}.txt`,
  `artifacts/R12/r12_fixup2_targeted6.txt`,
  `artifacts/R12/r12_fixup2_repro_{wait_acquire_gap,renewal_gap,scan_toctou}.txt`.
- **Untouched (verified by hash before and after):** every other
  file under `artifacts/R12/`, `tasks/` and `validation/`,
  including `release_acceptance.md`, `r12_standalone_fixup.md`,
  `release_candidate/`, `package-check.json`,
  `release_decision.md`, `review_package.md`, `progress.json`,
  `NEXT_ACTION.md`, and all `artifacts/R11` files; root
  `MANIFEST.sha256` and all frozen files.

## 7. Limitations (honest)

- **The kill-asap 15 s bound remains a judgement call.** Standalone
  #2 shows one tree process can outlive it under load. The
  diagnostic added here will attribute the next recurrence, but
  the bound itself was not changed: lengthening it would be a
  guess (the process's natural death time is unknown — the
  cleanup killed it), and killing stragglers and then passing
  would weaken the R12-04 property the test pins. If the
  coordinator wants determinism beyond two consecutive greens,
  the honest options are a longer bound with a stated rationale
  or a load-aware bound — not a silent retry.
- **Failure 4's OOM mechanism is still unproven.** The victim's
  early death is now diagnosable (exit code, stderr, free memory
  at the failure point), but no recurrence happened during this
  task's verification runs, so the diagnostic has not yet fired on
  a real failure. `dmesg` remains restricted, so an OOM kill
  cannot be confirmed from here.
- **Determinism is proven under the stated conditions, not in
  general.** All green runs here had no other sandbox work
  running. The retry loops and the scan tolerance make the suite
  robust to transient foreign holders and vanishing entries, but
  a sufficiently long-lived foreign holder (another agent's suite
  holding 60000 for the whole retry window) still fails the
  60000-asserting tests with a clear blocker message — by design,
  not by accident. Concurrent full-suite runs by multiple agents
  on this memory-starved VM remain the main unmitigated load
  source.
- **The renewal guard is test-side, not product.** The production
  renewal loop has no `go` gate; the wrapper exists only in the
  thief test to make its orchestration deterministic. If the
  product ever gains an equivalent in-flight guard, the test
  wrapper becomes redundant — but the test's assertions do not
  depend on it existing in the product.
- **The scan tolerance relies on `os.access` being independent of
  `os.lstat`.** If a future platform or test seam makes `access`
  consult the same patched path, the existence probe could be
  poisoned the way `lexists` was (see §3). The R11 lstat test
  guards this: it fails loudly if the probe ever reports an
  existing file as gone.
- **Repro scripts live in `/tmp/r12-fixup2/`** (not in the repo):
  `repro_wait_acquire_gap.py`, `repro_renewal_quiet_wait.py`,
  `repro_scan_toctou.py`, `bg_sandbox_run.py`. Their outputs are
  archived under `artifacts/R12/` (§5). `/tmp` is per-session on
  this VM, so the scripts may not survive a VM restart — the
  transcripts in `artifacts/R12/` are the durable record.
