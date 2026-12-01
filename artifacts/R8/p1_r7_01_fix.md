# P1-R7-01 fix — R8, Worker A

P1-R7-01 STATUS: FIXED (pending R8 review)

- **Defect:** under a global root UID mapping (`uid_map 0 → 0`, `pids.max = max`), `RLIMIT_NPROC` does not stop a fork bomb: the R7 mechanism set the limit in `preexec` (before entering the user namespace), where the kernel counts the invoking uid host-wide — and does not enforce the limit at all for real uid 0.
- **Fix:** the untrusted command now runs as a downgraded, non-root uid (inner uid 1000, mapped to the invoking uid + 1) and the process-count limit is applied inside the sandbox, after the downgrade. Per-run cgroup `pids.max` was measured unavailable on this host and was not adopted. Fail-closed is retained: any downgrade/map failure refuses the run.
- **Evidence files:** `relaypatch/relaypatch/verification/verifiers.py`, `relaypatch/tests/test_recovery.py`, `artifacts/W14/release_decision.md` (R8 section + dated W11 corrections). Full-suite result: **298 tests OK (skipped=1)**, `ExecutionSafetyTests` **19/19**.

## §1 GPT's failure (from `artifacts/R2/gpt_r7_verdict.md`, P1-R7-01)

GPT's environment: Linux x86_64, kernel 6.18.57, Python 3.13.5, UID 0, `uid_map 0 → 0`, `/sys/fs/cgroup/pids.max = max`. GPT installed the R7 wheel, called `_run_restricted` with `_RLIMIT_NPROC` temporarily 20, and ran the project's 40-child fork probe:

| | expected | actual |
|---|---|---|
| exit code | 42 | 0 |
| output | FORK_BLOCKED | FORK_ALL_OK |

The run record still reported `max_processes: 20`, but all 40 child processes were created. GPT's retest of `ExecutionSafetyTests` was 17/18, the only failure `test_process_limit_blocks_fork_bomb`; the two new PID-namespace tests still passed. GPT's verdict: FINAL_VERDICT: FAIL; P1-R6-01 CLOSED, P2-R6-02 ACCEPTED, R7 wheel provisional RC ACCEPTED, P1-R7-01 OPEN. Its repair order: (1) per-run cgroup `pids.max`, verifying the pids controller separately from `memory.max`; (2) or downgrade the command to a non-privileged uid that `RLIMIT_NPROC` really limits; (3) if neither mechanism can be established, fail closed when the environment is detected.

## §2 Why the local test passed (the R7 test was an artifact of this host)

Host baseline, measured 2026-11-29 on this VM:

```
id -u: 0
/proc/self/uid_map: 0 131072 65536
kernel: 7.0.0-44-generic
python: 3.12.3
/sys/fs/cgroup/pids.max exists: False
cgroup.controllers: ''
cgroup.subtree_control: ''
RLIMIT_NPROC soft/hard: (27114, 27114)
host uid-0 thread count: 36 (38–44 during the run; 52 in R7)
umask: 0007
/etc/subuid, /etc/subgid: empty
```

This VM's "root" is kuid 131072 in the initial user namespace, **not** true root (kuid 0). The kernel enforces `RLIMIT_NPROC` for kuid 131072, so the R7 test passed here for the wrong reason. Measurements that pin this down (scratch in `~/workspace/r8-scratch/`):

- **E1** (direct, no namespaces, NPROC=20): FORK_BLOCKED with 0 kids — the host count (38) already exceeds 20, so the first fork fails. NPROC *is* enforced here because the invoking kuid is 131072, not INIT_USER.
- **E2** (inside `unshare -U -r -p -f`, NPROC=20 set *inside*): 18 kids then EAGAIN → FORK_BLOCKED, exit 42. Inside a fresh user namespace the count starts near zero.
- **E2b** (NPROC=20 set in preexec *before* unshare, exactly as `_run_restricted` did in R7): `unshare: fork failed: Resource temporarily unavailable`, rc 1 — the host-side `-f` fork fails because the host count exceeds 20. The R7 placement counts host-wide.
- **V-series** (counting experiments, R7 path, 40-child probe):
  - limit set in preexec: limit 59 → blocked at 16 kids; limit 70 → 27 kids; limit 100/200 → all 40 OK. Effective counted base ≈ 41–43 ≈ host uid task count.
  - limit set *inside* the new user namespace (V3/V6, with or without an extra fork level): limit 59 and 45 → all 40 OK; limit 25 → blocked at 23 kids.
  - limit set *before* unshare and inherited across exec (V5): limit 59 → 18 kids; limit 45 → 4 kids (base 41).
  - Conclusion: a limit set before entering the user namespace counts host-wide for the invoking kuid; a limit set inside counts only that namespace's tasks. The R7 "host-wide counting" claim is correct only for the preexec placement, and the exemption for kuid 0 (GPT's host) applies regardless of placement — that is why GPT's probe succeeded.
- Direct re-run of the R7 test this round: `test_process_limit_blocks_fork_bomb` passed alone (limit 59 = count 39 + 20, exit 42, FORK_BLOCKED), confirming the local pass is an artifact of kuid 131072, not of the mechanism being sound for true root.

## §3 Reproduction of GPT's conditions

A literal reproduction (exit 0 / FORK_ALL_OK under a limit of 20 with a root mapping) is **not obtainable on this VM**: true init-namespace root (kuid 0) cannot be obtained from inside it — every nested user namespace maps its inner uid 0 to the invoking uid, which is kuid 131072, and the kernel enforces NPROC for that kuid. What was reproduced, and what it shows:

1. The R7 code path with GPT's limit (20) set in preexec cannot even start the sandbox here (E2b: `unshare: fork failed: Resource temporarily unavailable`, rc 1) — the preexec placement counts host-wide, so a limit below the host's own thread count refuses the run before the probe starts.
2. The V-series shows the limit's counted base is the host uid's task count when set before unshare, and near zero when set inside — i.e. the R7 placement never measured the sandbox's own processes.
3. The R8 mechanism was then verified under GPT's exact *observable* conditions with the prototype (`proto2.py`): uid_map `0 0 1|1000 1 1`, no cgroup pids limit, command uid 1000, NPROC=20 → FORK_BLOCKED, rc 42; NPROC=256 → FORK_ALL_OK, rc 0. The same conditions are now asserted by the new regression test (§8) against the production code path.
4. The fix's correctness for GPT's true-root host follows by construction: the command runs as inner uid 1000 (a non-root uid in the sandbox user namespace), and the kernel enforces `RLIMIT_NPROC` for non-root uids regardless of the outer mapping. This is stated as a construction argument, not as a literal true-root run here — see §12.

## §4 pids controller availability (GPT's option 1) — NOT available on this VM

Re-measured 2026-11-29 (fresh run; the C-series below was first measured earlier this round with the same results):

```
$ cat /sys/fs/cgroup/cgroup.controllers
(empty)
$ cat /sys/fs/cgroup/cgroup.subtree_control
(empty)
$ ls /sys/fs/cgroup/pids.max
(no such file)
$ echo +pids > /sys/fs/cgroup/cgroup.subtree_control
rc 1, stderr: sh: 1: echo: echo: I/O error
$ mkdir -p /sys/fs/cgroup/rp-r8-ev && echo 20 > /sys/fs/cgroup/rp-r8-ev/pids.max
rc 2, stderr: sh: 1: cannot create /sys/fs/cgroup/rp-r8-ev/pids.max: Permission denied
$ rmdir /sys/fs/cgroup/rp-r8-ev
rc 0
```

Earlier C-series (same round, same conclusions): creating the child cgroup works, but writing `pids.max` fails with Permission denied (the file does not exist in the new cgroup); `+memory` also fails; moving the shell via `cgroup.procs` works; mounting a fresh cgroup2 inside a user namespace without a cgroup namespace fails (permission denied); with `-C` (new cgroup namespace) the mount succeeds but `cgroup.controllers` is still empty; the leftover test cgroup was gone by cleanup time (no residue).

Conclusion: per-run cgroup `pids.max` cannot be established on this VM by any route tried. GPT's host had `pids.max = max` at the cgroup root, so the controller exists there, but a child-cgroup mechanism is not verifiable from here and not portable. The downgrade (GPT's option 2) is therefore the chosen mechanism; fail-closed remains the backstop.

## §5 Chosen mechanism — downgrade + in-sandbox NPROC

### 5.1 Two-line outer user-namespace map via a trusted bootstrap

A Python bootstrap script (`_BOOTSTRAP_SOURCE` in `verifiers.py`) is run as `python3 -S bootstrap.py --full|--degraded -- <unshare…>`.

- **Full tier:** the bootstrap forks a child that creates the user namespace, signals ready over a pipe, the bootstrap parent writes setgroups `"deny"` + uid_map `0 <uid> 1\n1000 <uid+1> 1` + gid_map `0 <gid> 1\n1000 <gid+1> 1` (single `os.write` each), then signals go; the child execs the unshare prefix (without `-U`); the bootstrap waits and exits with the child's status (128+signal). Map failure prints `relaypatch-sandbox-setup-failed: …` and exits 125 without exec'ing. The bootstrap reads the downgrade uid from `$RELAYPATCH_DOWNGRADE_UID` and uses `select` with a 30 s timeout on the ready pipe (kills the child on timeout).
- **Degraded tier:** the bootstrap execs the prefix directly (the prefix carries `-U`, creating the user namespace in-process).

Dead ends found first (recorded so the next worker does not retry them):

- **D1:** `unshare --map-users=0,0,1 --map-users=1000,1,1` fails — it shells out to `newuidmap`, which refuses (`uid range [1-2) -> [1000-1001) not allowed`) because `/etc/subuid` is empty. Same for outer 1000.
- **D6:** a nested user namespace whose parent writes the map via the host pid from `/proc/self/status` NSpid: setgroups `"deny"` write OK, but uid_map/gid_map write of `0 0 1\n1000 1 1\n` fails EPERM — the sandbox namespace only maps uid 0, so parent-namespace uid 1 has no kuid mapping and cannot be a map target.
- **T1:** a child that does `os.unshare(CLONE_NEWUSER)` then writes its own two-line uid_map fails EPERM (it loses parent-namespace CAP_SETUID after unsharing). Confirmed in both plain-fork and Popen-preexec forms.
- **Rewrite test (`t_rewrite.py`):** after a child self-writes single-line map `0 0 1`, a privileged parent CANNOT rewrite it to two lines (EPERM for both uid_map and gid_map). The map must be written exactly once, by the parent, before the child proceeds.
- **Blocking-preexec deadlock (`proto.py`, abandoned):** a preexec_fn that blocks on a pipe deadlocks against Popen's own error pipe, which only closes after preexec returns and exec happens.

Prototype v2 (`proto2.py`, the bootstrap design) — all three cases pass:

- **P1** full tier, NPROC=20: uid_map `0 0 1|1000 1 1`, UID 1000, PIDSMAX ABSENT, FORK_BLOCKED, rc 42 — GPT's exact condition (root mapping, no cgroup limit) with the fork blocked.
- **P2** full tier, NPROC=256: UID 1000, FORK_ALL_OK, rc 0.
- **P3** degraded tier: initially failed (`unshare: unshare failed: Operation not permitted`) because an unmapped uid loses creator capabilities across an exec; fixed by having the bootstrap exec the CLI directly for degraded (the CLI carries `-U`, creating the user namespace in-process). After fix: UID 65534, uid_map empty, FORK_ALL_OK, rc 0 (degraded has no limits, as before; it is refused before execution by `_run_restricted`).

### 5.2 Launcher downgrade + in-launcher NPROC

In `_LAUNCHER_SOURCE`'s child branch: when `$RELAYPATCH_DOWNGRADE_UID` is set, the forked child does `setgid(uid)` then `setuid(uid)`; when `$RELAYPATCH_RLIMIT_NPROC` is set, it applies `RLIMIT_NPROC` (clamped to the hard limit, like preexec does for other limits) before exec. Either failure prints `relaypatch-sandbox-setup-failed: …` and `_exit(125)`. NPROC is deliberately **not** set in preexec any more (it counts host-wide there and is unenforced for root); CPU/AS/NOFILE stay in `_restricted_preexec` (setsid + three limits, NPROC line removed).

### 5.3 Prefixes, constants, probe

- New prefix candidates: full `("unshare", "-m", "-n", "-p", "-f")`, degraded `("unshare", "-U", "-n", "-p", "-f")`. Full tier still detected by `"-m" in candidate`.
- New module constant `_DOWNGRADE_UID = 1000` (None disables the downgrade — see §6) and `_CLONE_NEWUSER = 0x10000000`. Helpers `_popen_sandbox(run_argv, env, cwd)` and `_sandbox_argv(prefix, bootstrap, launcher, covers, argv, full_tier)`.
- Probe (`_probe_sandbox_prefix`): now uses `_popen_sandbox` + `_sandbox_argv` (Popen + communicate, 30 s timeout, kill on timeout) instead of `subprocess.run`; the full-tier probe sets `RELAYPATCH_DOWNGRADE_UID` and `RELAYPATCH_RLIMIT_NPROC` in the env; probe code (`_SANDBOX_PROBE_CODE`) now also prints `UID <uid>` and the full tier requires `UID 1000` in stdout; the marker file is pre-created empty with mode 0666 and probe_dir chmod 0755 (the downgraded/overflow probe cannot create a file in a root-owned 0700 dir); fallback to degraded only when stderr names the map (`uid_map`, `unshare user`, or `setup-failed: map:`) — any other full-tier failure returns None outright. Catches `(OSError, subprocess.SubprocessError, RelayError)`.
- Permissions for the downgraded command (`_run_restricted`): run_dir chmod 0755; `sitecustomize.py`, `launcher.py`, `bootstrap.py` chmod 0644 after writing (this host's umask 0007 would otherwise make them 0660 and unreadable by uid 1000 — see §11); the worktree (cwd) is handed over by `_prepare_worktree_for_downgrade` (recursive chown to invoking uid + 1, dirs 0755, files 0644, symlinks skipped; RelayError on failure) and restored by `_restore_worktree_owner` (best effort) in the `finally` (and on prepare failure). `_downgrade_outer_uid()` returns `os.getuid() + 1`. Env vars `RELAYPATCH_DOWNGRADE_UID` / `RELAYPATCH_RLIMIT_NPROC` are set from the module constants when not None.
- Doc updates in `verifiers.py`: module docstring (bootstrap + NPROC-after-downgrade; cgroup pids measured unavailable); big comment block (two-tier paragraph rewritten for the two-line map; resource-limits paragraph rewritten correcting the host-wide claim and explaining both reasons NPROC placement is load-bearing; cgroup paragraph extended with the R8 pids re-measurement); launcher comment (R8 downgrade paragraph; corrected the stale "launcher runs under the run's own RLIMIT_NPROC" sentence); `_restricted_preexec` docstring; `_read_netns_id` docstring (the `/proc/<pid>/ns/net` fallback is now dead for the bootstrap path — the file is the only live source); `_terminate_process_tree` docstring (killpg hits bootstrap + unshare + launcher + command); `verify_code_task` docstring (the command runs as a non-root uid).

Verified: no "whole-tree" wording in `verifiers.py` (check 20 safe on that point); syntax OK; import OK.

## §6 Downgrade vs fail-closed determination

- **Downgrade is the mechanism** (GPT's option 2): it is established and verified (§3, §5, §8–§10). The command runs as inner uid 1000, a non-root uid the kernel's `RLIMIT_NPROC` applies to.
- **Fail-closed is the backstop, not the mechanism:** any downgrade/map failure refuses the run with RelayError and never runs unisolated. Verified live: with `_DOWNGRADE_UID = None`, the full-tier probe cannot establish the downgrade (the bootstrap requires the downgrade uid and exits 125 with `relaypatch-sandbox-setup-failed: bad downgrade uid`), the probe returns no candidate, and `_run_restricted` raises `RelayError: isolation_violation: restricted execution environment unavailable (sandbox could not be built: unshare user+net namespace); refusing to run untrusted code unisolated` — the run never executes (§10, mutation b). The same refusal applies to any map/write failure in the bootstrap.
- **Cgroup pids.max is not the mechanism** (§4): unavailable on this host by every route tried, and not verifiable from here on GPT's host either.

## §7 Code changes (`verifiers.py`)

All changes are in `relaypatch/relaypatch/verification/verifiers.py` (the stale `relaypatch/build/lib/...` copy was left alone, per R7 precedent). Summary: `_BOOTSTRAP_SOURCE` (new), `_LAUNCHER_SOURCE` child branch (downgrade + NPROC), `_restricted_preexec` (NPROC line removed), `_probe_sandbox_prefix` (Popen + downgrade env + UID assertion + 0644/0666/0755 modes + narrow degraded fallback), `_run_restricted` (bootstrap in argv, run_dir 0755, 0644 file modes, worktree chown/restore, env vars), `_prepare_worktree_for_downgrade` / `_restore_worktree_owner` / `_downgrade_outer_uid` (new), `_popen_sandbox` / `_sandbox_argv` (new), `_DOWNGRADE_UID = 1000` / `_CLONE_NEWUSER` (new constants), docstrings/comments (§5.3). SHA256 and size in §13.

## §8 Test changes (`test_recovery.py`)

- **New regression test** `test_process_limit_blocks_fork_bomb_under_root_uid_mapping`, with new probe template `R8_FORK_PROBE`: the probe prints the sandbox uid_map, the command uid, the pids.max state, and the 40-fork result. It asserts: exit 42, `FORK_BLOCKED`, uid_map first line `0 0 1` (the root mapping), command uid equals `verifiers_module._DOWNGRADE_UID` (1000), pids.max is `max` or absent (no per-run cgroup limit is doing the work), `max_processes == 20`. It genuinely exercises the root-mapped environment (the probe runs through the production `_run_restricted` path), not just the local ordinary environment. The uid assertion is what makes the test catch a downgrade regression on this VM: this host's invoking uid is a mapped kuid, so the fork assertion alone would still pass here even without the downgrade (the host limit was enforced for that kuid) — on GPT's true-root host the fork assertion would fail too. (With `_DOWNGRADE_UID` disabled outright, the run is refused instead — the bootstrap requires the downgrade uid and `_run_restricted` fails closed — so the test fails that way; see §10.)
- **`test_process_limit_blocks_fork_bomb`**: the host calibration is gone — a plain limit of 20 (was: host task count + 20 ≈ 59–64), asserting exit 42, `FORK_BLOCKED`, `max_processes == 20`. The `_uid_task_count()` helper was removed (it was only used there).
- **Sub-netns tests** (`test_sub_netns_escape_is_killed_on_normal_exit`, `test_sub_netns_escape_is_killed_on_timeout`): the escape shape changed with the downgrade — the command has no CAP_SYS_ADMIN in the sandbox user namespace, so it can no longer create a nested network namespace at all. Measured inside the sandbox as uid 1000: `os.unshare(CLONE_NEWNET)` → `PermissionError [Errno 1] Operation not permitted`; `unshare -U -r -- true` → `write failed /proc/self/uid_map: Operation not permitted` (apparmor blocks the map write for an unprivileged uid, so a nested userns stays unmapped at 65534 and cannot create a netns either); `unshare -U -- true` → rc 0 (the nested userns itself can be created, but without a map it grants no capabilities). The probe (`R7_SUBNETNS_PROBE_TEMPLATE`) now tries the netns unshare in the main probe and prints `NETNS_DENIED` (asserted by both tests), and the child only detaches with setsid and spawns the grandchild. The escape is therefore closed twice — the netns primitive is unavailable to the command, and a setsid-detached descendant is still killed by the PID namespace — and the tests prove both halves. The probe's prints use `flush=True` so the timeout case (killed at 2 s, before the 30 s sleep ends) still leaves `NETNS_DENIED` in the captured stdout (Python buffers stdout on a pipe; without the flush the timeout test saw empty stdout).
- **`test_tmp_outside_worktree_sentinel_still_visible`**: the /tmp sentinel is now chmod 0644 after creation — the downgraded command can only read world-readable files outside the worktree, so the sentinel must be world-readable (this host's umask 0007 would otherwise make it 0660 root-owned) for the test to keep testing the intended property (that /tmp is not covered) rather than the downgrade's file access.
- **Class docstring**: an R8 paragraph was added (downgrade, plain limit of 20, new regression test, the two downgrade consequences above).
- **`test_recovery.py:221` wording (R7 §9.6 item)**: the comment's old whole-tree termination wording was replaced with PID-namespace termination wording. After the fix, `grep -rn "whole-tree\|whole tree\|whole_tree"` over `test_recovery.py` and `verifiers.py` returns no matches.

## §9 Full-suite results

Measured 2026-11-29, after all code and test changes:

```
$ cd relaypatch && python3 -m unittest tests.test_recovery.ExecutionSafetyTests
Ran 19 tests in 12.581s
OK

$ cd relaypatch && python3 -m unittest discover -s tests
Ran 298 tests in 21.034s
OK (skipped=1)
```

R7 baseline was 297 OK (skipped=1); the +1 is the new R8 regression test. The two `{"status": "ERROR", ...}` JSON lines printed after the suite are from CLI demo fixtures, not test failures (the suite reports OK).

W13 validator (read-only run, Worker B's file — not modified):

```
$ python3 artifacts/W13/validate_report.py
...
PASS w11_status_consistent_with_evidence — P1-R6-01 path (a) consistent; outcome: PID namespace kills all descendants on PID 1 exit; verified normal + timeout
ALL CHECKS PASSED
```

Run twice: once before and once after the `release_decision.md` edits (see §13); both runs pass all checks, including check 20.

## §10 Mutation checks

**(a) `_RLIMIT_NPROC = None` (no limit passed to the launcher)** — the R8 probe run through the production path:

```
UIDMAP 0 0 1 | 1000 1 1 / UID 1000 / PIDSMAX absent PermissionError / FORK_ALL_OK
exit: 0
```

Forks are **not** blocked (exit 0 / FORK_ALL_OK) — the test's exit-42 / FORK_BLOCKED assertions would fail. The limit is load-bearing.

**(b) `_DOWNGRADE_UID = None` (downgrade disabled)** — the new test itself, run with the constant patched:

```
relaypatch.canonical.RelayError: isolation_violation: restricted execution environment unavailable
  (sandbox could not be built: unshare user+net namespace); refusing to run untrusted code unisolated
Ran 1 test in 0.064s
FAILED (errors=1)
```

The test fails: the run is refused before execution (fail-closed, §6), so it never produces exit 42 / UID 1000.

## §11 Side effects found and fixed during this round

1. **Run-dir file modes (umask 0007):** `sitecustomize.py` written by `_run_restricted` was 0660 root-owned, so the downgraded command's Python could not read it at startup (`PermissionError: [Errno 13] Permission denied: '/tmp/relaypatch-sandbox-…/sitecustomize.py'`), and the /tmp sentinel was likewise 0660. Fixed by chmod 0644 after writing `sitecustomize.py`, `launcher.py`, `bootstrap.py` in `_run_restricted` and in the probe (launcher/bootstrap), and chmod 0644 on the test's /tmp sentinel (§8).
2. **Sub-netns probe shape:** the R7 probe's child did `os.unshare(CLONE_NEWNET)` directly, which the downgraded uid cannot do (EPERM), so the grandchild never started and the proof file was missing (`AssertionError: grandchild never started (proof file missing)`). Root cause confirmed by measurement (§8), not assumed: the child died at the unshare, before spawning the grandchild. Fixed by the probe re-shape in §8.
3. **Stdout buffering on the timeout path:** the timeout sub-netns test saw empty `run["stdout"]` because the probe was SIGKILLed while its prints were still buffered. Fixed with `flush=True` (§8).

## §12 Remaining limitations

1. **Verified on this VM's kuid-131072 host and by construction for GPT's kuid-0 host, not by a literal true-root run here.** True init-namespace root cannot be obtained from inside this VM (§3). The R8 regression test verifies the mechanism (root mapping + no cgroup limit + downgraded uid + fork blocked) through the production path; the claim that the same uid is non-root on GPT's host follows from the kernel rule (NPROC is enforced for non-root uids) and the map construction (inner 1000 maps to a non-zero outer uid).
2. **Command runs as a non-root uid**, so it can only read world-readable files outside the worktree (the /tmp sentinel test was adjusted for this; §8). This is a tightening, not a loosening, of the sandbox.
3. **Worktree ownership is changed during the run:** the worktree is chown'd to the downgrade uid (invoking uid + 1) for the run and restored afterwards (best effort). A crash between the two leaves the worktree owned by the downgrade uid; the restore is best-effort, not guaranteed.
4. **No cgroup:** per-run cgroup `pids.max` is unavailable on this host (§4). The process-count limit is enforced by `RLIMIT_NPROC` for the downgraded uid only; there is no second, cgroup-level limit.
5. **Nested network namespaces are no longer creatable by the command** (no CAP_SYS_ADMIN in the sandbox user namespace). This closes the R6 escape primitive at creation (§8); it also means a command that legitimately needs to create a nested netns cannot do so inside a run.
6. **/tmp outside the worktree is still visible if world-readable** (documented limitation, unchanged; the sentinel test still asserts it).
7. **PID-namespace guarantee is per run**, not per host (unchanged from R7): it does not clean up residuals from earlier crashed runs, and processes that did not fork into the run are out of scope.
8. **The degraded tier still has no limits** (unchanged): it is refused before execution by `_run_restricted`; if a host ever fell back to it, the run would not happen.

## §13 Files changed (SHA256, sizes — measured after the final edit)

| file | SHA256 | size (bytes) |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `b860cdb7496823aac16b976776dc4151ed83ba59e87d64141112fd56f2452fb8` | 83,864 |
| `relaypatch/tests/test_recovery.py` | `11e387c3d9e15850529bccd9005e9ea60b12bf18a12cb3bd38ce465992bc852b` | 75,117 |
| `artifacts/W14/release_decision.md` | `5cfd5898d46ef1633c8c38b77582d13aa409d4f98ede9525fc068be1f6ecf70d` | 27,571 |
| `artifacts/R8/p1_r7_01_fix.md` | (this file; hash in the final report) | — |

`artifacts/W14/release_decision.md` changes: a dated `## R8 更新（2026-11-29）` section added at the top (the `## R7 更新` section and R5/R4/R3 history untouched); the W11 paragraph in "决定（R4 改写）" and the W11 bullet in "局限与待办" each gained a dated R8 correction. Check-20 phrases are preserved: `/tmp 外部工作树可读`, `/etc/crontab 未行使`, `degraded 宿主拒绝全部验证`, `覆盖全部后代进程`, `W11 全部执行安全性质 NOT CLOSED`, `P1-R6-01`, `子 netns` — and the W13 validator passes after the edits (§9).

Frozen / untouched files, verified unchanged by SHA256 after the work:

| file | SHA256 |
|---|---|
| `MANIFEST.sha256` | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` |
| `artifacts/W12/results/live3_run.json` | `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa` |
| `artifacts/W12/make_live3_results.py` | `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180` |
| `artifacts/W13/validate_report.py` | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` |
| `artifacts/W13/report_validation.json` | `3e61b3cc2d015d7677ee31745bfd51ea8dc8846bf43a59bcee9dd3fc82e5e7fe` |
| `artifacts/R1/review_package.md` | `28ceb170b718fbae7bde908f76624d56df86c39bd8d4b791c4ba31c52149df8c` |
| `tasks/progress.json` | `3334f3d9297b9724ec117183854746d617193ccc14e76f1dee6568b683c1c34e` |
| `tasks/NEXT_ACTION.md` | `bfad4da5bda4d55b55128449e287d4bafe097f2d2f2733afed5a28baa18833cf` |

Not touched: `~/MEMORY.md`. No model calls, no ChatGPT, no browser tasks, no live calls, no GitHub upload, no API keys read. All work offline.
