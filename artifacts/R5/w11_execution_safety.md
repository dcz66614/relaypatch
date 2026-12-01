# R5 W11 — Execution Safety: File Restriction, Resource Limits, Process-Tree Termination

Date: 2026-11-29. Worker WB. All work offline, zero model calls.
Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.

## Terminology

The implementation is a **restricted execution environment with kernel
network isolation** — GPT R4 §3.3's wording. It is **not** a complete OS
sandbox: there is no seccomp, no cgroups, and the file-system boundary
is a mount cover over named paths only (see §5, remaining limitations).
This wording is used in the code docstrings and throughout this file.

## What changed (files)

- `relaypatch/relaypatch/verification/verifiers.py` — the sandbox
  section only (R3 `_SOCKET_BLOCKER` byte-identical, verified by the
  splice script's assertion). `verifiers.py` grew from 799 to 1287
  lines.
- `relaypatch/tests/test_recovery.py` — only added sandbox tests
  (R3/R4 assertions word-for-word unchanged). Grew from 785 to 1066
  lines.
- This file.

Baseline before changes: full suite **Ran 265, OK (skipped=1)**;
`tests/test_recovery.py` alone: **41 tests**.

## 0. Design (from live probes, 2026-11-29)

Two tiers, probed in order:

| Tier | Prefix | File isolation | When used |
|---|---|---|---|
| full | `unshare -U -r -m -n` | mount cover (see §1) | root host (this VM) |
| degraded | `unshare -U -n` | none — network only | only when the full tier fails with a `uid_map` error (i.e. `-r` mapping refused = effectively non-root host) |

Any other full-tier failure (e.g. mount failure) refuses the run
(`RelayError: isolation_violation`) instead of silently degrading.
If the degraded tier also fails, the run is refused. Fail closed
throughout.

Resource limits are applied per run by `preexec_fn`
(`_restricted_preexec`: `os.setsid()` + four `setrlimit` calls, each
clamped to the host hard limit if lower). Process-tree termination is
`Popen` + `setsid` (new session/process group) + `os.killpg(SIGKILL)`
on timeout + a namespace sweep (see §3).

### 0.1 Two defects found and fixed during this round

1. **Netns-id race (found 2026-11-29, fixed).** Reading
   `/proc/<child pid>/ns/net` immediately after `Popen` can happen
   before the child has exec'd `unshare`, returning the **host's**
   netns id; the sweep then SIGKILLs host processes including the
   test runner (observed: full suite died rc=137 with no output; a
   single patch test killed, rc=137; debug showed the child pid in
   host netns `net:[4026532499]` with the netns file missing, while
   the child itself reported a new netns). Fix: `_read_netns_id`
   reads the launcher-written file **first** (authoritative, written
   inside the namespace before exec; retry loop 10×0.05 s), `/proc`
   only as fallback; an id equal to the host's own netns is never
   trusted (returns `None`); `_processes_in_netns` returns `[]` for
   the host netns and skips pid 1 and the current process.
   `_run_restricted` reads the id lazily — in the timeout branch and
   before the post-completion sweep. After the fix, the patch test
   and the slow/timeout test pass.

2. **Shell launcher cannot fork under NPROC (found 2026-11-29,
   fixed).** The first launcher was a shell script that forked for
   `mount` (~7 forks). With patched NPROC=16 as root, the launcher
   itself could not fork — stderr `launcher.sh: 7: Cannot fork`,
   exit 2 — because the host-wide NPROC=16 was already exhausted by
   host root processes, so the probe never ran. Fix: the launcher is
   now a **Python script run as `python3 -S launcher.py`** that calls
   `mount(2)` through ctypes — zero forks, no `mount`/`sh` binary
   dependency. Verified live under `prlimit --nproc=16`: full tier,
   rc 0, `SECRET_HIDDEN`, `SHADOW_SIZE 0`, `MARKER_WRITTEN`, netns
   file `net:[4026532873]` ≠ host `net:[4026532499]`, host files
   intact. The launcher also prepends `RELAYPATCH_BLOCKER_DIR` to
   `PYTHONPATH` for the command (so a Python command still gets the
   sitecustomize blocker), while the launcher itself runs with `-S`
   and never loads the blocker.

---

## 1. Item (a) — File-access restriction

### 1.1 Mechanism

Full tier only. The launcher (inside the mount namespace) makes the
mount tree private (`MS_REC|MS_PRIVATE`), then covers:

- directories → empty tmpfs (`MS_NOSUID|MS_NODEV|MS_NOEXEC`):
  `/home`, `/root`, `/etc/ssh`
- files → bind-mount `/dev/null` (reads return empty): `/etc/shadow`,
  `/etc/gshadow`
- plus `$HOME` if not already under one of those (deduped via
  `_under`).

The worktree (in `/tmp`) and the Python interpreter/stdlib (in `/usr`)
are deliberately **not** covered. `/tmp` is deliberately not covered
(the worktree and the blocker live there) — see §5 for the residual.

The probe (`_probe_sandbox_prefix`) verifies the cover before any run:
a scratch cover dir holds a secret file and a marker is written
outside it; the tier counts only if the secret is hidden, the marker
is written, and the interpreter still runs.

### 1.2 Production evidence (root, full tier)

Probe: `_run_restricted` with production limits, command
`python3 -c <file probe>` where the file probe checks a canary file
created in `/home` (outside the worktree), `$HOME/.ssh/id_ed25519`,
`~/workspace/user/files/`, `/etc/shadow` size, and a worktree file.
Key paths were probed for existence/readability only; **no key
content was ever read or written to any file**.

Command (from `relaypatch/`):
`python3 ~/workspace/r5-scratch/r5_prod_probe.py` (file-cover section)

Output (run record, abridged to the probe's stdout and the record
fields):

```
limits: 120 2147483648 256 256
tier: ['unshare', '-U', '-r', '-m', '-n'] mount_cover
      ['/etc/gshadow', '/etc/shadow', '/etc/ssh', '/home', '/root']
stdout: CANARY_EXISTS False
        KEY_EXISTS False
        USER_FILES_EXISTS False
        SHADOW_SIZE 0
        WORKTREE_READABLE True
sandbox_tier: full
filesystem: {mode: mount_cover,
             covered: [/etc/gshadow, /etc/shadow, /etc/ssh, /home, /root]}
resource_limits: {cpu_seconds: 120, address_space_bytes: 2147483648,
                  max_processes: 256, max_open_files: 256}
stragglers_killed: 0
```

Conclusion: the canary in `/home`, the user key
`$HOME/.ssh/id_ed25519`, and `~/workspace/user/files/` are all
invisible; `/etc/shadow` reads as empty (size 0, bound to
`/dev/null`); a worktree file remains readable. File-access
restriction holds in the full tier.

### 1.3 Corrected R4 finding: the non-root tier has NO file isolation

R4's evidence said the non-root tier "runs as nobody". That claim is
**wrong**, and the correction matters:

- As root, `unshare -U -n -- cat /home/hatch/.ssh/id_ed25519`
  **reads the key** (`KEY_READABLE`); a 0700 root-owned dir test gave
  `READ_OK` + `WRITE_OK`. File access is checked against the real
  kuid (the invoking user), so `-U -n` provides **no file isolation
  at all**. Only the mount namespace (full tier) provides file
  isolation.
- As nobody, `runuser -u nobody -- unshare -U -m -n` fails at
  util-linux unshare's propagation step (`cannot change root
  filesystem propagation: Permission denied`); ctypes
  `unshare(CLONE_NEWUSER|CLONE_NEWNS|CLONE_NEWNET)` as nobody
  succeeds (uid 65534, network blocked), but `mount(MS_PRIVATE /)`
  and tmpfs mount both fail `EPERM` (errno 13) — an unmapped uid has
  no capabilities in the new user namespace. So the non-root tier
  **cannot mount at all**, and therefore cannot cover anything.

Live demonstration (2026-11-29): a world-readable canary
`/etc/ssh/relaypatch-r5-nobody-canary` (0644, readable by nobody on
the host — verified by `runuser -u nobody -- cat` printing
`nobody-canary`) was:

- **root / full tier:** `CANARY_EXISTS False`,
  `CANARY_READABLE False` (mount cover hides `/etc/ssh`).
- **nobody / degraded tier:** `CANARY_EXISTS True`,
  `CANARY_READABLE True`, `NET_BLOCKED` (see §4.2) — the canary is
  readable inside the degraded tier.

The canary was deleted after the probe (`/etc/ssh` clean). Conclusion:
the degraded tier is network isolation only; it must never be
described as providing file isolation.

### 1.4 Regression tests

`ExecutionSafetyTests.test_file_cover_hides_home_secret` (positive
+ negative in one test, tier-branching):

- full tier: asserts the canary is hidden, `filesystem.mode ==
  "mount_cover"`, `/home` in `filesystem.covered`,
  `stragglers_killed == 0`.
- degraded tier: asserts the tier/mode disclosure (tier is
  `degraded`, mode is `none`) rather than pretending a cover exists.

---

## 2. Item (b) — Resource limits

### 2.1 Production values

| Limit | Constant | Value | Enforcement |
|---|---|---|---|
| CPU | `_RLIMIT_CPU_SECONDS` | **120 s** (soft=hard; SIGXCPU then SIGKILL) | `RLIMIT_CPU` |
| Address space | `_RLIMIT_AS_BYTES` | **2 GiB** (2147483648) | `RLIMIT_AS` |
| Process count | `_RLIMIT_NPROC` | **256** | `RLIMIT_NPROC` |
| Open files | `_RLIMIT_NOFILE` | **256** | `RLIMIT_NOFILE` |

The constants are module-level so tests can lower them to trigger
quickly; the run record carries the values actually applied
(`resource_limits`). CPU/AS/NOFILE are per-process; NPROC is
**host-wide per real uid**, not per namespace (see §2.5).

### 2.2 CPU — busy loop killed at the 120 s cap

Probe: `_run_restricted(["python3", "-c", "while True: pass"],
worktree, 150)` with production limits (script
`~/workspace/r5-scratch/r5_cpu_prod.py`, run in the background, ~120 s
wall). Record (`/tmp/r5_cpu_prod.json`):

```
exit_code: -9
stdout: ""
stderr: ""
timed_out: false
sandbox_tier: full
resource_limits: {cpu_seconds: 120, address_space_bytes: 2147483648,
                  max_processes: 256, max_open_files: 256}
```

Conclusion: the busy loop was killed by **SIGKILL** (exit −9) at the
120 s CPU cap. `timed_out` is false, so the kill came from the CPU
limit, not from the 150 s wall-clock timeout. (The same mechanism was
also verified at a patched 2 s cap in the regression test, killed by
SIGKILL at 2.0 s wall.)

### 2.3 Memory — 3 GiB allocation vs 2 GiB cap

Probe: `python3 -c` allocating `bytearray(3 * 1024 * 1024 * 1024)`
and touching the last byte, production limits. Output:

```
exit_code: 0
stdout: MEMORY_ERROR
```

Conclusion: the 3 GiB allocation raised `MemoryError` under the
2 GiB address-space cap; the process exited normally (0) after
catching it. (Also verified at a patched 256 MiB cap vs a 512 MiB
allocation in the regression test.)

### 2.4 Process count — fork 1000 vs NPROC 256

Probe: `python3 -c` forking up to 1000 children that `sleep(2)`
without being reaped (so they accumulate concurrently), production
limits. Output:

```
exit_code: 42
stdout: FORK_BLOCKED 216 11
stragglers_killed: 0
```

Conclusion: the fork loop was blocked with **EAGAIN (errno 11)**
after 216 concurrent children — 216 + the host's root processes at
that moment (≈40, including the probe's own tree) = the 256 cap.
A fork bomb is capped at 256 total processes for the uid. Note:
`stragglers_killed` is 0 here, correctly — the children hold the
run's stdout pipe open, so `communicate()` waits for them and they
exit on their own after 2 s; there is nothing left to sweep (see
§3.3). (Also verified at a patched NPROC=16 in the regression test,
where the fork loop is blocked; the first version of this probe
reaped each child immediately with `waitpid` inside the loop and
wrongly reported `FORK_ALL_OK 1000` — reaping keeps the live count
near 1, so it never approaches the cap. The probe was fixed to not
reap during the loop, mirroring the regression test's probe.)

### 2.5 File descriptors — open 300 vs NOFILE 256

Probe: `python3 -c` opening `/dev/null` up to 300 times, production
limits. Output:

```
exit_code: 42
stdout: OPEN_EMFILE 253 24
```

Conclusion: the open loop failed with **EMFILE (errno 24)** after
253 opens — exactly 256 − 3 standard fds. (Also verified at a patched
NOFILE=16 in the regression test: EMFILE after 13 opens.)

### 2.6 NPROC is host-wide per uid — a documented limitation

`RLIMIT_NPROC` counts the host's total processes for the real uid,
not per namespace. Measured host root process counts fluctuate
(~11–16 in early probes, ~40 during the production fork probe).
Consequences:

- Effective headroom for a run = limit − the host's current count
  for that uid (e.g. 256 − ~40 = ~216 concurrent children in the
  production fork probe).
- A low patched value can be unusable: with NPROC=16 as root, the
  first fork already fails with EAGAIN (host count already ≥16).
  Production value 256 leaves ≈240 headroom over the observed host
  count; a fork bomb is capped at 256 total processes for the uid.

### 2.7 Regression tests (each limit: one negative + one positive)

| Test | Patched limit | Negative (blocked) | Positive (normal command still runs) |
|---|---|---|---|
| CPU | 2 s / 3 s | `test_cpu_limit_kills_busy_loop`: busy loop killed by signal, `timed_out` False | `test_cpu_limit_allows_normal_command`: normal fixture passes at 3 s |
| Memory | 256 MiB | `test_memory_limit_blocks_large_allocation`: 512 MiB alloc → `MemoryError`, no `ALLOC_OK` | `test_memory_limit_allows_normal_command`: normal fixture passes |
| Process count | 16 / 256 | `test_process_limit_blocks_fork_bomb`: fork 40 → exit 42, `FORK_BLOCKED` | `test_process_limit_allows_normal_forking`: all 40 forks OK at 256 |
| File descriptors | 16 | `test_file_descriptor_limit_blocks_exhaustion`: EMFILE 24 | `test_file_descriptor_limit_allows_normal_command`: normal fixture passes at 16 |

---

## 3. Item (c) — Timeout terminates the whole process tree

### 3.1 Mechanism

- `preexec_fn` does `os.setsid()` → the run is one process group in
  a new session.
- On timeout: `os.killpg(SIGKILL)` on that group, then a namespace
  sweep.
- **Namespace sweep** (`_sweep_netns`): scans `/proc/*/ns/net` for
  the run's netns id (written to a file by the launcher before exec),
  up to 5 passes, SIGKILLs any process still in that namespace. This
  catches setsid escapees and detached daemons that `killpg` cannot
  reach. Residual processes after the sweep raise
  `RelayError: isolation_violation` (fail closed). Record field
  `stragglers_killed` = number killed by the sweep.
- The sweep also runs after **normal** completion, so a daemon
  detached by a completed run does not outlive it.
- `_PROCESS_TREE_KILL = True` is the module flag / mutation seam
  (False restores kill-direct-child-only).

### 3.2 Evidence — timeout kills the tree

`ExecutionSafetyTests.test_timeout_kills_process_tree`: command
spawns two grandchildren that `sleep 30` (one plain, one with its
own `os.setsid()`), parent sleeps 30; run timeout 2 s. Result:
`timed_out` True, `stragglers_killed >= 1`, and `pgrep -f` for both
grandchild markers finds nothing afterwards. Both the plain and the
setsid-escaped grandchild are dead; no residual.

### 3.3 Evidence — detached daemon does not outlive a completed run

`ExecutionSafetyTests.test_detached_daemon_does_not_outlive_completed_run`:
command spawns a daemon (DEVNULL stdout/stderr, prints `SPAWNED`,
exits 0) and the run completes normally. Result: run passed, exit 0,
`stragglers_killed >= 1`, and `pgrep -f` for the daemon marker finds
nothing afterwards. The daemon was swept.

Note on `stragglers_killed == 0` in the fork probe (§2.4): children
that hold the run's stdout pipe keep `communicate()` waiting until
they exit, so by the time the sweep runs they are already gone.
Daemons that redirect to DEVNULL do not hold the pipe, so the run
returns at once and the sweep kills them. Both behaviours are
correct and are covered by the tests above.

### 3.4 Regression tests

- `test_timeout_kills_process_tree` (negative: tree must die on
  timeout).
- `test_detached_daemon_does_not_outlive_completed_run` (negative:
  daemon must not survive a completed run).
- The positive side is every other test: normal commands complete
  with their process tree intact and `stragglers_killed == 0`
  (e.g. the file-cover test asserts `stragglers_killed == 0`).

---

## 4. Two-tier re-probe (after adding `-m`)

R4's §1.1 feasibility table was re-probed after adding `-m` to the
full tier. Host: root (uid 0), Python 3.12.3, `/` mount propagation
private, `apparmor_restrict_unprivileged_userns=1`, yama
`ptrace_scope=1`. `unshare`, `prlimit`, `mount`, `runuser`,
`setpriv`, `su` present; bwrap unusable on this VM; firejail not
installed (R4 findings, unchanged).

### 4.1 Root (this VM) — full tier

`_get_sandbox_prefix()` → `['unshare', '-U', '-r', '-m', '-n']`,
`file_mode: mount_cover`, covers
`['/etc/gshadow', '/etc/shadow', '/etc/ssh', '/home', '/root']`.
Launcher python: `/usr/bin/python3` (via `_sandbox_python()`; a venv
python under `/home` would be hidden by the cover, so the probe
picks an interpreter outside the covers).

### 4.2 Non-root (nobody, uid 65534) — degraded tier

Run as `runuser -u nobody -- python3 <probe>` with the package
copied to a world-readable path (`/tmp/r5_nobody/`, removed after).
Result:

```
uid: 65534
prefix: ['unshare', '-U', '-n']
file_mode: none
covers: []
stdout: CANARY_READABLE True | NET_BLOCKED None
tier: degraded, mode: none, exit: 0, stragglers_killed: 0
```

So as nobody the full tier is refused (the `-r` mapping / mount
steps fail) and the probe falls back to the degraded tier
(`-U -n`): network blocked, but the world-readable canary under
`/etc/ssh` is readable — **no file isolation**. This confirms the
§1.3 correction and the §0 tier rule (fallback only on a `uid_map`
error).

### 4.3 Mount findings (root tier)

- tmpfs over a scratch cover dir works; covering `$HOME` hides the
  key; covering `/home` + `/root` + `/etc/ssh` works with worktree
  write intact; host mount table clean afterwards.
- `mount -t tmpfs` on a **file** fails via util-linux mount
  ("mount point is not a directory"). Fix verified: bind-mount
  `/dev/null` over files — `/etc/shadow` then reads size 0 (still
  `os.access` R_OK true, but content empty). `/etc/passwd` stays
  visible (not sensitive); the interpreter `/usr/bin/python3` is
  unaffected.
- Non-root cannot mount at all (EPERM, see §1.3).

---

## 5. Remaining limitations

1. **File-system boundary is a named-path cover, not a full
   filesystem.** Only `/home`, `/root`, `/etc/ssh`, `/etc/shadow`,
   `/etc/gshadow` (+ `$HOME` if elsewhere) are covered. `/tmp` is
   deliberately **not** covered (the worktree and the blocker live
   there), so other `/tmp` files outside the worktree remain
   readable. Any sensitive file outside the covered paths is
   readable. This is a restricted execution environment, not a
   complete OS sandbox.
2. **Degraded (non-root) tier = network isolation only.** No mount
   namespace, no file cover. Any file the invoking uid can read on
   the host is readable inside the degraded tier (demonstrated §1.3,
   §4.2). The record discloses this (`sandbox_tier: degraded`,
   `filesystem.mode: none`).
3. **NPROC is host-wide per uid.** Effective headroom = 256 − the
   host's current process count for that uid (§2.6). A fork bomb is
   capped at 256 total processes for the uid, but a run on a busy
   host has less headroom than the number suggests.
4. **No seccomp, no cgroups.** CPU is a per-process CPU-time cap
   (120 s), not a rate limit; memory is an address-space cap
   (2 GiB), not a resident-memory cap; there is no I/O, wall-clock
   (beyond the run timeout), or bandwidth limit.
5. **The command's interpreter must not live under a cover.** The
   probe/launcher pick a system python outside the covers. A trusted
   config naming a python under `/home` (e.g. a venv) would fail to
   exec (launcher exit 127, a loud command failure, not a silent
   pass). Standard configs use `python3` (system).
6. **Network isolation is kernel + defence-in-depth, not a
   firewall.** The net namespace has no interfaces and loopback is
   down; the sitecustomize blocker (R3, unchanged) additionally
   blocks socket creation for Python processes and forbids spawning
   non-Python executables. A non-Python command in the sandbox is
   still network-isolated by the namespace alone.
7. **`/etc/passwd` stays visible** (not sensitive). `/etc/shadow`
   reads as empty but `os.access` still reports it readable.

---

## 6. Tests

### 6.1 New tests (11, all pass)

`relaypatch/tests/test_recovery.py`, class `ExecutionSafetyTests`
(after `SubprocessIsolationTests`), plus fixtures
`R5_FILE_COVER_TEMPLATE`, `R5_FORK_PROBE`, `R5_FD_PROBE`,
`R5_TREE_PROBE_TEMPLATE`, `R5_DAEMON_PROBE_TEMPLATE`:

| # | Test | Result |
|---|---|---|
| 1 | `test_file_cover_hides_home_secret` | ok |
| 2 | `test_cpu_limit_kills_busy_loop` | ok |
| 3 | `test_cpu_limit_allows_normal_command` | ok |
| 4 | `test_memory_limit_blocks_large_allocation` | ok |
| 5 | `test_memory_limit_allows_normal_command` | ok |
| 6 | `test_process_limit_blocks_fork_bomb` | ok |
| 7 | `test_process_limit_allows_normal_forking` | ok |
| 8 | `test_file_descriptor_limit_blocks_exhaustion` | ok |
| 9 | `test_file_descriptor_limit_allows_normal_command` | ok |
| 10 | `test_timeout_kills_process_tree` | ok |
| 11 | `test_detached_daemon_does_not_outlive_completed_run` | ok |

Command: `cd relaypatch && python3 -m unittest
tests.test_recovery.ExecutionSafetyTests -v` → **Ran 11, OK**
(5.869 s).

### 6.2 Full suite

- `tests/test_recovery.py` alone: **Ran 52, OK** (41 before + 11 new).
- Full suite: `cd relaypatch && python3 -m unittest discover -s
  tests` → **Ran 276, OK (skipped=1)** (13.177 s). Baseline before
  changes was Ran 265, OK (skipped=1); 265 + 11 = 276. No
  regressions; R3/R4 assertions unchanged.

### 6.3 Mutation validation

Script `~/workspace/r5-scratch/r5_mutation.py` (monkeypatches the
module, re-runs the 11 new tests, restores afterwards; stray
processes cleaned by marker afterwards — none remained). Each
mutation produced exactly the expected failures:

| Mutation | Mechanism disabled | Tests that failed (expected) | Result |
|---|---|---|---|
| A | resource limits (`_restricted_preexec` → setsid only, no rlimits) | `test_cpu_limit_kills_busy_loop`, `test_memory_limit_blocks_large_allocation`, `test_process_limit_blocks_fork_bomb`, `test_file_descriptor_limit_blocks_exhaustion` (4) | as expected |
| B | file cover (`_SANDBOX_COVERS = []`) | `test_file_cover_hides_home_secret` (1) | as expected |
| C | tree kill (`_PROCESS_TREE_KILL = False`) | `test_timeout_kills_process_tree`, `test_detached_daemon_does_not_outlive_completed_run` (2) | as expected |
| D | all three at once | all 7 negative tests above | as expected |

The 4 positive tests still pass under every mutation (they do not
depend on the limits being enforced). Final: **MUTATION CHECK: ALL
AS EXPECTED**, rc 0. No stray `RELAYPATCH_R5_*` processes remained
afterwards.

---

## 7. Run-record fields added

`_run_restricted` records now carry:

- `sandbox_tier`: `full` | `degraded`
- `filesystem`: `{mode: mount_cover | none, covered: [...]}`
- `resource_limits`: `{cpu_seconds, address_space_bytes,
  max_processes, max_open_files}` — the values actually applied
- `stragglers_killed`: int — processes killed by the namespace sweep

`_NETWORK_NOTES` values are unchanged (R4 tests assert the substring
"kernel network isolation"). The sandbox-unavailable error still
contains `isolation_violation` and `sandbox` (R4 test asserts it).

## 8. Scratch / cleanup

- Probe and mutation scripts live in `~/workspace/r5-scratch/`
  (`r5_prod_probe.py`, `r5_cpu_prod.py`, `r5_nobody_probe.py`,
  `r5_mutation.py`, `r5_diag_fork.py`, `r5_section.py`, `splice.py`).
  They are scratch, not part of the deliverable; the numbers in this
  file are copied from their live output.
- The `/etc/ssh` canary and the `/tmp/r5_nobody` package copy were
  deleted after the probes. The `/home` canary was deleted by the
  probe script. No stray `RELAYPATCH_R5_*` processes remain.
- `relaypatch/build/` was left alone (stale generated artifact, R4
  precedent).
