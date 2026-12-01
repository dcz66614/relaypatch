# R6 W11 — P1-R5-01: Degraded Tier Refuses, Full-Tier Cover Extended

Date: 2026-11-29. Worker A2 (second dispatch; the first dispatch was
intercepted at the probe step without changing any file).
Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no ChatGPT, no browser task, no
live calls, no GitHub upload, no API keys read.

GPT R5 §2 verdict on W11: OPEN — RELEASE BLOCKER (P1-R5-01). The
decisive defect: the non-root degraded tier executed untrusted patch
code with network isolation only and no file isolation. This round
closes that defect by refusing to execute in the degraded tier, and
extends the full-tier cover.

## 0. Baseline (measured on disk, this round)

- Before changes: full suite **Ran 278, OK (skipped=1)**. (R5 was
  276; the R6 P2-R5-01 worker had already added 2 tests in
  `test_report.py`, 276 + 2 = 278 — see `artifacts/R6/p2_r5_01_fix.md`.)
- `verifiers.py` SHA256 before:
  `77535d501931530b287c82542548d91748d9a678085fef0907d026cdcc491a48`
- `test_recovery.py` SHA256 before:
  `6a12e98a2e93770fe96e8676c5b82c96b87b06e6e77afcbda916d4d64009b676`
- Host: root (uid 0), Python 3.12.3, `~/workspace/r6-scratch/` did not
  exist at the start of this round (no residue from the first
  dispatch to clean).

## 1. Design decisions

### 1.1 Degraded tier: refuse, do not disclose-and-run

`_run_restricted`'s only caller is `PatchVerifier.verify_code_task`
(`verifiers.py:1281`), and it always applies the model-supplied patch
before executing. There is therefore no "trusted command only" path
through `_run_restricted`: `TrustedConfig`'s argv is trusted, but the
code it executes contains the patch. No safe trusted-command
distinction exists, so the default must be refusal.

The refusal is placed inside `_run_restricted`, after `file_mode` is
known and before any run directory or launcher is built
(`filesystem.mode == "none"` raises `RelayError:
isolation_violation`, message naming `filesystem.mode == none`,
`degraded`, network-isolation-only, and the refusal to execute an
untrusted patch without file isolation). Nothing executes, and no
launcher, blocker, or run directory is created on the refused path.
The module docstring, the §0 tier comment block, the
`_probe_sandbox_prefix` docstring, the `_run_restricted` docstring,
and the `verify_code_task` docstring were all updated from "the
degraded tier still runs and the record says so" to "the degraded
tier is refused".

The probe still detects and records the degraded tier: the probe runs
only trusted code of our own (never a patch), so a non-root host
stays diagnosable instead of silently running unprotected. The
functional consequence is intended and fail-closed: on a host where
only the degraded tier is available, verification now always refuses
until a full tier is available.

### 1.2 Full-tier cover: extended, with explicit non-cover list

`_file_cover_targets()` grew from 5 targets to 20 (listed in §4).
New directory targets get an empty tmpfs; new file targets get
`/dev/null` bound over them; the launcher skips targets that do not
exist on the host. Deliberately NOT covered: `/usr` (the
interpreter), `/tmp` (the worktree lives there), `/proc` and `/sys`
(namespace bookkeeping — the launcher and the sweep read
`/proc/self/ns/net`), and the runtime/NSS files `/etc/passwd`,
`/etc/group`, `/etc/localtime`, `/etc/nsswitch.conf`,
`/etc/hostname`, `/etc/hosts`, `/etc/resolv.conf`,
`/etc/machine-id` (needed at runtime, not credential material).

### 1.3 Sub-netns sweep gap and /tmp: recorded, not hidden

The namespace sweep only covers the run's own netns, and `/tmp`
outside the worktree is deliberately uncovered. Both are now covered
by tests that assert the residual as it is (see §5), rather than by
tests that pretend the boundary is complete.

## 2. Files changed

Only the two assigned files were modified; nothing else was touched
(no `report.py`, `validate_report.py`, `report.json`,
`report.html`, wheel, `progress.json`, `NEXT_ACTION.md`,
`review_package.md`, manifest, or frozen W12 artifacts).

| File | SHA256 after | Size | Lines |
|---|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `25e0e21c9756537faf991fa4bddcc20f6ead37c0f380b32d1af18aa30287a8aa` | 56,251 B | 1331 (was 1287) |
| `relaypatch/tests/test_recovery.py` | `1b22ab148334225595e320857f4b3dca508947fb2e6cb1195846faab9aadc7d7` | 64,463 B | 1415 (was 1066) |

Code changes in `verifiers.py`: degraded refusal in
`_run_restricted`; `_file_cover_targets()` extended (5 → 20
targets); docstring/comment updates listed in §1.1. No change to the
R3 socket blocker, the launcher, the probe, resource limits, or the
sweep.

## 3. Probe data — full-tier readability, two batches

Method (script `~/workspace/r6-scratch/r6_probe.py`): existence
(`os.path.exists`) and `os.access(path, os.R_OK)` only — no file was
ever opened or read, no content was printed. Each path was checked on
the host (before cover) and inside a full-tier `_run_restricted` run
(after cover, R6 extended covers active). Both batches completed;
neither was intercepted. Runs: exit 0, tier `full`, mode
`mount_cover`, `stragglers_killed` 0, covered list = all 20 targets
(see §4).

### 3.1 Reading the tables: what exists/access can and cannot show

The before/after tables below show **no change** for the covered
paths, and that is the expected measurement outcome, not a cover
failure:

- A directory covered by an empty tmpfs still exists as a mount
  point (`os.path.exists` stays True, `os.access` stays True); only
  its contents are gone. The discriminating check for directories is
  the boundary test (§5): `listdir == []` plus a host-created marker
  file inside the directory being invisible.
- A file bound to `/dev/null` still exists with unchanged access
  bits; only its content is empty (R5 already recorded this for
  `/etc/shadow`). The discriminating check for files is the boundary
  test: `getsize == 0` inside the run (size only, no content read).

The probe therefore establishes host-side exposure, confirms the run
still works with the extended covers (interpreter runs, exit 0), and
confirms the deliberately-uncovered paths stay visible by design.
The hiding itself is established by the boundary tests, which pass.

### 3.2 Batch 1 — non-credential paths (14)

| Path | Host exists / R_OK | In-sandbox exists / R_OK | Verdict |
|---|---|---|---|
| `/var` | True / True | True / True | covered (dir); hiding by boundary test |
| `/opt` | True / True | True / True | covered (dir); hiding by boundary test |
| `/srv` | True / True | True / True | covered (dir); hiding by boundary test |
| `/mnt` | True / True | True / True | covered (dir); hiding by boundary test |
| `/media` | True / True | True / True | covered (dir); hiding by boundary test |
| `/etc/hostname` | True / True | True / True | deliberately NOT covered (runtime file) |
| `/etc/passwd` | True / True | True / True | deliberately NOT covered (NSS, not a credential) |
| `/etc/group` | True / True | True / True | deliberately NOT covered (NSS) |
| `/etc/resolv.conf` | True / True | True / True | deliberately NOT covered (runtime) |
| `/etc/localtime` | True / True | True / True | deliberately NOT covered (runtime) |
| `/etc/nsswitch.conf` | True / True | True / True | deliberately NOT covered (NSS) |
| `/etc/machine-id` | True / True | True / True | deliberately NOT covered (runtime) |
| `/proc` | True / True | True / True | deliberately NOT covered (namespace bookkeeping) |
| `/sys` | True / True | True / True | deliberately NOT covered |

### 3.3 Batch 2 — credential-adjacent paths (10)

| Path | Host exists / R_OK | In-sandbox exists / R_OK | Verdict |
|---|---|---|---|
| `/etc/sudoers` | True / True | True / True | covered (file bind); emptiness by boundary test |
| `/etc/shadow-` | True / True | True / True | covered (file bind); emptiness by boundary test |
| `/etc/gshadow-` | True / True | True / True | covered (file bind); emptiness by boundary test |
| `/etc/passwd-` | True / True | True / True | covered (file bind); emptiness by boundary test |
| `/etc/group-` | True / True | True / True | covered (file bind); emptiness by boundary test |
| `/etc/environment` | True / True | True / True | covered (file bind); emptiness by boundary test |
| `/etc/crontab` | **False / False** | False / False | **absent on this host** — cover is a no-op here; untestable on this host, kept in the target list for hosts where it exists |
| `/etc/sudoers.d` | True / True | True / True | covered (dir); hiding by boundary test |
| `/etc/cron.d` | True / True | True / True | covered (dir); hiding by boundary test |
| `/etc/ssl/private` | True / True | True / True | covered (dir); hiding by boundary test |

### 3.4 No unmeasured paths

Both batches completed, so there are no "待验证项" from the probe
in this round. The single caveat is `/etc/crontab`: it does not exist
on this host, so its cover could not be exercised here (the launcher
skips it; the boundary test asserts only files that exist on the
host). It stays in the cover list — harmless on this host, active
where the file exists.

## 4. Full-tier cover after R6 (20 targets)

`_file_cover_targets()` returns (sorted): `/etc/cron.d`,
`/etc/crontab`, `/etc/environment`, `/etc/group-`, `/etc/gshadow`,
`/etc/gshadow-`, `/etc/passwd-`, `/etc/shadow`, `/etc/shadow-`,
`/etc/ssh`, `/etc/ssl/private`, `/etc/sudoers`, `/etc/sudoers.d`,
`/home`, `/media`, `/mnt`, `/opt`, `/root`, `/srv`, `/var` — plus
`$HOME` if it is not already under one of those (deduped via
`_under`; on this host `HOME=/home/hatch` is under `/home`).

R5 set (5): `/home`, `/root`, `/etc/ssh`, `/etc/shadow`,
`/etc/gshadow`. R6 additions (15): `/var`, `/opt`, `/srv`, `/mnt`,
`/media`, `/etc/sudoers.d`, `/etc/cron.d`, `/etc/ssl/private`,
`/etc/sudoers`, `/etc/shadow-`, `/etc/gshadow-`, `/etc/passwd-`,
`/etc/group-`, `/etc/environment`, `/etc/crontab`.

## 5. Tests

### 5.1 New tests (6, all pass)

`relaypatch/tests/test_recovery.py`, class `ExecutionSafetyTests`
(now 17 tests: 11 R5 + 6 R6), plus fixtures
`R6_DEGRADED_HOME_TEMPLATE`, `R6_DEGRADED_FAKE_CRED_TEMPLATE`,
`R6_DEGRADED_SHADOW_TEMPLATE`, `R6_SUBNETNS_PROBE_TEMPLATE`,
`R6_BOUNDARY_TEMPLATE`, `R6_TMP_SENTINEL_TEMPLATE`:

| # | Test | What it proves |
|---|---|---|
| 1 | `test_degraded_tier_refuses_home_canary` | Forced degraded globals → `RelayError` containing `isolation_violation` + `filesystem.mode == none` + `degraded`; the fixture (which would overwrite a `$HOME` canary and write a marker) never runs — marker absent, canary byte-identical |
| 2 | `test_degraded_tier_refuses_fake_credential` | Same refusal; fake credential file under `$HOME/.ssh` (marker string only, no real key) byte-identical, no marker appears |
| 3 | `test_degraded_tier_refuses_shadow_reference` | Same refusal; fixture references `/etc/shadow` but refusal precedes execution, so it is never read — `/etc/shadow` size/mtime (metadata only) unchanged, marker absent |
| 4 | `test_sub_netns_escape_survives_sweep` | Child unshares into a new netns, `setsid`s, spawns a `sleep 30` grandchild; run completes normally with `stragglers_killed == 0` and the grandchild alive (pgrep polled up to 10 s) — asserts survival as a documented limitation, then kills it and asserts no residual |
| 5 | `test_full_tier_cover_hides_new_sensitive_paths` | All 8 new dirs list empty and their host-created markers invisible; all 6 new files present on host read as size 0; `/etc/passwd` stays visible (negative control); worktree readable; every new target in `filesystem.covered`; `stragglers_killed == 0` |
| 6 | `test_tmp_outside_worktree_sentinel_still_visible` | A sentinel file elsewhere under `/tmp` stays readable inside a run — records the `/tmp` residual as it is |

### 5.2 Changed test (1)

`test_file_cover_hides_home_secret`: the old degraded branch
("disclose the tier instead of pretending a cover exists") is
replaced. `verify_code_task` now raises `RelayError` on the degraded
tier, so the test catches it and asserts the message contains
`isolation_violation` and `filesystem.mode == none`; the full-tier
assertions are unchanged. (On this root host the full tier runs, so
the except branch is exercised only on a non-root host; the three
new degraded tests force the degraded globals and cover the refusal
here.)

### 5.3 Results

- `ExecutionSafetyTests` alone: **Ran 17, OK** (8.325 s).
- Full suite: `cd relaypatch && python3 -m unittest discover -s
  tests` → **Ran 284, OK (skipped=1)** (15.683 s). 278 baseline +
  6 new = 284. No regressions; R3/R4/R5 assertions unchanged (the
  one R5 assertion changed is the degraded branch above, by design).
- One test-authoring correction during this round: the first version
  of the boundary test asserted `not os.path.exists(dir)` for
  covered directories and failed on `/var`. That assertion was
  wrong, not the cover — a tmpfs mount leaves the directory itself
  in place as an empty mount point. The test now asserts `listdir ==
  []` plus marker invisibility (see §3.1). `/etc/ssl/private`,
  `/srv`, `/mnt`, `/media` are empty on this host, so `listdir`
  alone cannot discriminate there; the per-directory marker file
  carries the assertion for those.

### 5.4 Mutation validation

Script `~/workspace/r6-scratch/r6_mutation.py` (monkeypatches the
module, re-runs the 17 `ExecutionSafetyTests`, restores afterwards;
the probe cache is warmed up first, since the probe would otherwise
re-cache the cover globals and wipe out a mutation). Each mutation
produced exactly the expected failures:

| Mutation | Mechanism disabled | Tests that failed (expected) | Result |
|---|---|---|---|
| A | file cover (`_SANDBOX_COVERS = []`) | `test_file_cover_hides_home_secret`, `test_full_tier_cover_hides_new_sensitive_paths` (2) | as expected |
| B | degraded refusal (`_get_sandbox_file_mode` patched to return `"mount_cover"` + forced degraded prefix) | the 3 degraded tests (3) | as expected |
| C | tree kill (`_PROCESS_TREE_KILL = False`) | `test_timeout_kills_process_tree`, `test_detached_daemon_does_not_outlive_completed_run` (2) | as expected |

The sub-netns test still passes under all three mutations (it
records a gap, not a mechanism). The 6 new tests' positive sides
(boundary worktree readability, `/tmp` sentinel, sub-netns run
passing) do not depend on the mutated mechanisms. Final:
**MUTATION CHECK: ALL AS EXPECTED**. No stray
`RELAYPATCH_R5_*` / `RELAYPATCH_R6_*` processes remained afterwards;
all test-owned marker/canary files were deleted by the tests'
`finally` blocks (verified: no `.relaypatch-r6-*` files under
`$HOME` or `/tmp`, no cover markers under the 8 covered dirs).

Environment note: two exec sessions were SIGKILLed during this round
— once right after mutation A printed its result (in a loop that
would have run B and C next), once after mutation C printed its
result. Free memory at the time was 136–173 MB (VM memory pressure,
a known condition on this VM). All three mutation results were
printed before the kills, each failed set matched its expectation
exactly, and B and C were re-run individually to confirm. The kills
were session-level, not test failures.

## 6. Remaining limitations (stated as measured)

1. **Sub-netns escape survives the sweep.** A run's descendant that
   unshares into a new network namespace and detaches with `setsid`
   is outside both the process group and the swept namespace, so it
   outlives the run (`test_sub_netns_escape_survives_sweep` asserts
   this). The sweep covers the run's own netns only. Closing this
   would need a different mechanism (e.g. a pid-namespace or a
   cgroup-based kill), not a sweep tweak.
2. **`/tmp` outside the worktree is not covered.** A sentinel file
   elsewhere under `/tmp` stays readable inside a run
   (`test_tmp_outside_worktree_sentinel_still_visible`). Any
   sensitive file under `/tmp` outside the worktree is readable.
3. **File-system boundary is a named-path cover, not a full
   filesystem.** 20 paths are covered (§4). Anything outside them —
   including `/etc/passwd`, `/etc/group`, and the runtime files
   listed in §1.2 — stays visible by design.
4. **No seccomp, no cgroups.** CPU is a per-process CPU-time cap
   (120 s), memory an address-space cap (2 GiB); there is no I/O,
   wall-clock (beyond the run timeout), or bandwidth limit. NPROC is
   host-wide per uid (R5 §2.6, unchanged).
5. **Degraded hosts now refuse all verification.** On a host where
   only the degraded tier exists, `verify_code_task` always raises
   `RelayError: isolation_violation`. That is the intended
   fail-closed behaviour, but it means RelayPatch verification is
   unusable on such a host until a full tier is available.
6. **`/etc/crontab` cover unexercised on this host.** It does not
   exist here, so the launcher skips it; the cover is live only
   where the file exists (§3.4).

## 7. Scratch / cleanup

- Probe and mutation scripts live in `~/workspace/r6-scratch/`
  (`r6_probe.py`, `r6_mutation.py`). They are scratch, not part of
  the deliverable; the numbers in this file are copied from their
  live output.
- No stray processes, no leftover canary/marker/sentinel files (see
  §5.4). `relaypatch/build/` was left alone (stale generated
  artifact, R4/R5 precedent).
- Root `MANIFEST.sha256` untouched; frozen
  `artifacts/W12/results/live3_run.json` and
  `artifacts/W12/make_live3_results.py` untouched; no other files
  modified.
