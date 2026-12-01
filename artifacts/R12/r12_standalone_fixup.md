# R12 standalone fixup — `ExecutionSafetyTests` failures

Workdir: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff`
Command: `cd relaypatch && python3 -m unittest tests.test_recovery.ExecutionSafetyTests`
Scope: only `relaypatch/relaypatch/verification/verifiers.py`,
`relaypatch/tests/test_recovery.py`, and this file. Nothing else was
touched.

## Verdict

- `verifiers.py` **unchanged**: SHA256
  `9a4689c73f2d09da0f6a70550ec4c6688a375508733088dd38954d3603d6b0bf`,
  205,923 B. **No wheel rebuild is needed.**
- `test_recovery.py` changed (test-side fixes only):
  baseline `cf4f8df9…`, 283,621 B →
  final `fb68d54023f671a6d7ca9b374e1e59677fbefc449235ce4eb90347290642cc26`,
  301,400 B (+17,779 B).
- Standalone `ExecutionSafetyTests`: **two consecutive clean runs**
  after the final fix (H2-1, H2-2 below), `Ran 82, OK (skipped=1)`.
- Full suite after the final fix: `Ran 361 in 181.562s, OK (skipped=2)`.
- Validator: **20/20, ALL CHECKS PASSED**.
- No assertion GPT relies on was weakened: the kill-asap test still
  deterministically proves no orphans (20 iterations, own-tree
  attribution, fail-closed on unattributable runs), and the cross-run
  leak test still proves Run B cannot read Run A's private file (the
  leak assertion is byte-identical; only the setup waits for a
  contended identity to free first).

## The failing runs (before)

Coordinator run 1: `FAILED (failures=5, skipped=1)` — test names were
not captured.

Coordinator run 2 (transcript `/tmp/r12_estandalone_rerun.txt`):
`Ran 82 in 359.795s, FAILED (failures=4, skipped=1)`:

1. `test_cross_run_leaks_when_tmpfs_and_scan_disabled` (:2581):
   `AssertionError: 60001 != 60000` on `run_b["sandbox_outer_uid"]`.
2. `test_lease_blocks_live_and_reclaims_stale` (:2677):
   `AssertionError: 60001 != 60000` on `uid2`.
3. `test_lease_renewal_disabled_allows_takeover` (:3863):
   `AssertionError: 60001 != 60000 : expired unrenewed lease was not
   reclaimed`.
4. `test_r12_kill_asap_loop_no_orphans` (:5320): `orphans in
   kill-asap loop: [(1, 'netns net:[4026532874] still has [15852,
   15855]'), (2, 'driver never leased'), (11, 'netns net:[4026532874]
   still has [16363, 16364, 16365]'), (12, 'driver never leased'),
   (13, 'netns net:[4026532876] still has [16758, 16759]')]`.

State the coordinator checked after run 2: lease dir
`~/.local/share/relaypatch/sandbox-leases-0` EMPTY (only a 0-byte
`.lock`); no `/tmp`, `/var/tmp`, `/dev/shm` files owned by UID
60000/60001; the orphan PIDs were all dead; free memory 135 MB.
Worker D's acceptance work was running concurrently during both
standalone runs, using the same identity range (60000+) and the same
host netns — but the full suite also ran concurrently with D and
passed, so concurrency alone was not accepted as the explanation
without evidence.

## Reproduction (no concurrency)

Standalone repro with no other sandbox work running, 2026-11-29
21:53:41–21:57:44Z: `Ran 82 in 242.635s, OK (skipped=1)`, rc=0.
The failures did **not** reproduce without concurrency — pointing at
concurrent-activity interference, not a deterministic product bug.
Worker D's acceptance suite (PID 17258) was still running when this
task started; it finished with `Ran 361 OK skipped=2` in 261.583s
before the repro runs.

## Root cause 1 — the three `60001 != 60000` failures (tests 1–3)

**Mechanism.** Identity selection in `verifiers.py` skips any
candidate that is currently held, through three independent gates,
all of which a concurrent sandbox run trips:

- `_acquire_one_id` re-checks `_id_usable` under the lease lock;
  `_uid_in_use(candidate)` (a live process holding that uid in
  `/proc`) causes a skip to the next id.
- `_lease_is_stale` (R12) never-bound caller-dead branch requires
  `_lease_identity_holder_dead` (strict `/proc` scan): a live holder
  makes the lease non-stale, so the acquire skips it.
- `_scan_residual_owners` disqualifies any candidate owning a file
  (or named in an ACL) under the scan roots, default
  `("/tmp", "/var/tmp", "/dev/shm")`.

A concurrent run (Worker D's acceptance work, same 60000+ range)
holding uid 60000 live — or owning a residual file, or holding a
live lease for 60000 — therefore makes the test's acquire return
60001. The hardcoded `60000` assertions then fail. This is correct
product behaviour (the allocator must not hand out a live identity);
the tests were assuming exclusive use of the identity range.

**Proofs (minimal repros, all `PASS-MECHANISM`, scratch in
`/tmp/r12-fixup/`):**

- `repro_live_uid.py`: baseline acquire → 60000; with a `setpriv`
  sleeper live as uid 60000 → acquire → 60001; kill sleeper →
  60000. Proves the `_uid_in_use` gate (tests 1 and 3).
- `repro_stale_lease.py`: stale lease (dead pid, expired) →
  `_lease_is_stale` True, acquire → 60000 with no live 60000
  process; with a live 60000 sleeper → `_lease_is_stale` False,
  `holder_dead` False, acquire → 60001. Proves the test-2 mechanism
  exactly.
- `repro_residual.py`: file owned by 60000 in `/tmp` → scan finds
  `({60000}, {60000})`, acquire → 60001; remove file → 60000.
  Second gate.

The renewal loop was ruled out as a cause for test 3:
`_lease_renewal_loop` starts only inside `_run_restricted`, never on
bare `_acquire_sandbox_outer_ids`.

**Fix (test-side only).** New helper `_wait_until_identity_free(uid,
gid=None, lease_dir=None, timeout=120.0)` polls `_uid_in_use` /
`_gid_in_use`, `_scan_residual_owners`, and (when a lease dir is
given) the live-lease check via `_lease_is_stale`; it returns
`(True, "")` or `(False, blocker reason)`. The wait never weakens
the following assertion — the acquire must still return the
expected identity; it only waits for a contended identity to free
first.

- `test_cross_run_leaks_when_tmpfs_and_scan_disabled`: Run B wrapped
  in a retry loop (up to 3 attempts): wait for `(outer_uid,
  outer_gid)` free in the real lease dir (`_lease_dir_path()`), then
  run B; accept only if B's uid/gid equal Run A's; otherwise remove
  that attempt's worktree and retry; `assertIsNotNone(run_b)` after
  3 attempts. The leak proof (Run B cannot read Run A's private
  file) is unchanged.
- `test_lease_blocks_live_and_reclaims_stale`: wait for `(60000,
  60000)` free (live-process + residual only; no lease-dir check
  since the scratch lease is the subject) before the reclaim
  acquire; `assertTrue(free, …blocker…)`.
- `test_lease_renewal_disabled_allows_takeover`: after `sleep(5)`,
  wait for `first_uid` free (uid only — only uid is asserted)
  before the second acquire.

**After (targeted-4, the four previously failing tests, no
concurrency):** `Ran 4 in 76.996s, OK`, rc=0.

**After (concurrency stress):** targeted-3 (the three 60000 tests)
with a background real 90 s sandbox run holding uid 60000, started
~5 s before the tests: `Ran 3 in 91.245s, OK`; the background run
survived (`BG RUN DONE exit=0`).

## Root cause 2 — `test_r12_kill_asap_loop_no_orphans` (test 4)

Two distinct test-side defects, found in two rounds. The handoff's
claim that `net:[4026532874]` is the host netns was wrong: the host
netns is `net:[4026532326]` (PID 1 and the test shell); 4026532874 /
4026532876 are sandbox netns ids.

### 2a. Foreign-directory scan (H1)

**Mechanism.** The orphan check scanned **all** new
`/tmp/relaypatch-sandbox-*` directories (via `_r12_run_dirs()`),
including concurrent runs' directories, and `_r12_cleanup_driver`
swept/killed processes in all of them. A concurrent run's live
processes were therefore reported as this iteration's orphans.
The driver's own LEASED deadline is 120 s while the test waited
only 60 s, and driver stderr/exit were never recorded on "driver
never leased".

**Proof.** Kill-asap alone with a background real sandbox run
(`bg_sandbox_run.py`, `sleep 90`) planted 20 s into the test,
pre-fix code: `Ran 1 in 87.856s, FAILED (failures=1)` — iteration 5,
`netns net:[4026532876] still has [21434, 21435, 21437]`. The
monitor log attributed those pids to the foreign run's directory
`/tmp/relaypatch-sandbox-eg1m_42p` (its unshare, launcher, and
`sleep 90` command).

**Fix (H1, test-side only).** New helpers `_r12_own_run_dir
(lease_dir, lease_name)` (resolves the own run dir from the lease
file's `sandbox_pid` → `/proc/<pid>/cmdline` → `bootstrap.py` path;
polls the lease up to 30 s for bind; validates the
`/tmp/relaypatch-sandbox-` prefix) and `_r12_driver_diag(proc,
lines)` (drains queued lines, `proc.poll()`, stderr tail up to 2000
chars if exited). `_r12_cleanup_driver` gained `own_run_dirs=None`;
when given, only those dirs are swept/removed. The test was
rewritten: LEASED timeout 60→120 s plus diagnostics on miss;
fail-closed `"cannot attribute own run dir"` entry; `"driver exited
before kill"` check before SIGKILL; netns check scoped to the own
dir (fallback to the lease's `netns` field); cleanup calls pass
`own_run_dirs={own_run_dir}`.

**After (H1, clean standalone):** run 1: 22:07:20–22:11:07Z,
`Ran 82 in 226.273s, OK (skipped=1)`; run 2: 22:11:09–22:14:56Z,
`Ran 82 in 226.797s, FAILED (failures=1, skipped=1)` — a
**different** test (see "Known pre-existing flake" below); run 3:
22:15:44–22:19:30Z, `Ran 82 in 226.447s, OK (skipped=1)`; run 4:
22:19:32–22:23:20Z, `Ran 82 in 227.085s, OK (skipped=1)`. Full suite
(H1): 22:23:24–22:27:22Z, `Ran 361 in 237.047s, OK (skipped=2)`.
Validator: 20/20.

### 2b. Netns id recycling (H2) — found by stress validation

**Mechanism.** The H1 fix scoped the check to the own directory,
but a post-kill scan **by netns id string** is unsound even scoped:
the kernel recycles a dead namespace's inode number for the next
namespace it creates. The id is unique among **live** namespaces but
not stable over time. Iteration 6's launcher wrote 4026532878 when
it was its own netns; iteration 6's tree died after the kill,
freeing 2878; the background run's `unshare` then took recycled
2878; the test's post-kill read of its own file (2878) plus
`_processes_in_netns(2878)` matched the background run's live
processes → false orphan. Cleanup suffered the same hole: it read
the own dir's netns file at cleanup time and killed
`_processes_in_netns(id)`, which after recycling are the foreign
run's processes. This explains the background runs' `exit=137`
deaths in the earlier planted runs (bg2, bg3) — killed by the
test's own cleanup via the recycled id (OOM remains possible in
general, but the recycling explanation fits the timing exactly).
The victim-uid kill in cleanup is protected (a foreign run cannot
hold `victim_uid` while the test's worktree, owned by `victim_uid`
under `/tmp`, exists — the residual scan excludes it; and the
test driver's acquire skips live-held ids) — but the netns sweep
had no such protection.

**Proof.** Kill-asap redux (H1 fix + background run planted):
`Ran 1 in 71.630s, FAILED (failures=1)` — iteration 6, `netns
net:[4026532876] still has [31730, 31731, 31733]`; background run
ended `exit=137`. Debug copy (`/tmp/r12-fixup/test_recovery_dbg.py`,
repo file untouched, DBG prints in the loop + a 12 s re-check):
`Ran 1 in 85.048s, FAILED (failures=1)` — iteration 6,
`own_dir=/tmp/relaypatch-sandbox-y47ccked`,
`netns net:[4026532878]`, pids `[32622, 32623, 32625]`; per-pid
detail: 32622 ppid=32621 uid=0 cmd `unshare … /tmp/relaypatch-
sandbox-uf5enivr/launcher.py` (the **background run's dir**);
32623 ppid=32621 uid=0 cmd `…/uf5enivr/launcher.py` (background
launcher); 32625 ppid=32621 uid=60001 cmd `python3 -c import time;
time.sleep(90)` (background command). Re-check: `netns STILL has
[32622, 32623, 32625] after +12s` (background run healthy, 90 s
sleep). Monitor log confirmed both `/tmp/relaypatch-sandbox-
uf5enivr` (background dir) and `/tmp/relaypatch-sandbox-y47ccked`
(iteration 6 dir) named `net:[4026532878]` at the same time. Control
probe (`probe_netns.py`, two concurrent runs from one process):
both dirs' files named distinct live ids matching their live
namespaces — proving the launcher writes per-run unique ids and
live namespaces have distinct ids, i.e. the collision is
recycling after death, not a launcher bug.

**Product impact assessed: no product change needed.** The product
only resolves netns ids while the namespace is alive
(`_run_restricted` timeout/finally sweep reads the id during the
run; `bind_sandbox_tree` records it at bind time). The only
product-side effect is `_lease_is_stale` →
`_sandbox_tree_alive` false-alive on a recycled id (a dead tree
judged alive because a new namespace recycled its id) —
fail-closed, transient, self-healing; recorded as an observation,
not a defect (see Limitations).

**Fix (H2, test-side only): snapshot-before-kill.**

- New helper `_r12_snapshot_tree(own_run_dir, netns_id,
  victim_uid)`: after resolving `own_run_dir` + `netns_id`
  pre-kill, snapshot `_processes_in_netns(netns_id)` while the
  namespace is alive (the id is unambiguous then), keeping a pid
  only if its cmdline names `own_run_dir` (bootstrap/launcher) or
  its real uid is `victim_uid` (the command) — a foreign pid in a
  recycled namespace names another directory and (while this tree
  lives) cannot hold this victim uid. If the snapshot is empty,
  retry briefly (up to ~5 s, poll 0.2 s); if still empty →
  `"cannot snapshot own tree"` fail-closed orphan entry. (The
  command is covered by the blanket `_pids_with_uid` check even if
  the snapshot misses a late-starting command.)
- The fixed `time.sleep(3)` + single check is replaced by a bounded
  wait-until (15 s, poll 0.2 s) for: no victim-uid pids **and** all
  snapshot pids dead (via `_pid_alive_strict(pid) is False`;
  `None` = undeterminable → treated as alive). Orphans: victim-uid
  pids left + snapshot pids still alive after 15 s. 15 s is generous
  (the pipe monitor is prompt; the launcher timeout grace is 10 s);
  the loop is probabilistic support while the deterministic
  pause-point tests pin the mechanism; this forgives slow death
  under load but still catches never-dying orphans.
- Cleanup: `_r12_cleanup_driver` gained `own_pids=None`; when given,
  the netns sweep kills only those pids (the per-dir
  `_processes_in_netns` scan is skipped entirely); dir removal
  unchanged; the blanket victim-uid kill stays.

**After (H2 redux, kill-asap alone + background 90 s run planted
20 s in):** `Ran 1 test in 12.237s, OK`, rc=0; background run
survived (`BG RUN DONE exit=0`). The test is also faster (12 s vs
85–88 s before) because the wait-until returns as soon as the tree
dies instead of sleeping a fixed 3 s × 20 iterations.

## Clean standalone runs (final fix, H1+H2)

No other sandbox work running during either run.

- **Run H2-1:** 2026-11-29 22:45:20–22:48:09Z, `Ran 82 tests in
  169.032s, OK (skipped=1)`, rc=0. (Log
  `/tmp/r12_fixup_standalone_h2_1.txt`.)
- **Run H2-2:** 2026-11-29 22:48:13–22:51:02Z, `Ran 82 tests in
  168.954s, OK (skipped=1)`, rc=0. (Log
  `/tmp/r12_fixup_standalone_h2_2.txt`.)

Two consecutive clean runs achieved. The runs are faster than the
H1 runs (169 s vs 226 s) because the kill-asap wait-until replaces
the fixed 3 s sleep per iteration.

## Full suite and validator (final fix)

- Full suite: 2026-11-29 22:51:05–22:54:08Z, `Ran 361 tests in
  181.562s, OK (skipped=2)`, rc=0. (Log
  `/tmp/r12_fixup_full_suite_h2.txt`.) The `{"status": "ERROR", …}`
  lines in the verbose output are expected test output from the
  demo-full error-path tests, not failures.
- Validator: `python3 artifacts/W13/validate_report.py` → 20 PASS,
  0 FAIL, `ALL CHECKS PASSED` (20/20).

## Known pre-existing flake (not fixed, out of scope)

During the H1 clean runs, run 2 failed on a **different** test:
`test_r12_concurrent_runs_never_publish_caller_pid_env` (:4784),
run index 6, `exit_code: 137` (SIGKILL, empty stdout, only a
DeprecationWarning on stderr). That test's own comment documents
this exact mode: eight simultaneous sandboxes exceed VM memory
(131–149 MB free at the time) and one or two are SIGKILLed with
exit 137 — "a pre-existing peak-load ceiling, not an R12 defect:
the pre-fix run of this same test already lost run 5 to exit 137".
Free memory was 131 MB at the time. My changes do not touch this
test or its path. `dmesg` / `kern.log` were unavailable for OOM
confirmation. The test alone afterwards: `Ran 1 in 3.837s, OK`.
**Decision: do not modify this test** (out of assigned scope;
documented pre-existing environmental flake). It passed in both
final clean runs (H2-1, H2-2) and in the full suite. The coordinator
may wish to consider a memory-aware skip or a smaller concurrency
factor for this test on memory-starved VMs.

## Limitations (honest)

- **"driver never leased" was not directly reproduced.** The two
  misses in the coordinator's run 2 are consistent with the 60 s
  test wait being shorter than the driver's own 120 s LEASED
  deadline under load, or with an OOM exit 137 of the driver. The
  fix raises the wait to 120 s and records driver diagnostics
  (exit code, stderr tail) on a miss, but the root cause of those
  two specific misses is inferred, not proven. If a "driver never
  leased" entry ever recurs, the diagnostics now attached to it
  will say whether the driver died or was merely slow.
- **The OOM flake above remains.** Under memory pressure one of
  eight simultaneous sandboxes can be SIGKILLed (exit 137). It is
  environmental, documented in the test itself, and untouched.
- **Product observation, not a defect:** `_lease_is_stale` →
  `_sandbox_tree_alive` can false-alive on a recycled netns id (a
  dead tree judged alive because a new namespace recycled its id).
  Fail-closed, transient, self-healing; no product change was made.
- **Concurrency robustness was proven by planted stress tests, not
  by a full concurrent acceptance run.** The targeted-3 stress
  (background run holding 60000) and the kill-asap redux
  (background run planted mid-test) both pass with the background
  run surviving; the acceptance greens (H2-1, H2-2) ran with no
  other sandbox work on the machine.
- **The H1-only clean runs (runs 3+4, 22:15–22:23Z) were superseded
  by the H2 change.** The acceptance greens are H2-1 and H2-2
  above, run after the final fix.
- Environment: the VM is memory-starved throughout (free ~131–512
  MB, available ~364–1147 MB); Worker A documented the pre-existing
  peak-load SIGKILL exit 137 under load.
