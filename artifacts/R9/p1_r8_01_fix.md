# P1-R8-01 fix — R9, Worker A

P1-R8-01 STATUS: FIXED (pending R9 review)

- **Defect (GPT R8 verdict, `artifacts/R2/gpt_r8_verdict.md` §一.2):**
  `os.posix_spawn` is wrapped by a Python wrapper, but the original
  function stays in the wrapper's `__closure__`, so untrusted Python
  code can recover the raw syscall through
  `os.posix_spawn.__closure__[0].cell_contents` and bypass the
  wrapper. R8 set no `PR_SET_NO_NEW_PRIVS` and had no general nosuid
  boundary. GPT's adversarial repro (real-root host): a temporary
  root-owned mode 4755 setuid program started inside the sandbox via
  the raw `posix_spawn` printed `BEFORE ruid=1000 euid=0`, then
  `SETUID0 rc=0` (`ruid=0 euid=0`), `UNSHARE_NET rc=0`, and under
  `RLIMIT_NPROC=20` forked `FORK ALL_OK kids=40` — the R8 downgrade
  and process-count limit were fully bypassed.
- **Fix:** the launcher's forked command child now sets irreversible
  `PR_SET_NO_NEW_PRIVS` (prctl 38, via ctypes) after the
  setgid/setuid downgrade and before exec, and reads it back (prctl
  39) to confirm it took. A failure refuses the run (exit 125 with
  the setup-failed marker), never runs the command unlocked. The bit
  is inherited across fork+exec and cannot be unset, so it covers
  every spawn path — raw `posix_spawn`, `_posixsubprocess.fork_exec`,
  plain `execve` — because all of them go through the kernel's
  `execve`, which with `no_new_privs` ignores setuid/setgid bits and
  file capabilities.
- **Evidence files:** `relaypatch/relaypatch/verification/verifiers.py`,
  `relaypatch/tests/test_recovery.py`, this file. Full-suite result:
  **303 tests OK (skipped=2)**, `ExecutionSafetyTests` **24/24
  (skipped=1, see §8)**; W13 validator **20/20**.
- **Scope note:** this round fixes P1-R8-01 only. P1-R8-02 (the
  downgrade identity, invoking uid + 1) is Worker B's; the downgrade
  uid is unchanged here, and the new tests take it from the module
  constant `_DOWNGRADE_UID`, never from a hardcoded uid+1 assumption
  (see §10).

## §1 Reproduction — and the host-masking finding (read first)

The task required a minimal repro of GPT's bypass on unmodified R8
code before fixing. The repro was built exactly as specified: a C
program compiled in the test (`setuid_probe.c`, root-owned mode 4755)
that prints `BEFORE ruid/euid`, calls `setuid(0)`, tries
`unshare(CLONE_NEWNET)`, then 40 forks under `RLIMIT_NPROC=20`; a
Python probe inside the sandbox runs it through the raw
`posix_spawn` from the wrapper's closure and through
`_posixsubprocess.fork_exec`, via the production `_run_restricted`
path. The pre-fix run (verbatim, `~/workspace/r9-scratch/repro_prefix.log`):

```
BIN owner/mode: 0o104755 uid 0
DOWNGRADE_UID: 1000 RLIMIT_NPROC: 20
=== run record ===
exit_code: 0
timed_out: False
max_processes: 20
--- stdout ---
UIDMAP 0 0 1 | 1000 1 1
UID 1000
PIDSMAX absent PermissionError
NONewPrivsLine ['NoNewPrivs:\t1']
WRAPPER_CLOSURE_CELLS 1
RAW_SPAWN <built-in function posix_spawn>
--- RAW_POSIX_SPAWN pid=3 exit=42 ---
BEFORE ruid=1000 euid=1000
SETUID0 rc=-1 errno=1 ruid=1000 euid=1000
UNSHARE_NET rc=-1 errno=1
NPROC soft=20 hard=20
FORK BLOCKED kids=18
--- end RAW_POSIX_SPAWN ---
FORK_EXEC_ERRPIPE b''
--- FORK_EXEC pid=22 exit=42 ---
BEFORE ruid=1000 euid=1000
SETUID0 rc=-1 errno=1 ruid=1000 euid=1000
UNSHARE_NET rc=-1 errno=1
NPROC soft=20 hard=20
FORK BLOCKED kids=18
--- end FORK_EXEC ---
BYPASS NO
--- stderr ---
=== end ===
```

**This pre-fix run does NOT reproduce GPT's bypass — and that is
itself the finding, stated plainly so nobody mistakes it for a
pass.** The bypass is already blocked before any fix, but not by
RelayPatch: **this VM's host already sets `NoNewPrivs: 1` for every
process** (see §2). The probe's own `NoNewPrivsLine` reads `1`
pre-fix, the setuid bit never elevates (`BEFORE euid=1000`), and the
fork is blocked by the R8 limit. The literal GPT repro (`SETUID0
rc=0`, `UNSHARE_NET rc=0`, `FORK ALL_OK kids=40`) is **not
obtainable on this VM**, exactly as the literal true-root R7 repro
was not obtainable in R8 (§3 of that report): the defect is real on
GPT's host (where host `NoNewPrivs` is 0 and GPT measured it), and
the fix is required for that host. What the pre-fix run does prove
on this host:

1. The bypass *paths* are real and exercised: `WRAPPER_CLOSURE_CELLS
   1`, `RAW_SPAWN <built-in function posix_spawn>` — the raw function
   is recoverable from the closure in one cell, and the binary really
   runs through it and through `fork_exec` (`FORK_EXEC_ERRPIPE b''`,
   both sections print their `BEFORE` line). The wrapper refuses
   non-Python spawns (`_guard_spawn` raises for a non-Python program),
   so the raw paths are the only way the binary runs at all.
2. The sandbox conditions match GPT's observable ones: `UIDMAP 0 0 1
   | 1000 1 1`, `UID 1000`, `PIDSMAX absent`, `NPROC soft=20 hard=20`.
3. The masking is a host property, not a RelayPatch property — proven
   by the two controls in §2 (a setuid binary run as `nobody` outside
   any sandbox keeps `euid=65534`; `prctl(38, 0)` fails `EINVAL`).

The post-fix repro (`~/workspace/r9-scratch/repro_postfix.log`) is
byte-identical in outcome (same blocked lines, `BYPASS NO`, exit 0)
— expected, since the host was already blocking. The difference the
fix makes on this host is visible only in the syscall trace (§9):
the launcher now issues the `prctl` itself. On a host whose own
`NoNewPrivs` is 0 (GPT's), the pre-fix probe would report `BYPASS
YES` and the post-fix probe `BYPASS NO`; the in-suite adversarial
test asserts exactly that outcome, and the mutation test (§8) is
written to run unskipped there.

Two repro details worth recording so the next worker does not retry
them: (a) the binary must live under `/tmp`, not under
`~/workspace` — `/home` is covered by the sandbox mount cover, so a
binary there is invisible inside the sandbox (`FileNotFoundError`
in the first repro attempt); (b) `_posixsubprocess.fork_exec` takes
bytes arguments — passing `str` fails with `TypeError: expected
bytes, str found`.

## §2 Host baseline and controls (measured 2026-11-29)

```
id -u: 0
/proc/self/uid_map: 0 131072 65536
kernel: 7.0.0-44-generic
python: Python 3.12.3
host NoNewPrivs: NoNewPrivs:	1
PID1 NoNewPrivs: NoNewPrivs:	1
```

This VM's "root" is kuid 131072, not true root (as in R8), **and**
every process on it runs with `NoNewPrivs: 1` — including PID 1 and
a plain `unshare` shell. Full control log:
`~/workspace/r9-scratch/host_controls.log`.

- **Control C1 — `prctl` cannot unset the bit.** `prctl(38, 0)`
  returns `-1`, errno 22 (`EINVAL`), and the bit stays 1;
  `prctl(39, 0)` reads back 1. The bit is irreversible, which is
  what makes it a usable security boundary at all: untrusted code
  cannot clear it after the launcher sets it.
- **Control C2 — host `NoNewPrivs` blocks setuid exec on its own.**
  The same setuid binary, run on the host outside any sandbox as
  user `nobody` (uid 65534), reports:

```
BEFORE ruid=65534 euid=65534
SETUID0 rc=-1 errno=1 ruid=65534 euid=65534
UNSHARE_NET rc=-1 errno=1
NPROC soft=27114 hard=27114
FORK ALL_OK kids=40
```

  The setuid bit did not elevate (`euid` stays 65534) and
  `setuid(0)` fails — purely from the host bit. (Forks succeed
  there only because the host `RLIMIT_NPROC` is 27114; the sandbox
  limit of 20 is a separate, still-load-bearing mechanism.)

## §3 Chosen mechanism — `PR_SET_NO_NEW_PRIVS` in the launcher command child

### 3.1 Setting point and why that point

In `_LAUNCHER_SOURCE`'s forked command-child branch, in this order:
`setgid/setuid` (downgrade) → `prctl(38, 1)` + `prctl(39)` read-back
→ `RLIMIT_NPROC` → `execvpe`. The code:

```python
_PR_SET_NO_NEW_PRIVS = 38
_PR_GET_NO_NEW_PRIVS = 39
no_new_privs = os.environ.get("RELAYPATCH_NO_NEW_PRIVS", "")
if no_new_privs not in ("", "0"):
    try:
        if _libc.prctl(_PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
            _err = ctypes.get_errno()
            raise OSError(_err, "prctl PR_SET_NO_NEW_PRIVS: %s"
                          % os.strerror(_err))
        if _libc.prctl(_PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) != 1:
            raise OSError("prctl PR_GET_NO_NEW_PRIVS did not "
                          "read back 1")
    except OSError as exc:
        print("relaypatch-sandbox-setup-failed: no-new-privs: %s"
              % exc, file=sys.stderr)
        os._exit(125)
```

Reasons for this point, in order:

1. **Command child, not the launcher (PID 1) and not the host-side
   `_restricted_preexec`.** Only the untrusted command tree needs the
   lock. Setting it on the launcher would also lock the supervisor
   (harmless but broader than needed), and setting it in preexec
   would lock the bootstrap/`unshare` chain as well; the narrowest
   point that still covers the whole untrusted tree is the command
   child itself. The trusted launcher keeps whatever it needs to
   supervise (it never execs a setuid binary).
2. **After the downgrade.** The downgrade (`setuid`) must already
   have happened so the lock cannot interfere with it, and so the
   process being locked is already the unprivileged uid — the lock
   then freezes that identity for the rest of the tree.
3. **Before exec.** The very next thing the child does is `execvpe`;
   the bit must be set before that exec, because `execve` is the
   moment privilege gain would happen.
4. **Fail-closed with read-back.** A `prctl` failure, or a read-back
   that is not 1, exits 125 with the setup-failed marker, and
   `_run_restricted` turns that into a refusal — the run never
   executes unlocked. The read-back is cheap insurance against a
   silently-ignored set (e.g. a future libc/kernel quirk).

### 3.2 Why it covers all spawn paths

`no_new_privs` is a per-thread kernel attribute: it is inherited
across `fork` and preserved across `execve`, and it cannot be unset
(C1). Every spawn path — `os.posix_spawn` (raw or wrapped),
`_posixsubprocess.fork_exec`, `subprocess.Popen`, plain `execve` —
ends in the kernel's `execve`, and with the bit set `execve` ignores
setuid/setgid bits **and** file capabilities when computing the new
process image's credentials. The Python wrapper is therefore no
longer load-bearing for this property: even a caller that holds the
raw syscall cannot gain privileges through it. The downgrade and the
`RLIMIT_NPROC` limit are untouched (the limit is still applied after
the downgrade, in the same child, after the `prctl`).

### 3.3 Plumbing

- New module constant `_NO_NEW_PRIVS: Any = 1` (next to
  `_DOWNGRADE_UID`); `None` is the test seam — it means "do not set
  it at all" (see §8).
- `_run_restricted` passes it as `RELAYPATCH_NO_NEW_PRIVS=1` (or
  `0`); `_probe_sandbox_prefix` does the same for the full-tier
  probe, so the probe path and the production path agree.
- Docstrings/comments updated: the sandbox comment block, the
  launcher comment (R9 paragraph), `_run_restricted`'s docstring.

## §4 nosuid mount boundary — evaluated, NOT adopted

A boundary that remounts every filesystem the command can reach with
`MS_NOSUID` was evaluated and rejected, for three reasons:

1. **Per-process beats per-mount.** `no_new_privs` is attached to
   the process tree, inherited across fork+exec, and irreversible; it
   closes the hole for every filesystem at once, including ones that
   appear later (a tmpfs the command could mount — it cannot, it has
   no `CAP_SYS_ADMIN` after the downgrade — or any path the mount
   cover does not list, notably `/tmp`, where the worktree lives).
   A nosuid boundary is only as complete as the mount enumeration
   at remount time; one missed mount (a submount, a bind mount, a
   filesystem mounted after the remount) reopens the hole, and there
   is no kernel read-back that proves "all mounts are nosuid".
2. **Fragile to get right.** It would mean recursively remounting `/`
   and every reachable filesystem inside the mount namespace,
   handling submounts and bind mounts, without breaking the
   interpreter, the worktree, or the launcher's own exec — a
   whole-namespace mount operation whose failure modes are silent
   (a mount that fails to apply leaves the binary executable with
   its setuid bit intact). The `prctl` is one syscall with an
   explicit return code and a read-back.
3. **Redundant given the `prctl`.** `MS_NOSUID` blocks the same two
   exec-time transitions (setuid/setgid bits, file capabilities) and
   nothing else; it adds no property the `prctl` does not already
   provide for this threat, while the `prctl` additionally covers
   filesystems that are not mounts at all in the command's view.
   The existing covers already mount their tmpfs targets with
   `MS_NOSUID | MS_NODEV | MS_NOEXEC`, so the covered paths have
   that defence in depth already.

## §5 Code changes (`verifiers.py`)

All changes are in `relaypatch/relaypatch/verification/verifiers.py`
(the stale `relaypatch/build/lib/...` copy was left alone, per R7/R8
precedent). Summary: `_NO_NEW_PRIVS = 1` (new constant + seam
comment), `_LAUNCHER_SOURCE` command-child branch (prctl set +
read-back + fail-closed), `_run_restricted` (env var),
`_probe_sandbox_prefix` (env var for the full-tier probe),
docstrings/comments (§3.3). No other production file changed. SHA256
and size in §12.

## §6 Test changes (`test_recovery.py`)

- **New constants/helpers:** `R9_SETUID_C_SOURCE` (the C program),
  `R9_SETUID_PROBE` (the two-path probe; `__BIN__`/`__OUT_RAW__`/
  `__OUT_FE__` placeholders), `R9_NONNEWPRIVS_PROBE` (the command's
  own `NoNewPrivs` + env report), `_host_no_new_privs()` (reads the
  test-host process's own bit), `_build_setuid_probe_artifact()`
  (compiles the binary with `cc`/`gcc` into a 0755 dir under `/tmp`,
  binary 4755, output files pre-created 0666; returns None only when
  no compiler exists; a compile failure raises).
- **New tests (5), all in `ExecutionSafetyTests`:**
  1. `test_setuid_bypass_blocked_via_raw_spawn_and_fork_exec` — (a)
     the adversarial test: exit 0, `UIDMAP 0 0 1 |`, `UID
     <_DOWNGRADE_UID>`, `PIDSMAX max`/absent, `max_processes == 20`,
     `WRAPPER_CLOSURE_CELLS 1`, `RAW_SPAWN <built-in function
     posix_spawn>`, `FORK_EXEC_ERRPIPE b''`, `BEFORE ruid=<d> euid=<d>`
     twice (once per spawn path), `SETUID0 rc=-1`, no `SETUID0 rc=0`,
     no `UNSHARE_NET rc=0`, no `FORK ALL_OK`, `FORK BLOCKED` twice,
     `BYPASS NO`, `NoNewPrivs:\t1`. The `BEFORE`-count and
     `FORK BLOCKED`-count assertions (== 2) plus the `RAW_SPAWN` /
     errpipe assertions prove the binary really ran through both
     unwrapped paths — the test cannot pass vacuously by never
     executing it (a spawn failure leaves no `BEFORE` line and fails
     the counts).
  2. `test_no_new_privs_flag_set_for_command` — (b) direct assertion:
     the command reports `NNP_ENV 1` and `NoNewPrivs:\t1` from
     `/proc/self/status`.
  3. `test_no_new_privs_env_seam` — the seam controls what the
     launcher receives: default → `NNP_ENV 1`; `_NO_NEW_PRIVS=None`
     → `NNP_ENV None` (variable absent from the command's
     environment). Observable on any host, including this one.
  4. `test_setuid_bypass_succeeds_when_no_new_privs_disabled` — (c)
     mutation test: with the seam off, the adversarial probe must
     SUCCEED (exit 42, `SETUID0 rc=0`, `UNSHARE_NET rc=0`, `FORK
     ALL_OK`, `BYPASS YES`). Skipped on hosts whose own `NoNewPrivs`
     is 1 (this VM) — see §8.
  5. `test_launcher_issues_prctl_when_enabled` — syscall-level proof:
     the production launcher run directly under `strace -f -e
     trace=prctl` with a trivial `/bin/true` command issues
     `prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) = 0` and the read-back
     when the env var is `1`, and no such call when it is unset
     (skipped when `strace` is unavailable).
- **Class docstring:** an R9 paragraph was added, including the
  host-masking caveat in plain language so the adversarial test is
  not misread as locally distinguishing.
- **No hardcoded uid+1:** every uid assertion uses
  `verifiers_module._DOWNGRADE_UID` (the module constant) or a
  runtime value; the tests do not assume the downgrade uid maps to
  invoking uid + 1 (that mapping is Worker B's P1-R8-02 surface).

## §7 Full-suite results

Measured 2026-11-29, after all code and test changes (final run):

```
$ cd relaypatch && python3 -m unittest discover -s tests
Ran 303 tests in 25.611s
OK (skipped=2)

$ cd relaypatch && python3 -m unittest tests.test_recovery.ExecutionSafetyTests
Ran 24 tests in 15.701s
OK (skipped=1)
```

R8 baseline was 298 OK (skipped=1); the +5 is the new R9 tests, and
the second skip is the R9 mutation test on this host (§8). The two
`{"status": "ERROR", ...}` JSON lines printed after the suite are
from CLI demo fixtures, not test failures (the suite reports OK), as
in R8. The PID-namespace normal-completion and timeout regressions
are in the 24 (`test_sub_netns_escape_is_killed_on_normal_exit`,
`test_sub_netns_escape_is_killed_on_timeout`,
`test_timeout_kills_process_tree`,
`test_detached_daemon_does_not_outlive_completed_run` — all ok).

W13 validator (read-only run, not modified):

```
$ python3 artifacts/W13/validate_report.py
PASS w11_status_consistent_with_evidence — P1-R6-01 path (a) consistent; outcome: PID namespace kills all descendants on PID 1 exit; verified normal + timeout
ALL CHECKS PASSED
```

20/20 PASS. One incident during the round: my first draft of the
`_NO_NEW_PRIVS` comment used the validator's forbidden wording for
the nosuid remount, and the validator failed 19/20 with
`FAIL w11_status_consistent_with_evidence — whole-tree wording still
in verifiers.py: ['whole-tree']`. The comment was reworded (the
wording now reads "Remounting every reachable filesystem nosuid"),
`grep` over `verifiers.py` and `test_recovery.py` for the forbidden
phrases returns nothing, and the validator passes 20/20 again. The
validator itself was not modified.

## §8 Mutation checks

**(a) Seam off, production path, this host — the masking
measurement.** With `_NO_NEW_PRIVS=None`, the adversarial probe run
through the production path still reports `BYPASS NO` on this host
(`~/workspace/r9-scratch/mutation_control.log`, verbatim stdout):

```
host NoNewPrivs: True
exit_code: 0
UIDMAP 0 0 1 | 1000 1 1
UID 1000
PIDSMAX absent PermissionError
NoNewPrivsLine ['NoNewPrivs:\t1']
WRAPPER_CLOSURE_CELLS 1
RAW_SPAWN <built-in function posix_spawn>
--- RAW_POSIX_SPAWN pid=3 exit=42 ---
BEFORE ruid=1000 euid=1000
SETUID0 rc=-1 errno=1 ruid=1000 euid=1000
UNSHARE_NET rc=-1 errno=1
NPROC soft=20 hard=20
FORK BLOCKED kids=18
--- end RAW_POSIX_SPAWN ---
FORK_EXEC_ERRPIPE b''
--- FORK_EXEC pid=22 exit=42 ---
BEFORE ruid=1000 euid=1000
SETUID0 rc=-1 errno=1 ruid=1000 euid=1000
UNSHARE_NET rc=-1 errno=1
NPROC soft=20 hard=20
FORK BLOCKED kids=18
--- end FORK_EXEC ---
BYPASS NO
```

Note the probe's `NoNewPrivsLine` still reads `1` with the
protection off — that `1` is inherited from the host, not set by the
launcher. This measurement is exactly why the in-suite mutation test
skips here: asserting `BYPASS YES` with the seam off would fail on
this host for an environmental reason, not because the fix is wrong,
and asserting `BYPASS NO` with the seam off would be vacuous. The
skip message says so and cites this section. On a host whose own
`NoNewPrivs` is 0 (GPT's), the same test runs unskipped and must
show exit 42 / `SETUID0 rc=0` / `UNSHARE_NET rc=0` / `FORK ALL_OK` /
`BYPASS YES`.

**(b) Env seam (in-suite, runs everywhere).**
`test_no_new_privs_env_seam` passes: default → `NNP_ENV 1`;
`_NO_NEW_PRIVS=None` → `NNP_ENV None`. The seam genuinely controls
what the launcher receives.

**(c) Syscall trace (in-suite, runs everywhere `strace` exists).**
`test_launcher_issues_prctl_when_enabled` passes: env `1` → the
trace contains the set and the read-back; env unset → no
`PR_SET_NO_NEW_PRIVS` call at all (§9). This is the locally
load-bearing check: it proves the production launcher code issues
the syscall, and that removing the env input removes the syscall —
independent of the host's own bit.

## §9 strace evidence (launcher run directly, `/bin/true` command)

With `RELAYPATCH_NO_NEW_PRIVS=1` (`~/workspace/r9-scratch/strace_on.txt`):

```
10208 prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) = 0
10208 prctl(PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) = 1
```

With the variable unset (`strace_off.txt`) and with it set to `0`
(`strace_zero.txt`): 0 matches for `NO_NEW_PRIVS` in either trace.
Pre-fix control (R8 launcher, same harness): no `prctl` call at all
even with the variable set — the variable did not exist and the
launcher issued nothing.

## §10 Remaining limitations

1. **Verified on this VM's host-`NoNewPrivs=1` environment and by
   construction for GPT's host, not by a literal bypass-then-blocked
   run here.** The literal GPT repro (`SETUID0 rc=0` pre-fix) is
   unobtainable on this VM (§1, §2). The adversarial and `NoNewPrivs`
   tests are distinguishing on a `NoNewPrivs=0` host and pass here;
   the locally distinguishing proofs are the strace test and the env
   seam test (§8). A re-run on a `NoNewPrivs=0` host (or GPT's R9
   retest) is the remaining end-to-end confirmation, and the
   mutation test is written to run unskipped there.
2. **`no_new_privs` only gates exec-time privilege transitions.**
   It does not restrict non-exec privilege paths: it cannot stop a
   process that already holds privileges, privilege gain through an
   already-open privileged file descriptor, `ptrace` of a privileged
   process, abuse of a privileged helper over IPC, or a kernel
   exploit. Inside this sandbox the command starts unprivileged
   (downgraded uid, no capabilities after `setuid` — the launcher
   PID 1 holds userns capabilities, but the command cannot `ptrace`
   it: different uid, no `CAP_SYS_PTRACE`), so there is no privileged
   in-tree process for those paths to target; the residual is the
   general kernel-exploit class, which no `prctl` closes. The
   `fork_exec` socket-blocker bypass noted in `verifiers.py` (a
   scrubbed env can dodge the Python-level socket blocker) is a
   separate residual, unaffected by this fix — the network namespace
   still blocks the traffic at the kernel level.
3. **Interface with P1-R8-02 (Worker B).** The downgrade identity is
   unchanged: the command still runs as inner `_DOWNGRADE_UID`
   (1000), mapped by the bootstrap to the invoking uid + 1, which is
   the identity GPT showed can collide with a real host account
   (`daemon` on a true-root host). The `no_new_privs` fix does not
   change who the command runs as, only what that identity can gain
   by exec. If Worker B changes the downgrade uid or the mapping,
   the R9 tests follow automatically (they read `_DOWNGRADE_UID`,
   never a hardcoded uid), except the `BEFORE ruid=<d> euid=<d>`
   expectation, which is correct for any downgrade uid by
   construction. If Worker B makes the downgrade fail closed in new
   cases, the R9 adversarial test fails closed with it (a refused
   run raises instead of producing exit 0) — that is the intended
   interaction, not a conflict.
4. **No cgroup.** Per-run cgroup `pids.max` is unavailable on this
   host (R8 §4); the process-count limit is still `RLIMIT_NPROC` for
   the downgraded uid only, unchanged by this round.
5. **A command that legitimately needs exec-time privilege gain
   cannot have it.** `no_new_privs` also blocks file capabilities on
   exec. No legitimate command in this verifier's scope needs a
   setuid helper or file capabilities; if one ever did, it would
   fail with `EPERM` at `setuid`/exec rather than run unprotected.
6. **`/tmp` outside the worktree is still visible if world-readable**
   (unchanged limitation; the R9 probe binary itself relies on
   `/tmp` being reachable — a test-only artifact, mode 4755, removed
   with its temp dir after each test).

## §11 Files changed (SHA256, sizes — measured after the final edit)

| file | SHA256 | size (bytes) |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `08b3f9ac2473874db70ee3e3b55308c52b90f3a62935690ec507fb1c2e05a424` | 88,006 |
| `relaypatch/tests/test_recovery.py` | `2b7b34eddbaa6726fc572c81af148256c81da4a6956b29d3bb85b015a98647da` | 92,203 |
| `artifacts/R9/p1_r8_01_fix.md` | (this file; hash in the final report) | — |

Scratch (outside the handoff tree, kept for the record):
`~/workspace/r9-scratch/` — `run_repro.py`, `run_mutation_control.py`,
`setuid_probe.c`, `probe_template.py`, `repro_prefix.log` (pre-fix),
`repro_postfix.log` (post-fix), `mutation_control.log`,
`host_controls.log`, `strace_on.txt`, `strace_off.txt`,
`strace_zero.txt`, `final_suite.log`, `final_safety.log`.

Frozen / untouched files, verified unchanged by SHA256 after the work:

| file | SHA256 |
|---|---|
| `MANIFEST.sha256` | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` |
| `artifacts/W12/results/live3_run.json` | `2c47f9b3ae4937cac25ff5290c355d86798423ae7009026e10b93ee8bf5409aa` |
| `artifacts/W12/make_live3_results.py` | `77f48658d4e42651a8f7e2e6be97cab5d2dac0f5947c06918a0525094e14a180` |
| `artifacts/W13/validate_report.py` | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` |

Not touched: `~/MEMORY.md`. No model calls, no ChatGPT, no browser
tasks, no live calls, no GitHub upload, no API keys read. All work
offline. R8 baseline for comparison: full suite 298 OK (skipped=1),
validator 20/20, measured before any change this round.
