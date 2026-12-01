# P1-R8-02 cross-run leak fix — R10, Worker A

P1-R8-02 STATUS: FIXED (pending R10 review)

- **Defect (GPT R9 verdict, `artifacts/R2/gpt_r9_verdict.md` §二,
  SHA256 `c7a7ab10fe138570a45b2f8e8f55df9bc0af4c0c350c25f8dc29e710de60118c`,
  9,366 B):** R9 selected the same sandbox identity on every run —
  three consecutive selections all `(60000, 60000)` — with no lease,
  no ownership/ACL check and no cross-run file isolation. GPT's
  production-path repro: Run A created a 0600 file in `/tmp` as UID
  60000 (content `RUN_A_SECRET`); Run B re-selected `(60000, 60000)`
  and read it (`RUN_B_READ RUN_A_SECRET`). GPT's five requirements
  (§二.4): (1) true per-run identity allocation, (2) atomic
  reservation/lease, (3) no assumption that "not in the account
  database" means "no file owned by that UID", (4) cross-run
  isolation for `/tmp` and other worktree-outside paths,
  (5) deterministic regressions (Run A creates a UID-private file,
  Run A ends, Run B must not read it; two concurrent runs must not
  share an identity; UID, GID and ACL cases covered).
- **Fix (three independent layers, each load-bearing — §3):**
  (a) per-run leased identity — `_acquire_sandbox_outer_ids()`
  atomically leases `(uid, gid)` under an `flock` + `O_EXCL` lease
  in a caller-owned 0700 lease directory, and releases it when the
  run ends; (b) residual scan — every candidate is refused when a
  file it owns, or a POSIX ACL naming it, exists under `/tmp`,
  `/var/tmp` or `/dev/shm` (bounded walk, fail-closed on overflow);
  (c) per-run tmpfs — the launcher mounts a fresh empty tmpfs on
  `/tmp` and `/dev/shm` per run, binding back only the run's own
  worktree and run directory, so a later run cannot even see an
  earlier run's files there. An identity is reused across runs only
  when no lease is live for it AND the scan proves no residual file
  or ACL names it.
- **Evidence files:** `relaypatch/relaypatch/verification/verifiers.py`,
  `relaypatch/tests/test_recovery.py`, this file. Full-suite result:
  **313 tests OK (skipped=2)** (R9: 307; +6 new R10 tests);
  W13 validator **20/20**. All work offline, zero model calls, no
  ChatGPT, no browser task, no live call, no GitHub upload.
- **Scope note:** this round fixes P1-R8-02 tasks 1–5 only (core
  fix). GPT R9 §三's two extra items — the `test_no_safe_identity`
  70000 portability bug (fixed here as a drive-by, §4) and the
  combined `CLONE_NEWUSER|CLONE_NEWNET` regression (NOT done here,
  see §6 item 6) — are recorded separately. `release_decision.md`,
  `review_package.md`, `tasks/progress.json`, `tasks/NEXT_ACTION.md`,
  `artifacts/R5/r5_evidence_index.md`, the root `MANIFEST.sha256`,
  and the frozen `artifacts/W12` files were not touched.

## §1 Reproduction — GPT's finding, on unmodified R9 code, then fixed

Both repros use the production `_run_restricted` path (driver
`/tmp/r10-scratch/repro_crossrun.py` pre-fix,
`/tmp/r10-scratch/repro_crossrun_postfix.py` post-fix), on the
handoff files (verifiers.py pre-fix SHA256
`ee516f51326ada71ce6aa5066b80b128124629c96af5b63670cd3513c3f24328`,
105,679 B, 2,347 lines; test_recovery.py pre-fix SHA256
`dfe6b63f11b8f2397887c04bb70e119a1f2d96a5cf048d4c4c4d23b30d87e764ca`,
2,241 lines). Host facts, measured before either run:
`/proc/self/uid_map` is `0 131072 65536` (this VM's "root" is kuid
131072, not true root — see §6); `/etc/subuid` and `/etc/subgid`
are both 0 bytes; `getfacl`/`setfacl` are not installed.

### (a) Pre-fix (`repro_prefix.log`, verbatim, SHA256 `ee8667ce9cb60b90ee6c232fb0bf9f2516554d6fc5c645ad6de42029ee90ca16`, 890 B)

```
CALLER uid=0 gid=0
UID_MAP 0     131072      65536
SUBUID_BYTES 0 SUBGID_BYTES 0
SELECTION 1 (60000, 60000, 'reserved:60000', 'reserved:60000')
SELECTION 2 (60000, 60000, 'reserved:60000', 'reserved:60000')
SELECTION 3 (60000, 60000, 'reserved:60000', 'reserved:60000')
=== Run A record ===
exit_code: 0 timed_out: False tier: full
--- Run A stdout ---
RUN_A_UID 1000
RUN_A_GID 1000
RUN_A_UIDMAP 0          0          1
      1000      60000          1
RUN_A_CREATED uid=1000 gid=1000 mode=600
--- Run A stderr ---
HOST secret stat uid=60000 gid=60000 mode=600 content='RUN_A_SECRET\n'
=== Run B record ===
exit_code: 0 timed_out: False tier: full
--- Run B stdout ---
RUN_B_UID 1000
RUN_B_UIDMAP 0          0          1
      1000      60000          1
RUN_B_READ 'RUN_A_SECRET\n'
--- Run B stderr ---
VERDICT: LEAKED — Run B read Run A's 0600 file
CLEANUP: secret file unlinked by host
```

The leak reproduces exactly in GPT's shape on this host: three
selections all `(60000, 60000)`, Run A leaves a 0600 file owned by
UID/GID 60000 in host `/tmp`, Run B re-selects the same identity
and reads it. (The host CAN unlink a 60000-owned file from sticky
`/tmp` here — the VM's `/tmp` tmpfs belongs to this user
namespace, so the calling process's capabilities apply. That is
what makes the regression tests repeatable; on a true-root host
the same cleanup needs real root — see §6.)

### (b) Post-fix (`repro_postfix_final.log`, verbatim, SHA256 `3a9b7e40035c717b71f6dd00be7f60153460f3ca024c0b748630482829e724c6`, 1,309 B)

```
CALLER uid=0 gid=0
UID_MAP 0     131072      65536
SUBUID_BYTES 0 SUBGID_BYTES 0
SELECTION 1 (60000, 60000, 'reserved:60000', 'reserved:60000')
SELECTION 2 (60000, 60000, 'reserved:60000', 'reserved:60000')
SELECTION 3 (60000, 60000, 'reserved:60000', 'reserved:60000')
=== Run A record ===
exit_code: 0 timed_out: False tier: full outer_uid: 60000 outer_gid: 60000
--- Run A stdout ---
RUN_A_UID 1000
RUN_A_GID 1000
RUN_A_UIDMAP 0          0          1
      1000      60000          1
RUN_A_CREATED uid=1000 gid=1000 mode=600
--- Run A stderr ---
HOST secret exists after Run A: False (fresh per-run /tmp tmpfs: Run A's file never reaches host /tmp)
HOST planted leftover uid=60000 gid=60000 mode=600 content='RUN_A_SECRET\n'
SELECTION after planting leftover: (60001, 60001, 'reserved:60001', 'reserved:60001') (residual scan must skip the leftover's owner)
=== Run B record ===
exit_code: 0 timed_out: False tier: full outer_uid: 60001 outer_gid: 60001
--- Run B stdout ---
RUN_B_UID 1000
RUN_B_UIDMAP 0          0          1
      1000      60001          1
RUN_B_READ DENIED FileNotFoundError 2
RUN_B_TMP_LISTING_HAS_SECRET False
--- Run B stderr ---
IDENTITIES_DIFFER: True
VERDICT: NOT LEAKED — Run B could not read Run A's file
HOST leftover unchanged: True
CLEANUP: leftover file unlinked by host
```

Two things to read honestly here. First, the three advisory
selections STILL all return `(60000, 60000)` — by design:
`_select_sandbox_outer_ids()` is a selection, not an allocation;
it takes no lease, and the fix is that the production path no
longer uses it to allocate (see §2). GPT's "three selections"
observation is answered by the allocator, not by changing the
selector's return value. Second, the post-fix repro has two
halves: Run A's own `/tmp` file never reaches the host at all
(tmpfs layer), and the driver then plants GPT's exact leftover
on the host (a 0600 file owned by Run A's leased identity) so
the identity layers are tested against a real leftover — the
next selection moves to `(60001, 60001)`, Run B runs as 60001,
and the read is denied.

## §2 Mechanism design

### (a) Allocation — one identity per run, never re-selected blindly

`_acquire_sandbox_outer_ids()` is the only allocator the
production path uses (`_run_restricted`; `_probe_sandbox_prefix`
acquires and releases for the probe). It runs the residual scan
once for both kinds, leases the uid first, then the gid (releasing
the uid again if the gid lease fails, so a failed allocation never
holds half an identity), and returns a `_SandboxLease` the caller
must release. `_select_sandbox_outer_ids()` /
`_select_one_id()` remain as pure selections for inspection and
tests, and their docstrings now say so explicitly: a selection
answer must not be treated as reserved. The candidate order is
unchanged from R9 (configured subordinate range first, then the
reserved range 60000–61183), and every R9 usability check still
applies (not 0/65534/65535, not the invoking id, not in use by
any account or live process, mappable in this process's
namespace, re-checked by the bootstrap before the map is
written).

### (b) Lease — atomic reservation, release, expiry, stale reclaim

- **Directory:** `_ensure_lease_dir()` — default
  `<tempdir>/relaypatch-sandbox-leases-<calling uid>` (on this host
  `/tmp/relaypatch-sandbox-leases-0`), mode 0700, owned by the
  calling uid; a directory owned by another uid, or not securable
  to 0700, refuses the run. The directory persists across runs, so
  a lease outlives the process that took it. Test seam:
  `_SANDBOX_LEASE_DIR` (tests point it at a scratch directory).
  After the full suite the directory holds only the `.lock` file
  (0600) — every run's lease was released.
- **File:** one per `(kind, id)`, e.g. `uid-60000.lease`,
  mode 0600, content exactly
  `{"run_id": <uuid4 hex>, "pid": <host pid>, "expires": <epoch>}`
  — run id, pid, expiry only; no secret, no path, no command.
  (Verified by `test_lease_blocks_live_and_reclaims_stale`, which
  asserts the exact key set.)
- **Atomicity:** allocation takes an exclusive `flock` on
  `<lease dir>/.lock` (bounded 10 s wait, then refuse), re-checks
  every usability condition under the lock, and creates the lease
  file with `O_CREAT|O_EXCL` + write + `fsync` (file and
  directory). Two concurrent runs cannot be handed the same id:
  the loser sees the winner's live lease and moves to the next
  candidate. The `flock` (not just `O_EXCL`) is what makes stale
  reclaim safe: reclaim unlinks under the lock, so it can never
  unlink a live lease created in between — the TOCTOU a bare
  unlink+`O_EXCL` create would have. Advisory selection reads
  lease files without the lock; a file that is mid-creation (or
  unparsable) counts as live (conservative).
- **Release:** `_SandboxLease.release()` (called by
  `_run_restricted` in both finally blocks — after the run ends
  and the worktree owner is restored — and by the probe in its
  finally) re-takes the exclusive lock and unlinks each lease file
  only if its content still names this run's `run_id`. Best
  effort: a leftover lease only blocks its identity until expiry,
  it never breaks a verdict. Double release is a no-op.
- **Expiry / stale reclaim:** TTL `_SANDBOX_LEASE_TTL_SECONDS =
  3600` (far above any run timeout — production commands use 30 s).
  A lease is stale when expired OR its pid is dead
  (`os.kill(pid, 0)`). An unparsable file (a create interrupted
  mid-write) is stale only once it is older than a full TTL — it
  carries no expiry of its own, so its mtime is the only staleness
  evidence, and a fresh partial file must never be treated as free.
- **Mutation seam:** `_SANDBOX_LEASE_ENABLED = False` makes the
  allocator behave like the old selector (no lease file at all).
  The concurrent-runs regression must then fail (§4).

### (c) Residual scan — ownership and ACLs, bounded

`_scan_residual_owners(uid_candidates, gid_candidates)` walks
`_SANDBOX_SCAN_ROOTS = ("/tmp", "/var/tmp", "/dev/shm")` once
(one pass for both kinds, `os.lstat`, never follows a symlink)
and returns the candidate uids/gids that own a file there or are
named in a POSIX ACL there. Deliberately conservative: ANY file
owned by a candidate disqualifies it, not only a private (0600)
one — a world-readable file a previous run could rewrite is a
cross-run channel too, and the check costs the same walk. A
symlink owned by a candidate counts; its target does not.
Measured cost on this host (39 `/tmp` entries): ~3.3 ms per
selection (5 selections incl. scans: 16.3 ms total). Bounds:
`_SANDBOX_SCAN_MAX_ENTRIES = 100000` — exceeding it raises
`RelayError` (fail-closed: an unprovable filesystem must not yield
an identity). Unreadable directories are skipped; a root that does
not exist is skipped. The scan is defense in depth for `/tmp` and
`/dev/shm` (both tmpfs-hidden in the run) and the primary guard
for anything the tmpfs does not hide. Test seams:
`_SANDBOX_SCAN_ROOTS` (tests point it at scratch directories) and
`_SANDBOX_ACL_READER` (see below); mutation seam
`_SANDBOX_SCAN_ENABLED = False` skips the scan entirely.
- **POSIX ACLs:** `getfacl`/`setfacl` are not installed, so the
  scan reads the xattrs directly: `os.listxattr` /
  `os.getxattr` on `system.posix_acl_access` and
  `system.posix_acl_default`, parsed by `_parse_posix_acl` (8-byte
  little-endian entries: tag u16, perm u16, id u32; ACL_USER tag 2,
  ACL_GROUP tag 8) — the same encoding `getfacl` reads. A path
  without ACLs, on a filesystem without xattr support, or
  unreadable, names nobody — never an error. Live-ACL caveat: no
  filesystem on this VM accepts a real POSIX ACL
  (`os.setxattr` of `system.posix_acl_access` fails EOPNOTSUPP on
  `/tmp`, `/dev/shm`, `/var/tmp` and `/home`, all verified — see
  §6), so the ACL branch is exercised through the injected reader
  seam plus a parser unit test on synthetic bytes, not through a
  live ACL end-to-end run.

### (d) Cross-run isolation — fresh tmpfs per run

The launcher (`_LAUNCHER_SOURCE`, full tier only — the degraded
tier has no mount namespace and is refused before execution
anyway) now, after making the mount tree private and before the
static covers: mounts a fresh empty tmpfs on `/tmp` and on
`/dev/shm` (resolved through any symlink; skipped if absent),
then binds back only the run's own directories, then mounts the
static covers. `/var/tmp` needs no new mount: it is already hidden
by the `/var` cover.
- **Tmpfs flags:** `size=256M,mode=1777`, `NOSUID|NODEV` — no
  `NOEXEC`, deliberately: `/tmp` must stay a working scratch dir,
  including executing freshly built test binaries; setuid is still
  neutralised by `NOSUID` here plus `PR_SET_NO_NEW_PRIVS` on the
  command. The 256M cap matters: the host `/tmp` it replaces is
  512M, and an uncapped fresh tmpfs would let a run fill host
  memory through `/tmp` (tmpfs pages are not charged to
  `RLIMIT_AS`). `mode=1777` is set both in the mount data and by
  `chmod` afterwards.
- **Bind-back:** the directories to preserve are opened by fd
  (`O_RDONLY|O_DIRECTORY`) BEFORE the tmpfs mount — a path under
  `/tmp` no longer resolves once the tmpfs is on top — and bound
  back via `/proc/self/fd/N` after `makedirs` re-creates the target
  path in the fresh tmpfs. Verified before implementation with a
  scratch `unshare -U -r -m` run (`MOUNT_SCRATCH_OK`: pre-existing
  host `/tmp` files hidden, bound-back content intact, fresh `/tmp`
  writable, fresh `/dev/shm` writable). Bound back per run: the
  worktree, the run directory (launcher, bootstrap,
  `sitecustomize.py`, status and netns files), plus
  `_SANDBOX_TMP_BIND_BACKS` seam extras (empty in production).
  The launcher refuses the run on any bind-back that is not a
  directory strictly under `/tmp` (or `$TMPDIR`), missing, or
  unmountable. The probe binds back its probe directory the same
  way (its marker, launcher and bootstrap live there); the probe
  cover directory inside it is still mounted over by the covers.
- **Guard:** `_run_restricted` refuses a worktree that is not a
  directory strictly under the temp dir — a bare-`/tmp` cwd would
  keep the host `/tmp` as the command's directory (a process
  keeps its cwd dentry across the mount), and a cwd elsewhere
  cannot be bound back. `verify_code_task` always builds its
  worktree with `tempfile.mkdtemp`, so this only refuses a misused
  direct call.
- **Mutation seam:** `_SANDBOX_TMP_ISOLATION = False` makes the
  host set `RELAYPATCH_TMP_ISOLATION=0`, and the launcher then
  skips the tmpfs mounts and the bind-backs (the run sees the host
  `/tmp`). The cross-run regression must then leak when the scan
  is off too (§4).
- **What changed for existing tests:** a file a run writes to
  `/tmp` now lands in its private tmpfs and never reaches the host
  (§4 lists the test updates this forced).

### (e) Worktree owner restore — the gid half (incidental fix)

While validating the scan I found a real range-exhaustion bug:
`_restore_worktree_owner` restored only the uid (`chown(path,
uid, -1)`), so files a run creates inside the worktree (notably
`tests/__pycache__/*.pyc`, created by every fixture run) came back
owned by the invoking uid but still group-owned by the outer gid —
and the scan then excluded that gid forever. Three leaked
worktrees had already burned gids 60000–60002 this way (found by
`find /tmp … -gid 6000x`). Since `_run_probe` leaks one worktree
per run by design (returned for inspection), a full suite would
burn roughly one gid per fixture run and exhaust the 1,184-id
range in a handful of suite runs. `_restore_worktree_owner` now
restores the gid too (`chown(path, uid, os.getgid())`), and the
six polluting paths (3 `__pycache__` dirs + 3 `.pyc` files, all
from this session's own test runs) had their group restored to 0
in place — nothing was deleted, and no other worker's files were
touched. After the fix the full suite leaves no file owned by any
candidate uid/gid under the scan roots (verified by `find` after
the suite run).

## §3 What each layer proves (and what happens without it)

| Layer | Carries | Proved by |
|---|---|---|
| Lease | concurrent runs never share an identity | `test_concurrent_runs_get_distinct_identities` (passes); `test_concurrent_runs_share_identity_when_lease_disabled` (same identity when leasing is off) |
| Scan | sequential reuse is refused while a leftover names the identity | post-fix repro: selection moves 60000 → 60001 after planting the leftover; `test_residual_scan_excludes_uid_gid_and_acl` |
| Tmpfs | a later run cannot even see an earlier run's `/tmp`/`/dev/shm` files | post-fix repro: host secret absent after Run A, Run B `FileNotFoundError`; `test_tmp_outside_worktree_isolated` |

The sequential cross-run test
(`test_cross_run_private_files_not_readable`) passes with any ONE
of scan/tmpfs holding, and fails only when BOTH are disabled
(`test_cross_run_leaks_when_tmpfs_and_scan_disabled` asserts the
leak then: Run B re-selects `(60000, 60000)` and reads both
secrets). That is the honest shape of defense in depth: the two
layers are redundant for the sequential case, and the lease is
the only layer that carries the concurrent case (the scan cannot —
concurrent runs have created no residual yet). The mutation tests
are written as positive assertions of the leak/collision, so they
pass exactly when the driver is capable of demonstrating the
failure — they cannot pass vacuously.

## §4 Tests

New tests (all on the production `_run_restricted` path, via
`PatchVerifier`/`_run_probe`, unless noted):

- `test_cross_run_private_files_not_readable` — (a) GPT's repro,
  both channels. Run A creates a 0600 file (uid channel) and a
  0040 file (gid channel: owner gets nothing, group gets read) in
  `/tmp`; asserts Run A's files never reach the host (tmpfs),
  plants GPT's exact leftovers on the host owned by Run A's
  identity, asserts Run B holds a different outer uid AND gid
  (cross-checked against the uid/gid maps in its stdout), reads
  neither file, and leaves both files byte-identical.
- `test_concurrent_runs_get_distinct_identities` — (b) two
  overlapping 2 s runs (barrier-started threads) hold different
  outer uids and gids.
- `test_concurrent_runs_share_identity_when_lease_disabled` —
  mutation: with `_SANDBOX_LEASE_ENABLED = False` the same two
  runs share one identity.
- `test_cross_run_leaks_when_tmpfs_and_scan_disabled` — mutation:
  with `_SANDBOX_TMP_ISOLATION = False` and
  `_SANDBOX_SCAN_ENABLED = False`, Run B re-selects Run A's
  identity and reads both secrets. (One subtlety found while
  writing it: the kernel applies owner bits first, so a 0040 file
  owned by the reused uid is denied on the owner bits before the
  group is consulted — the test re-plants the gid file owned by
  the invoking uid so it leaks exactly on gid reuse; the template
  comment records this.)
- `test_residual_scan_excludes_uid_gid_and_acl` — (c) in a scratch
  scan root: a 0600 file owned by uid 60000 excludes that uid; a
  0640 file whose group is 60001 excludes that gid; a file whose
  POSIX ACL names uid/gid 60002 excludes both (injected reader);
  plus a parser unit check on synthetic ACL bytes (tag 2 → uid,
  tag 8 → gid; empty value → nobody).
- `test_lease_blocks_live_and_reclaims_stale` — lease semantics in
  a scratch lease dir: a live lease (this pid, future expiry)
  blocks 60000; a stale lease (reaped child pid, expired) is
  reclaimed by the next acquire (returns 60000/60000); lease files
  hold exactly `{run_id, pid, expires}`; release removes the files
  and a second release is a no-op.

Updated tests (identity-related parts only):

- `test_downgrade_identity_private_files_denied`,
  `test_supplementary_gid_file_denied` — the `/tmp` canaries are
  now invisible (`FileNotFoundError`) rather than
  permission-denied on read, and a write creates a file in the
  run's private tmpfs instead of touching the host canary. Both
  write shapes (`OK wrote` / `DENIED`) are accepted; the
  protection proof is the byte-identical check after the run.
- `test_no_safe_identity_refuses_run` (d2) — the hardcoded-70000
  assumption is gone (70000 IS mappable on a true-root host — GPT
  R9 §三): the test now patches the `_mappable_ranges` seam to
  `[(0, 1)]`, so the candidate is unmappable by construction on
  any host.
- `test_tmp_outside_worktree_sentinel_still_visible` (R6) is
  REPLACED by `test_tmp_outside_worktree_isolated` — the old
  expectation (visible) was the documented R6 limitation the R10
  tmpfs closes. The worktree stays readable.
- `test_sub_netns_escape_is_killed_on_normal_exit` /
  `..._on_timeout` — the proof file moves into the worktree (a
  relative path; read back from `record["worktree"]`), because a
  file written to `/tmp` inside a run no longer reaches the host;
  the worktree is cleaned up afterwards.
- `_run_setuid_probe` — the setuid artifact directory (under
  `/tmp`) is bound back via the `_SANDBOX_TMP_BIND_BACKS` seam,
  so the binary and its output files stay visible in the sandbox.
  (Host `/tmp` is `nosuid`, so the setuid bit was already inert
  here pre-R10; the launcher's `PR_SET_NO_NEW_PRIVS` is the
  operative block on this host, as in R9.)

Full suite (run by this worker, `cd relaypatch &&
python3 -m unittest discover -s tests`): **313 tests, OK
(skipped=2)** — R9 was 307; the +6 are the new R10 tests. The 2
skips are pre-existing: the live probe (opt-in
`RELAYPATCH_LIVE_PROBE=1`) and
`test_setuid_bypass_succeeds_when_no_new_privs_disabled` (this
host already sets `NoNewPrivs=1` for every process, so the bypass
is unobservable here — R9 §1). Validator:
`python3 artifacts/W13/validate_report.py` — **20/20 PASS, 0
FAIL** (`ALL CHECKS PASSED`).

## §5 Host differences — this VM vs GPT's true-root host (honest)

- **Identity mapping:** this VM's process runs as uid 0 in a user
  namespace whose map is `0 131072 65536` — "root" is kuid 131072,
  and only inner ids 0–65535 are mappable. GPT's host is true
  root with map `0 0 4294967295`. Consequences: (i) on this VM the
  subordinate range is empty (`/etc/subuid`, `/etc/subgid` 0
  bytes) and selection always falls to the reserved range; on a
  true-root host a configured subordinate range would be preferred
  exactly as R9 designed it. (ii) The 70000 case in (d2) was the
  only place the two hosts differed observably, and it is now
  seam-based, so the test is host-independent.
- **Construction argument for a true-root host (not a run):** no
  literal true-root run was done in this round — this VM cannot
  provide one. What transfers by construction: the lease
  (flock + `O_EXCL` on host paths), the scan (`lstat`/`getxattr`
  on host paths), and the tmpfs mounts (the launcher already
  mounted tmpfs over `/home` etc. in production runs on both
  hosts, R5/R9) are all independent of the uid namespace — they
  operate on host-visible paths and numeric ids, and the bootstrap
  re-validates the outer ids before writing the map. The one
  host-dependent behaviour is ACL availability: the xattr
  interface is the standard one (`getfacl` is only a CLI over the
  same xattrs), so on a host whose filesystems accept POSIX ACLs
  the same `_acl_ids_for` code reads real ACLs; on this host it
  reads none, which is why the ACL branch is covered by seam +
  parser test instead of a live run.
- **Cleanup privilege:** on this VM the host could unlink a
  60000-owned file from sticky `/tmp` (the VM's `/tmp` tmpfs
  belongs to this user namespace). On a true-root host the same
  cleanup is trivially available to root. A non-root host that
  cannot unlink a sandbox-owned leftover would instead burn that
  identity until the file is removed by whoever owns the directory
  — the scan makes that fail-safe (exclusion), not silent.
- **What was verified live here that GPT should re-check there:**
  the post-fix repro (§1b), the six new tests, and the full suite
  all ran on this VM. GPT's retest should re-run the same A/B
  driver on the true-root host, where the first selection is
  still 60000 (subordinate range empty there too, unless
  configured) and the leftover file is owned by a real kuid 60000.

## §6 Remaining limitations

1. **ACLs, live:** no filesystem on this VM accepts a POSIX ACL
   (EOPNOTSUPP on `/tmp`, `/dev/shm`, `/var/tmp`, `/home`), so no
   live-ACL end-to-end run was possible here. Coverage is the
   parser unit test + the injected-reader scan test + the negative
   live test (scan over real roots finds no ACLs and never errors).
   If GPT's host accepts ACLs, a live test (file owned by root
   with an ACL granting the sandbox uid) is the one retest that
   would add evidence beyond this round.
2. **Scan scope:** the scan covers `/tmp`, `/var/tmp`, `/dev/shm`
   only. A sandboxed run cannot create persistent files elsewhere
   visible (homes and `/var`, `/opt`, `/srv`, `/mnt`, `/media`
   are mount-covered; `/proc`, `/sys`, `/dev` are not writable by
   the downgrade uid), so the roots are the reachable writable
   surface — but a future writable path outside these roots would
   need adding to `_SANDBOX_SCAN_ROOTS`. The scan is also bounded
   (100,000 entries, fail-closed), so a pathological `/tmp` with
   more entries refuses runs rather than silently truncating.
3. **Lease directory lifetime:** the lease directory lives under
   the temp dir; an aggressive `/tmp` cleaner could remove it (and
   with it, live leases) while a run is in flight. The consequence
   is bounded — the scan + tmpfs still stop the leak — but a
   cleaner that removes the directory mid-run would let a
   concurrent run re-select the same identity. A future hardening
   would move the lease directory under `$HOME/.cache` (not done:
   `$HOME` is mount-covered inside runs, but the lease dir is
   host-side only, so it would work — left as follow-up, not
   smuggled into this round).
4. **`/dev/shm` as a symlink:** resolved via `realpath` and
   mounted there; if it does not exist it is skipped. A symlink
   to a path the launcher cannot mount would leave that path
   visible — not observed on this host (`/dev/shm` is a real dir).
5. **Worktree leak (pre-existing):** `_run_probe` never removes
   the verify worktree (returned for inspection). After the §2(e)
   fix their contents are scan-clean, but the directories still
   accumulate under `/tmp` (disk litter, not a security issue).
6. **GPT R9 §三, second item, NOT done here:** the combined
   `os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNET)` regression
   and the "cannot create a nested network namespace after
   downgrade" documentation correction. Out of this worker's
   assigned tasks 1–5; needs its own test + doc fix in a follow-up
   round.
7. **Degraded tier:** unchanged — it refuses execution before
   anything runs, so the tmpfs/lease/scan changes do not apply to
   it (and cannot leak through it).
8. **`/tmp` tmpfs size:** 256M per run. A legitimate test needing
   more than 256M of `/tmp` scratch inside one run would fail;
   none in the current suite does (the largest in-run `/tmp` use
   is a few KB). The cap is a deliberate trade against host-memory
   exhaustion (§2d).

## §7 Files changed

- `relaypatch/relaypatch/verification/verifiers.py` — before
  SHA256 `ee516f51326ada71ce6aa5066b80b128124629c96af5b63670cd3513c3f24328`,
  105,679 B, 2,347 lines → after SHA256
  `d39f9e78fbf09326611e7d5b5d5986f2485059a7305c0a5c1bb40e1a24a89113`,
  136,419 B, 3,060 lines. New: lease directory/lock/file helpers
  (`_ensure_lease_dir`, `_lease_dir_lock`, `_read_lease`,
  `_lease_is_stale`, `_release_lease_files`, `_SandboxLease`),
  residual scan (`_scan_residual_owners`, `_parse_posix_acl`,
  `_acl_ids_for`), candidate refactor (`_candidate_ids`,
  `_id_usable`), `_select_one_id` /
  `_select_sandbox_outer_ids` (residual + advisory lease check),
  `_acquire_one_id` / `_acquire_sandbox_outer_ids`, launcher
  tmpfs + fd bind-back, `_run_restricted` (lease acquire/release,
  bind-back env, cwd guard, `sandbox_outer_uid`/`sandbox_outer_gid`
  in the run record), probe lease acquire/release,
  `_restore_worktree_owner` (gid restore). New module constants:
  `_SANDBOX_LEASE_TTL_SECONDS`, `_SANDBOX_LEASE_DIR`,
  `_SANDBOX_LEASE_ENABLED`, `_SANDBOX_SCAN_ENABLED`,
  `_SANDBOX_TMP_ISOLATION`, `_SANDBOX_SCAN_ROOTS`,
  `_SANDBOX_SCAN_MAX_ENTRIES`, `_SANDBOX_TMP_BIND_BACKS`,
  `_SANDBOX_ACL_READER`.
- `relaypatch/tests/test_recovery.py` — before SHA256
  `dfe6b63f11b8f2397887c04bb70e119a1f2d96a5cf048d4c4c4d23b30d87e764ca`,
  2,241 lines → after SHA256
  `ae361716cb90453441a250998ffc12493f7d4933da02f41d2a22db84d95d7e56`,
  129,392 B, 2,684 lines. New: `R10_CROSS_RUN_CREATE_PROBE` /
  `R10_CROSS_RUN_READ_PROBE`, six R10 tests (§4), R10 class
  docstring paragraph. Updated (identity-related only): the two
  R9B canary tests, `test_no_safe_identity_refuses_run` (d2), the
  R6 tmp-sentinel test (replaced), the two sub-netns tests,
  `_run_setuid_probe` (bind-back seam).
- `artifacts/R10/p1_r8_02_crossrun_fix.md` — this file.
- Not touched: `release_decision.md`, `review_package.md`,
  `tasks/progress.json`, `tasks/NEXT_ACTION.md`,
  `artifacts/R5/r5_evidence_index.md`, root `MANIFEST.sha256`,
  frozen `artifacts/W12/results/live3_run.json` and
  `artifacts/W12/make_live3_results.py`, `~/MEMORY.md`.

## R11 补记（2026-11-29，Worker C，纯文档——/tmp 措辞统一）

- **触发**：GPT R10 终审裁决（`artifacts/R10/gpt_r10_verdict.md`，10,965 B）§三指出：
  `test_tmp_outside_worktree_isolated` 证明宿主 /tmp 哨兵不可见，而
  `release_acceptance.md` 和 `release_decision.md` 仍将 /tmp 树外可读列为保留限制——
  这个边界需要统一记录，不能同时保留两种未经解释的结论。
- **本文件无需更正**：本文件 §2(d)、§3、§4 关于每 run tmpfs 的描述自始正确
  （fresh 空 tmpfs 覆盖 /tmp 与 /dev/shm，`size=256M,mode=1777`，`NOSUID|NODEV`，
  无 `NOEXEC`，只绑回本 run 的工作树与 run 目录；宿主 /tmp 哨兵不可见，
  `test_tmp_outside_worktree_isolated`，`relaypatch/tests/test_recovery.py:2675`）。
  R11 补记只明确一点：**R6–R10 文件中“/tmp 外部工作树可读 / /tmp 树外可读”
  作为保留限制的表述，自 R10 起撤回**（仅指 full tier 的 /tmp、/dev/shm、/var/tmp 三处；
  /var/tmp 自 R5/R6 起即由 /var 遮盖而不可见，不是 R10 新撤回的限制）。
- **不扩大的边界**：撤回不等于“工作树外一切皆不可读”。未被遮盖、未被 tmpfs 覆盖的路径上，
  world-readable 文件仍可见、可读（命令以降权非 root uid 运行、supplementary groups 已清空，
  故仅 world-readable 可读；0600 私有文件与 0640 group 文件仍不可读）。
  遮盖目标 20 个（`verifiers.py` `_file_cover_targets()` :880、:902–907，另加 `$HOME`），
  有意不遮盖的项为 /usr、/proc、/sys 与运行期 NSS 文件
  （/etc/passwd、/etc/group、/etc/localtime、/etc/nsswitch.conf、/etc/hostname、
  /etc/hosts、/etc/resolv.conf、/etc/machine-id）。
  POSIX 消息队列、System V IPC 等 IPC 对象不在 tmpfs 与残留扫描的覆盖内
  （生产启动参数仍为 `("unshare", "-m", "-n", "-p", "-f")`，无 `"-i"`；
  残留扫描只走 `/tmp`、`/var/tmp`、`/dev/shm`），其跨运行隔离仍 OPEN，
  待 R11 Worker A 的 `artifacts/R11/p1_r8_02_ipc_fix.md` 修复与裁定。
- **标准措辞**：统一后的标准段落见
  `artifacts/R11/tmpfs_wording_canonical.md` §1（逐字引用），三项边界结论见其 §2，
  被更正的旧表述清单见其 §3。`release_decision.md` 顶部已加 `## R11 更新` 一节；
  `artifacts/R10/release_acceptance.md` 的同款保留限制由 Worker D 按 canonical 更正；
  `artifacts/R1/review_package.md` 的 R11 一节由 Worker E 汇总写入
  （Worker C 只提供措辞段落，未直接改该文件）；
  `artifacts/R11/p1_r8_02_ipc_fix.md` 由 Worker A 在写，待其完成终报后另行追加注记。
- **不改变的结论**：本补记只改措辞，不关闭 P1-R8-02，不改变 R10 `FINAL_VERDICT: FAIL`，
  不改变 GitHub 公开上传 NOT APPROVED。本文件 R10 历史章节原文不动。
