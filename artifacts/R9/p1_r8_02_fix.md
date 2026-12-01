# P1-R8-02 fix — R9, Worker B

P1-R8-02 STATUS: FIXED (pending R9 review)

- **Defect (GPT R8 verdict, `artifacts/R2/gpt_r8_verdict.md` §一.3):**
  `_downgrade_outer_uid()` returned the invoking uid + 1. On a
  true-root host the invoking uid is 0, so the downgrade identity
  was uid 1 = daemon, a real host account — not a dedicated sandbox
  identity. GPT's repro (production `_run_restricted` path): a
  `/tmp` file owned by UID 1, mode 0600, was read (`UID 1000`,
  `CANARY UID1_PRIVATE_CANARY`) and rewritten (`ORIGINAL` →
  `MODIFIED_BY_SANDBOX`) from inside the sandbox. Separately, the
  bootstrap wrote setgroups `deny` but never cleared the inherited
  supplementary groups: with the calling process carrying
  supplementary GID 1, the sandbox process reported supplementary
  groups `[1000]` and read a root:gid1, 0640 file. The R8 claim in
  `p1_r7_01_fix.md` §12 and `release_decision.md` that a command
  outside the worktree can only read world-readable files was
  refuted by these measurements.
- **Fix:** the outer uid/gid are now a dedicated sandbox identity
  selected at run time — the calling user's configured subordinate
  range (`/etc/subuid`, `/etc/subgid`) first, else the first
  verified-free id in the documented reserved range 60000–61183 —
  checked against the name database, `/etc/passwd` and `/etc/group`,
  and live processes, checked for mappability in this process's
  namespace, and re-checked by the bootstrap immediately before the
  map is written. No safe identity means the run is refused
  (RelayError, `isolation_violation`), never a fallback to another
  uid. Supplementary groups are cleared by the bootstrap child
  before it creates the user namespace (the only point at which the
  clear can happen), and the launcher re-checks that Groups is empty
  before exec; the primary gid after the downgrade is still the
  downgrade gid.
- **Evidence files:** `relaypatch/relaypatch/verification/verifiers.py`,
  `relaypatch/tests/test_recovery.py`,
  `artifacts/W14/release_decision.md` (R9 section + dated W11
  corrections), this file. Full-suite result: **307 tests OK
  (skipped=2)**, `ExecutionSafetyTests` **28/28 (skipped=1, see §7)**;
  W13 validator **20/20**.
- **Scope note:** this round fixes P1-R8-02 only. P1-R8-01 (the
  `no_new_privs` fix) is Worker A's; its tests use the module
  constant `_DOWNGRADE_UID` at run time and were re-run unchanged
  here (§7). The inner downgrade uid (1000) is unchanged; only the
  outer identity it maps to, and the supplementary groups, changed.

## §1 Reproduction — GPT's two findings, on unmodified A code

Both repros use the production `_run_restricted` path (a
`PatchVerifier` run with a probe command, driver
`~/workspace/r9-scratch/workerB/run_repro.py`, modes `a` and `b`),
on the A handoff files (verifiers.py SHA256
`08b3f9ac2473874db70ee3e3b55308c52b90f3a62935690ec507fb1c2e05a424`,
88,006 B; test_recovery.py SHA256
`2b7b34eddbaa6726fc572c81af148256c81da4a6956b29d3bb85b015a98647da`,
92,203 B). The canary files live under `/tmp` (not covered by the
mount cover) and are created by the driver with the stated owner,
group and mode before each run.

### (a) 0600 private files — pre-fix (`repro_a_prefix.log`, verbatim)

```
CALLER uid=0 gid=0 groups=[]
LEGACY_CONFLICT_UID (getuid()+1) = 1
OTHER_REAL_UID (first uid>=100 in /etc/passwd) = 100
CANARY /tmp/r9b-canary-legacy-15337 uid=1 gid=1 mode=600 content='UID1_PRIVATE_CANARY\nORIGINAL\n'
CANARY /tmp/r9b-canary-other-15337 uid=100 gid=100 mode=600 content='OTHER_UID_PRIVATE_CANARY\nORIGINAL\n'
=== run record ===
exit_code: 0 timed_out: False
sandbox_tier: full filesystem: {'mode': 'mount_cover', ...}
--- stdout ---
UID 1000
GID 1000
GROUPS ['Groups:']
UIDMAP 0 0 1 | 1000 1 1
GIDMAP 0 0 1 | 1000 1 1
LEGACY_READ OK content='UID1_PRIVATE_CANARY\nORIGINAL\n'
LEGACY_WRITE OK wrote
OTHER_READ DENIED PermissionError errno=13
OTHER_WRITE DENIED PermissionError errno=13
--- stderr ---
=== end ===
AFTER /tmp/r9b-canary-legacy-15337 uid=1 gid=1 mode=600 content='MODIFIED_BY_SANDBOX'
AFTER /tmp/r9b-canary-other-15337 uid=100 gid=100 mode=600 content='OTHER_UID_PRIVATE_CANARY\nORIGINAL\n'
```

This is GPT's finding, reproduced exactly: the legacy-uid (uid 1)
0600 canary is read **and** rewritten from inside the sandbox
(`ORIGINAL` → `MODIFIED_BY_SANDBOX`, still uid 1, still 0600),
while the other-uid (uid 100) canary is denied — the leak is
precisely the identity collision, not a general `/tmp` exposure.

### (b) Supplementary groups — pre-fix (`repro_b_prefix.log`, verbatim)

```
CALLER uid=0 gid=0 groups=[]
SUPPLEMENTARY_GID (getgid()+1) = 1
CALLER groups after setgroups: [1]
CANARY /tmp/r9b-canary-group-15353 uid=0 gid=1 mode=640 content='GROUP_CANARY\n'
--- stdout ---
UID 1000
GID 1000
GROUPS ['Groups:\t1000']
UIDMAP 0 0 1 | 1000 1 1
GIDMAP 0 0 1 | 1000 1 1
GROUP_READ OK content='GROUP_CANARY\n'
GROUP_WRITE DENIED PermissionError errno=13
--- stderr ---
=== end ===
AFTER /tmp/r9b-canary-group-15353 uid=0 gid=1 mode=640 content='GROUP_CANARY\n'
```

The sandbox process reports supplementary groups `[1000]` (the
inner mapping of the inherited outer gid 1) and reads the
root:gid1, 0640 file. The write denial is the file mode (0640 has
no group-write bit), not a protection — GPT likewise claimed only
the read.

### Post-fix runs of the same driver (verbatim, `repro_a_postfix.log` / `repro_b_postfix.log`)

```
UIDMAP 0 0 1 | 1000 60000 1
GIDMAP 0 0 1 | 1000 60000 1
LEGACY_READ DENIED PermissionError errno=13
LEGACY_WRITE DENIED PermissionError errno=13
OTHER_READ DENIED PermissionError errno=13
OTHER_WRITE DENIED PermissionError errno=13
AFTER /tmp/r9b-canary-legacy-15807 uid=1 gid=1 mode=600 content='UID1_PRIVATE_CANARY\nORIGINAL\n'
AFTER /tmp/r9b-canary-other-15807 uid=100 gid=100 mode=600 content='OTHER_UID_PRIVATE_CANARY\nORIGINAL\n'
```

```
GROUPS ['Groups:']
UIDMAP 0 0 1 | 1000 60000 1
GROUP_READ DENIED PermissionError errno=13
GROUP_WRITE DENIED PermissionError errno=13
AFTER /tmp/r9b-canary-group-15819 uid=0 gid=1 mode=640 content='GROUP_CANARY\n'
```

The uid_map's second line is now `1000 60000 1`, Groups is empty
even with the caller carrying gid 1, and every canary is denied
and byte-identical afterwards.

## §2 Host baseline (measured 2026-11-29, this VM)

```
id: uid=0(root) gid=0(root) groups= (empty)
/proc/self/uid_map: 0 131072 65536
/proc/self/gid_map: 0 131072 65536
/etc/subuid: 0 bytes (empty)
/etc/subgid: 0 bytes (empty)
/etc/passwd uids: 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 13, 33, 34, 38, 39,
  42, 100, 101, 102, 998, 65534 (no uid in 60000-61183)
/etc/group gids: 0-60 (sparse), 100-103, 994-999, 65534
  (no gid in 60000-61183)
/etc/login.defs: UID_MIN 1000, UID_MAX 60000, GID_MIN 1000, GID_MAX 60000,
  SUB_UID_MIN 100000, SUB_UID_MAX 600100000 (same for gid)
python: 3.12.3; unshare, cc, strace present
```

This VM's "root" is kuid 131072 in the initial user namespace, not
true root (kuid 0) — see §12 for what that does and does not change
about the repro. The legacy conflict identity on this host is still
a real account (uid 1 = daemon, gid 1 = daemon, both in
`/etc/passwd` / `/etc/group`), so the collision shape is the same
as on GPT's host; only the invoking uid differs (0 here as a mapped
id, 0 as kuid 0 there).

## §3 Identity selection — subordinate first, reserved range scanned

`_select_sandbox_outer_ids()` (in `verifiers.py`) returns
`(outer_uid, outer_gid, uid_source, gid_source)`; the uid and gid
are selected independently by `_select_one_id(kind)`. On this host
it returns `(60000, 60000, 'reserved:60000', 'reserved:60000')`
(verified live, §10).

### 3.1 Order

1. **Subordinate range.** The calling user's first entry in
   `/etc/subuid` (`/etc/subgid` for the gid), parsed as
   `name:start:count` by `_read_subordinate_start`. Only the start
   is used — one id is enough for the sandbox identity. A missing
   or unparsable file means "no configured range", not an error.
2. **Reserved range.** The first id in `_RESERVED_UID_RANGE` /
   `_RESERVED_GID_RANGE` = `(60000, 61183)` that passes every check
   in §3.3.
3. **Nothing passes → RelayError** (`isolation_violation`): the run
   is refused. There is no third fallback and no return to any
   other uid.

### 3.2 Why 60000–61183 (the documented basis)

- Lower bound 60000 = this host's `login.defs` UID_MAX / GID_MAX:
  `useradd` never allocates a regular user at or above it by
  default (UID_MIN 1000, UID_MAX 60000).
- Upper bound 61183 = one below systemd's dynamic-user range
  (61184–65519), so no dynamically allocated service user can fall
  in it either.
- The range stays clear of 65534 (`nobody`) and 65535 (the kernel
  overflow id, never a real identity); candidates 0, 65534, 65535
  are also explicitly rejected by the selector.
- The range alone is **not** the guarantee — it is a convention,
  not a kernel reservation. The guarantee is the run-time
  verification in §3.3 plus the bootstrap re-check in §3.4. A host
  whose `login.defs` allocates regular users above 60000 would
  still be caught by the in-use checks (such an account is in the
  name database), and if the whole range were occupied the run
  would fail closed instead of colliding.

### 3.3 Per-candidate checks (all must pass)

- Not 0, 65534 or 65535; not the invoking uid/gid.
- **Not in use** (`_uid_in_use` / `_gid_in_use`), three
  independent layers, any hit rejects: the name database
  (`pwd.getpwuid` / `grp.getgrgid`, which covers NSS sources beyond
  `/etc/passwd`), the `/etc/passwd` / `/etc/group` file itself, and
  live processes (`_live_ids_in_proc`: every `Uid`/`Gid` field and
  the `Groups` line of every `/proc/<pid>/status` — a uid held by
  a running process but known to no name database, e.g. a dynamic
  service user, still counts as in use). Measured: uid 1 and gid 1
  report in use; 60000 reports free.
- **Mappable** (`_mappable_ranges` from `/proc/self/uid_map` or
  `gid_map`): the candidate must lie in an inner range this
  process may map. On this VM only 0..65535 are mappable, so a
  subordinate start of 100000 is correctly skipped here, while on
  a true-root host (whose map covers the whole range) it is
  accepted. An unreadable map means "unprovable" and fails closed.
  The map write itself is the final proof: an unmappable outer id
  fails with EPERM in the bootstrap (§4, measured: outer 100000
  fails, outer 60000 succeeds).

### 3.4 Re-check before the map is written

The bootstrap parent re-validates the outer ids immediately before
writing the maps (its own `_id_in_file` scan of `/etc/passwd` and
`/etc/group`, plus the 0/65534/65535 and invoking-id exclusions):
an account created between the host-side selection and the map
write still refuses the run (exit 125, setup-failed marker). The
residual window between that check and the map write is two
adjacent syscalls in the bootstrap parent; see §12. The outer ids
travel to the bootstrap through
`RELAYPATCH_DOWNGRADE_OUTER_UID` / `RELAYPATCH_DOWNGRADE_OUTER_GID`
(set by `_run_restricted` and by the probe); a missing value is a
setup failure (exit 125), never a fallback. The same selected pair
is used for the worktree handover, the bootstrap map and the
launcher environment, so one run never mixes two identities.

## §4 Supplementary groups — the clearing point and why it is the only one

### 4.1 The order trap (measured, `order_probe.log`)

The task statement warned that the clear must happen before the
child writes "R", because the parent writes setgroups `deny`
before the maps. The prototype
(`~/workspace/r9-scratch/workerB/order_probe.py`, a bootstrap-shaped
fork/unshare handshake) measured all three candidate points:

```
CHILD clear-before-unshare {'clear_before': 'OK', 'groups_inside': ['Groups:'], 'uid': 0}
CHILD clear-after-unshare {'clear_after': 'FAIL [Errno 1] Operation not permitted', 'groups_inside': ['Groups:'], 'uid': 0}
CHILD deny-then-setgroups {'clear_after_deny': 'FAIL PermissionError errno=1', 'groups_inside': ['Groups:'], 'uid': 0}
CHILD map-100000 {'clear_before': 'OK', 'groups_inside': ['Groups:'], 'uid': 65534}
clear-before-unshare   outer=60000   map_ok=True  child_exit=0
clear-after-unshare    outer=60000   map_ok=True  child_exit=0
deny-then-setgroups    outer=60000   map_ok=True  child_exit=0
map-100000             outer=100000  map_ok=False PermissionError errno=1 child_exit=0
map-100000 expected FAIL, got map_ok=False
ALL_EXPECTATIONS_HOLD
```

- **Before unshare: works.** `os.setgroups([])` in the forked
  child, immediately after fork, succeeds and the groups are empty
  inside.
- **After unshare (before "R"): FAILS EPERM.** This is stronger
  than the task's warning (which allowed it as an alternative): on
  this host a clear after `unshare(CLONE_NEWUSER)` — even before
  any map is written and before `deny` — fails with EPERM, so it
  is not a viable second point here.
- **After `deny`: FAILS EPERM** (`errno=1`), as the task stated —
  and the launcher child is far past this point, so no clear there
  can ever work.
- **Mappability:** outer 60000 maps fine; outer 100000 fails EPERM
  (outside this process's `uid_map` range 0..65535).

The refined probe (`order_probe2.py`, caller carrying
supplementary gid 1 before forking) makes the consequence
observable:

```
CALLER groups after setgroups([1]): [1]
CHILD clear-before-unshare {'clear_before': 'OK', 'groups_inside': ['Groups:']}
CHILD clear-after-unshare {'clear_after': 'FAIL PermissionError errno=1', 'groups_inside': ['Groups:\t65534']}
```

With the clear before unshare, Groups inside is empty. Without
it, the inherited gid survives — displayed as `65534` only because
it is unmapped in the new namespace (the map's second line is now
`1000 60000 1`, not `1000 1 1`).

### 4.2 A display subtlety that matters (do not misread it)

In the refined probe, and in the groups mutation (§8), the
inherited gid shows as `65534` (the overflow id) — and the file
is **still readable**. The kernel compares kernel gids, not the
displayed number: the file's gid and the process's supplementary
gid are the same kuid, so group permission is granted even though
both display as 65534. Two consequences: (i) merely changing the
map (without clearing groups) does **not** fix the group leak —
the clear is the fix, the map change alone is insufficient for
this half; (ii) a test that only asserts "Groups shows no 1000"
would pass vacuously here — the regression tests assert the Groups
line is literally empty (§6).

### 4.3 The implemented clearing (two enforcement points)

1. **Bootstrap child** (`_BOOTSTRAP_SOURCE`): immediately after
   fork, before `unshare`, it reads its inherited groups; when
   there are none there is nothing to clear and no call is made.
   Otherwise it calls `os.setgroups([])`; if that fails it tries
   once more after `unshare` (the attempt is kept as a
   best-effort fallback for hosts where the post-unshare call
   works, even though it fails on this host); if groups still
   remain it prints `relaypatch-sandbox-setup-failed: cannot clear
   supplementary groups` and exits 125 without exec'ing anything.
2. **Launcher child** (`_LAUNCHER_SOURCE`): after the
   setgid/setuid downgrade and before exec, when
   `$RELAYPATCH_DOWNGRADE_UID` is set (full tier only — the
   degraded tier never clears groups and is refused before
   execution anyway), it reads `/proc/self/status` and refuses the
   run (exit 125) unless the Groups line is present and empty. A
   future regression that re-introduces groups therefore fails
   closed instead of running with them.
3. **Probe** (`_SANDBOX_PROBE_CODE` now prints `GROUPS` and
   `_probe_sandbox_prefix` requires `GROUPS []` for the full tier):
   a host that cannot establish the group invariant does not even
   count as a full tier.

The primary gid is untouched by all of this: the launcher still
does `setgid(_DOWNGRADE_UID)` / `setuid(_DOWNGRADE_UID)`, so the
command's primary gid remains the downgrade gid (1000 inside,
60000 outside); only the supplementary list is emptied. The new
test (c) asserts both halves (§6).

## §5 Code changes (`verifiers.py`)

All changes are in `relaypatch/relaypatch/verification/verifiers.py`
(the stale `relaypatch/build/lib/...` copy was left alone, per R7
precedent). Summary:

- **New constants:** `_SUBUID_PATH` / `_SUBGID_PATH` (`/etc/subuid`,
  `/etc/subgid` — test seams), `_RESERVED_UID_RANGE` /
  `_RESERVED_GID_RANGE` = `(60000, 61183)` (test seams; §3.2
  documents the basis in the comment).
- **New selector:** `_read_subordinate_start`,
  `_mappable_ranges`, `_is_mappable`, `_live_ids_in_proc`,
  `_uid_in_use`, `_gid_in_use`, `_select_one_id`,
  `_select_sandbox_outer_ids` (§3). `_downgrade_outer_uid()` is
  removed — it was only used by `_prepare_worktree_for_downgrade`
  and no test referenced it (verified: `grep -rn
  _downgrade_outer_uid relaypatch/` returns nothing after the
  change).
- **`_prepare_worktree_for_downgrade(cwd, outer_uid=None)`:** chowns
  the worktree to the dedicated outer uid (selected here when not
  passed in); docstring corrected.
- **`_BOOTSTRAP_SOURCE`:** child clears supplementary groups
  before `unshare` (§4.3.1); parent reads
  `RELAYPATCH_DOWNGRADE_OUTER_UID` / `..._GID`, re-validates them
  against `/etc/passwd` and `/etc/group` immediately before the
  maps, and writes `uid_map "0 <uid> 1\n1000 <outer_uid> 1"` and
  `gid_map "0 <gid> 1\n1000 <outer_gid> 1"`.
- **`_LAUNCHER_SOURCE`:** command child re-checks Groups is empty
  after the downgrade and before exec (§4.3.2).
- **`_SANDBOX_PROBE_CODE` / `_probe_sandbox_prefix`:** probe prints
  `GROUPS`; the full tier requires `GROUPS []`; the probe selects
  the outer identity like a real run and passes it to the
  bootstrap; a selection failure fails the probe outright (no
  degraded fallback for a missing identity).
- **`_run_restricted`:** selects the outer identity once, hands
  the worktree to it, and sets the outer-id env vars; a selection
  failure raises RelayError before anything executes.
- **Doc updates:** module docstring, the two-tier comment block,
  the `_DOWNGRADE_UID` comment, the bootstrap/launcher comments
  (§3–§4). No `uid + 1` literal remains in the file (verified by
  grep); no whole-tree wording was introduced (check 20 still
  passes, §7).

## §6 Test changes (`test_recovery.py`)

- **New probe template `R9B_ACCESS_PROBE_TEMPLATE`:** prints UID,
  GID, the Groups line, both maps, and for each `(label, path)`
  canary whether a read and a write succeed (`OK content=...` /
  `OK wrote` vs `DENIED PermissionError errno=13`). It exits 0
  after printing, so a missing DENIED line is a test failure, not
  a crash; the host-side test also checks each canary is
  byte-identical afterwards.
- **New helpers** on `ExecutionSafetyTests`: `_legacy_conflict_uid`
  (invoking uid plus one, computed at runtime, used only to build
  the canary the old code would have collided with),
  `_other_real_uid` (first uid ≥ 100 in `/etc/passwd` that is
  neither the invoking uid nor the legacy uid), 
  `_supplementary_conflict_gid` (invoking gid plus one, runtime),
  `_make_canary` (creates a canary with the stated owner/group/
  mode), `_run_identity_probe` (runs the probe through the
  production path, optionally carrying caller supplementary groups
  — saved and restored afterwards; a host that cannot set groups
  skips instead of passing vacuously).
- **New tests (4):**
  - (a) `test_downgrade_identity_private_files_denied` — two 0600
    canaries (legacy uid; other real uid): both unreadable and
    unwritable, byte-identical afterwards; uid_map first line
    `0 0 1`, second line `1000 <outer> 1` with the outer uid taken
    from the module selector and asserted different from both
    canary owners; command uid is `_DOWNGRADE_UID`.
  - (b) `test_supplementary_gid_file_denied` — caller carries
    supplementary gid (invoking gid plus one); a root-owned,
    group-owned 0640 file must stay unreadable (and unwritable),
    byte-identical afterwards.
  - (c) `test_supplementary_groups_cleared_in_sandbox` — caller
    carries supplementary groups; the command inside must report
    an empty Groups line (`['Groups:']`, exactly one such line)
    and primary GID equal to `_DOWNGRADE_UID`.
  - (d) `test_no_safe_identity_refuses_run` — (d1) reserved range
    exhausted (`(1, 1)`, the daemon account) → selector raises
    RelayError; (d2) reserved range unmappable (`(70000, 70000)`,
    outside this process's `uid_map`) → selector raises
    RelayError; (d3) end to end with the exhausted range and the
    sandbox cache reset (so the probe path is exercised too), a
    run is refused with RelayError naming `isolation_violation`
    before anything executes; seams and cache restored afterwards.
- **Class docstring:** R8 paragraph corrected (the identity is
  now "a dedicated sandbox identity", not the invoking uid plus
  one) and an R9 P1-R8-02 paragraph added, including the host
  caveat (§12).
- No test hardcodes the sandbox identity: every id comes from the
  module selector, the module constant `_DOWNGRADE_UID`, or a
  runtime computation (`os.getuid() + 1` / `os.getgid() + 1` only
  to construct the legacy canaries).

## §7 Full-suite results and the fork-bomb re-run (task 6)

Measured 2026-11-29, after all code and test changes (A baseline:
303 tests OK (skipped=2); `ExecutionSafetyTests` 24/24
(skipped=1)):

```
$ cd relaypatch && python3 -m unittest tests.test_recovery.ExecutionSafetyTests
Ran 28 tests in 15.876s
OK (skipped=1)

$ cd relaypatch && python3 -m unittest discover -s tests
Ran 307 tests in 24.977s
OK (skipped=2)
```

307 = 303 baseline + 4 new R9 tests; the two `{"status": "ERROR",
...}` JSON lines printed after the suite are from CLI demo
fixtures, not test failures (the suite reports OK), as in R8.

W13 validator (read-only run of the script itself; the script
rewrites `artifacts/W13/report_validation.json` as before):

```
$ python3 artifacts/W13/validate_report.py
...
PASS negative_examples_and_w11_status — core negative cases 10/10; ...
PASS verdict_reason_fee_composition_correct — ...
PASS w11_status_consistent_with_evidence — P1-R6-01 path (a) consistent; outcome: PID namespace kills all descendants on PID 1 exit; verified normal + timeout
ALL CHECKS PASSED
```

20/20, run after the `release_decision.md` edits (§9).

**Task 6 — fork-bomb re-run under the new identity.** The existing
R8 fork-bomb test was re-run standalone against the production path
with the new identity (uid_map second line now `1000 60000 1`),
together with the plain fork-bomb test and Worker A's two
adversarial/no-new-privs tests:

```
$ python3 -m unittest tests.test_recovery.ExecutionSafetyTests.test_process_limit_blocks_fork_bomb_under_root_uid_mapping tests.test_recovery.ExecutionSafetyTests.test_process_limit_blocks_fork_bomb tests.test_recovery.ExecutionSafetyTests.test_setuid_bypass_blocked_via_raw_spawn_and_fork_exec tests.test_recovery.ExecutionSafetyTests.test_no_new_privs_flag_set_for_command
Ran 4 tests in 3.958s
OK
```

The 40-child fork probe is still blocked (exit 42 /
FORK_BLOCKED) under the root mapping (`0 0 1`) with no cgroup pids
limit — the R8 mechanism is unchanged; only the outer identity it
runs as changed. This complements Worker A's spawn/setuid-path
evidence rather than repeating it.

## §8 Mutation checks

Each mutation runs in a fresh process (`run_mutation.py`); the
control run first proves the 4 new tests pass unmutated.

**(a) Control — no mutation:**

```
Ran 4 tests in 0.768s
OK
MUTATION control EXPECTED_OUTCOME_HOLD=True
```

**(b) Identity forced back to the legacy conflict id.**
The selector is patched to return `(1, 1)` and the bootstrap
re-validation disabled. In-suite the test fails at its own guard
(`assertNotEqual(outer_uid, legacy)` → `AssertionError: 1 == 1`).
The direct leak proof (`mutation_identity_leak.py`, same
production path, same legacy canary) shows what the guard is
guarding:

```
MUTATION identity: outer ids forced to (1, 1)
UID 1000
UIDMAP 0 0 1 | 1000 1 1
GIDMAP 0 0 1 | 1000 1 1
LEGACY_READ OK content='UID1_PRIVATE_CANARY\nORIGINAL\n'
LEGACY_WRITE OK wrote
AFTER content='MODIFIED_BY_SANDBOX'
```

i.e. the exact GPT finding returns the moment the legacy identity
is restored — the regression test's probe would catch it, and its
identity guard catches it even earlier.

**(c) Group clearing removed.** The bootstrap `setgroups([])`
calls and the launcher Groups re-check are both removed (cache
pre-warmed unmutated so the probe does not refuse first). Both
group tests fail:

```
AssertionError: 'GROUP_READ DENIED PermissionError' not found in
  "UID 1000\nGID 1000\n['Groups:\t65534']\nUIDMAP 0 0 1 | 1000 60000 1\n
   GIDMAP 0 0 1 | 1000 60000 1\nGROUP_READ OK content='GROUP_CANARY\n'\n
   GROUP_WRITE DENIED PermissionError errno=13\n"
AssertionError: "['Groups:\t65534']" != "['Groups:']"
Ran 2 tests in 0.385s
FAILED (failures=2)
```

Note the `65534` display (§4.2): the inherited gid survives as an
unmapped kuid and the 0640 file is readable again — the tests
detect the leak, not the display value.

**(d) Fail-closed message (scratch, `selector_checks.py`).** With
the exhausted range and a cold probe cache, a run is refused with
exactly:

```
RelayError: isolation_violation: restricted execution environment
unavailable (sandbox could not be built: unshare user+net
namespace); refusing to run untrusted code unisolated
```

## §9 The refuted claim — what was corrected, and where

`p1_r7_01_fix.md` §12 item 2 ("Command runs as a non-root uid, so
it can only read world-readable files outside the worktree") and
the R8 section of `release_decision.md` stated the boundary that
GPT's §一.3 measurements refuted. **§12 is R8 historical evidence
and was not rewritten.** The correction is recorded in two places:

1. `artifacts/W14/release_decision.md`: a dated
   `## R9 更新（2026-11-29）` section at the top (R8/R7/R5/R4/R3
   history untouched), stating the refutation, the corrected
   boundary, and the retained limitations; plus a dated R9
   correction appended to the W11 paragraph of "决定（R4 改写）"
   and to the W11 bullet of "局限与待办". The corrected boundary,
   as re-verified by the new regression tests: the command runs as
   a dedicated sandbox identity with supplementary groups cleared,
   so outside the worktree — apart from the mount-cover targets
   (invisible / read-as-empty) — only world-readable files are
   readable; 0600 private files (owned by the old conflict uid or
   any other real uid) and 0640 group files (grouped to a caller
   supplementary gid) are neither readable nor writable.
   `/tmp` outside the worktree staying readable, `/etc/crontab`
   unexercised, and degraded hosts refusing all verification are
   retained limitations, unchanged.
2. This file (§1, §4, §12).

The W13 validator still passes 20/20 after these edits, including
checks 9 and 20 (no outdated W11 wording in the current sections;
the single grep hit for the old phrases is line 39, the R5 history
section, which is excluded from the current-section checks by
design).

## §10 Selector unit checks (scratch, `selector_checks.py`)

The subordinate preference and the skip rules, exercised directly
against `_select_sandbox_outer_ids` with the subuid/subgid paths
pointed at scratch files:

```
sub-mappable: (60000, 60000, 'subordinate:60000', 'subordinate:60000')
sub-unmappable: (60000, 60000, 'reserved:60000', 'reserved:60000')
sub-in-use: (60000, 60000, 'reserved:60000', 'reserved:60000')
no-subuid: (60000, 60000, 'reserved:60000', 'reserved:60000')
```

- A subordinate start that is mappable and free (60000) is
  preferred over the reserved range.
- A subordinate start of 100000 (unmappable on this host) is
  skipped and the reserved range is used — the same code path
  that would accept 100000 on a true-root host.
- A subordinate start of 1 (daemon, in use) is skipped and the
  reserved range is used.
- No subuid file at all (this host's real state) falls through to
  the reserved range.

## §11 Side effects found during this round

1. **The probe now requires `GROUPS []`.** A host where the
   bootstrap cannot clear groups fails the full-tier probe and
   therefore cannot run at all (fail closed, by design) — it does
   not silently fall back to running with groups.
2. **The bootstrap now requires the outer-id env vars.** A missing
   `RELAYPATCH_DOWNGRADE_OUTER_UID` / `..._GID` is a setup failure
   (exit 125), never a reason to pick another uid.
3. **`_prepare_worktree_for_downgrade` gained an optional
   `outer_uid` parameter** (default: select). `_downgrade_outer_uid`
   was removed; nothing referenced it outside that function.
4. **No other behaviour changed.** The inner downgrade uid (1000),
   the NPROC limit placement, the `no_new_privs` step, the mount
   cover, and the PID-namespace termination are all untouched; the
   full suite passes with no other test modified (only the class
   docstring's R8 paragraph was corrected and the R9 paragraph
   added).

## §12 Remaining limitations

1. **Verified on this VM's kuid-131072 host and by construction
   for GPT's kuid-0 host, not by a literal true-root run here.**
   True init-namespace root cannot be obtained from inside this VM
   (§2). What is identical on both hosts: the legacy identity is a
   real account (daemon, uid/gid 1) and the file-access semantics
   (a 0600 file readable only by its owner uid, a 0640 file
   readable by its group) are the same, so the pre-fix repros in
   §1 exercise the same collision shape GPT measured; the fix's
   correctness for GPT's host follows by construction (the selected
   outer id is verified to belong to no account there either, and
   the kernel enforces the same owner/group checks). The two
   host-dependent branches that differ are covered by explicit
   checks rather than by assumption: mappability is read from
   `/proc/self/uid_map` at run time (a subordinate start of 100000
   is skipped here and would be accepted on a true-root host), and
   the setgroups-clear point was measured on this host (§4.1) — on
   a host where the pre-unshare clear failed and the post-unshare
   clear worked, the fallback attempt covers it; where neither
   works, the run is refused.
2. **Reserved range vs a changing `/etc/passwd`.** The range
   60000–61183 is a convention, not a kernel reservation: an
   administrator could create an account there, and a future
   `login.defs` could move UID_MAX. The defence is run-time, not
   static: every run re-scans the name database, `/etc/passwd` and
   `/etc/group`, and live processes before selecting, and the
   bootstrap re-checks immediately before the map is written — so
   an account created after a previous run is skipped by the next
   run, and one created between selection and the map write still
   refuses that run. The residual hole is the microseconds-long
   window between the bootstrap's re-check and the map write
   itself: an account created in that window could still collide,
   because no kernel mechanism reserves the id. The window is two
   adjacent syscalls in the bootstrap parent; a host that creates
   accounts concurrently with sandbox runs should use a configured
   subordinate range (checked first) instead of relying on the
   reserved range. An account created after a run has started
   cannot affect that run (the map is immutable once written), and
   the worktree's owner is restored afterwards.
3. **The `/proc` live-process scan is best-effort.** Unreadable
   `/proc` entries are skipped; a uid held only by a process the
   scan could not see would not be caught by that layer — but the
   name-database and file layers still apply, and an unreadable
   `/proc/self/uid_map` fails closed on mappability.
4. **No persistent sandbox account.** The selected identity has no
   `/etc/passwd` entry, no home directory, and no password — it
   exists only as a uid_map line for the duration of one run. That
   is intended (it is what makes it collision-free), but it means
   NSS lookups of the sandbox uid inside the run return nothing,
   and the identity is re-selected on every run rather than being
   a stable account.
5. **Worktree ownership is changed during the run**, as in R8: the
   worktree is chown'd to the dedicated outer uid for the run and
   restored afterwards (best effort). A crash between the two
   leaves the worktree owned by that uid; the restore is
   best-effort, not guaranteed.
6. **`/tmp` outside the worktree is still visible if
   world-readable** (documented limitation, unchanged; the sentinel
   test still asserts it). The corrected boundary in §9 is about
   private files, not about `/tmp` visibility.
7. **The degraded tier still has no file isolation**
   (unchanged): it is refused before execution by
   `_run_restricted`; the launcher Groups check does not apply
   there because no downgrade happens there.
8. **PID-namespace guarantee is per run**, not per host
   (unchanged from R7): it does not clean up residuals from
   earlier crashed runs, and processes that did not fork into the
   run are out of scope.
9. **No cgroup** (unchanged from R8): per-run cgroup `pids.max`
   is unavailable on this host; the process-count limit is enforced
   by `RLIMIT_NPROC` for the downgraded uid only.

## §13 Files changed (SHA256, sizes — measured after the final edit)

| file | SHA256 | size (bytes) |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `ee516f51326ada71ce6aa5066b80b128124629c96af5b63670cd3513c3f24328` | 105,679 |
| `relaypatch/tests/test_recovery.py` | `dfe6b63f11b8f2397887c04bb70e119a1f2d96a5cf048d4c4d23b30d87e764ca` | 106,583 |
| `artifacts/W14/release_decision.md` | `d50bb5807ece5c104da991d66008a8b7403aeec41ea383b53b399432d2adcce7` | 32,160 |
| `artifacts/R9/p1_r8_02_fix.md` | (this file; hash in the final report) | — |

`artifacts/W14/release_decision.md` changes: a dated
`## R9 更新（2026-11-29）` section added at the top (the `## R8 更新`
section and R7/R5/R4/R3 history untouched); a dated R9 correction
appended to the W11 paragraph in "决定（R4 改写）" and to the W11
bullet in "局限与待办". Check-20 phrases are preserved:
`/tmp 外部工作树可读`, `/etc/crontab 未行使`,
`degraded 宿主拒绝全部验证`, `覆盖全部后代进程`,
`W11 全部执行安全性质 NOT CLOSED`, `P1-R6-01`, `子 netns` — and
the W13 validator passes after the edits (§7).

Frozen / untouched files, verified unchanged by SHA256 after the work:

| file | SHA256 |
|---|---|
| `MANIFEST.sha256` | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` |
| `artifacts/W12/results/live3_run.json` | `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa` |
| `artifacts/W12/make_live3_results.py` | `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180` |
| `artifacts/W13/validate_report.py` | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` |
| `artifacts/R9/p1_r8_01_fix.md` (Worker A) | `474263baaed33acfa0458cbc092a46e2dab3f3d59e51aecd800301f8ccbfd9b7` |
| `artifacts/R8/p1_r7_01_fix.md` (R8 history, §12 not rewritten) | `029beea9f0c40522745bdcb579556bbedd5d2b4b5e5d942509b66e414b24b126` |

Not touched: `~/MEMORY.md`. No model calls, no ChatGPT, no browser
tasks, no live calls, no GitHub upload, no API keys read. All work
offline. Scratch (repro drivers, ordering probes, mutation drivers,
logs) in `~/workspace/r9-scratch/workerB/`; Worker A's scratch
files in `~/workspace/r9-scratch/` were not modified.
