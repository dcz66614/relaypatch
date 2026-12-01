# NETNS wording correction + combined-flags regression — R10, Worker B (task 7)

Task 7 of R10, second of the two extra items in GPT R9 §三.
Worker A did R10 tasks 1–5 (cross-run leak) plus the 70000
drive-by (d2); this file covers only the NETNS item. All work
offline, zero model calls, no ChatGPT, no browser task, no live
call, no GitHub upload.

- **Source (GPT R9 verdict, `artifacts/R2/gpt_r9_verdict.md`
  §三, SHA256 `c7a7ab10fe138570a45b2f8e8f55df9bc0af4c0c350c25f8dc29e710de60118c`,
  9,366 B):** "R9 的 NETNS_DENIED 回归只测试了单独的
  CLONE_NEWNET。我在实际 R9 生产路径下还验证了：
  `os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNET)` — 组合
  namespace 创建成功。因此，文档中'降权后无法创建嵌套网络命名空间'
  的说法并不完全准确。这里没有证明网络逃逸：PID namespace 仍负责
  清理后代进程，网络仍受外层隔离。建议补充组合标志的回归，验证
  真实嵌套 namespace 后代仍会被清理。"
- **Status:** DONE (pending R10 review). Full suite **315 tests OK
  (skipped=2)** (R9: 307; Worker A R10: 313; +2 new tests here);
  W13 validator **20/20 PASS** (`ALL CHECKS PASSED`).

## §1 What was wrong

The R8 downgrade (P1-R7-01) made a *lone*
`os.unshare(CLONE_NEWNET)` fail with EPERM for the downgraded
command (no CAP_SYS_ADMIN in the sandbox user namespace), and the
R8 documentation generalised that single-flag refusal into a
blanket claim: the downgraded command "can no longer create a
nested network namespace at all", so the escape was "closed
twice" — the netns primitive unavailable *and* PID-namespace
cleanup. That generalisation is false. A combined
`os.unshare(CLONE_NEWUSER | CLONE_NEWNET)` creates a new user
namespace in the same call, and the creator holds CAP_SYS_ADMIN
inside that new namespace, so the nested netns is created in the
same call with no uid_map write needed. The R8 evidence
(`artifacts/R8/p1_r7_01_fix.md` §8/§12) measured the *map write*
failing (`unshare -U -r -- true` → `write failed
/proc/self/uid_map`) and concluded "a nested userns stays
unmapped at 65534 and cannot create a netns either" — but the
map write is not on the path of the combined call: the netns is
created owned by the new userns before any map is (or needs to
be) written. The escape is therefore closed **once**, by the PID
namespace alone. Nothing about network escape is proved either
way by this: the nested netns is fresh (no interfaces), and the
outer netns + PID-ns cleanup still bound it.

## §2 Grep inventory — every occurrence, and its disposition

Grep (2026-11-29, before edits): `无法创建嵌套|NETNS_DENIED|
嵌套网络|CLONE_NEWNET|CLONE_NEWUSER` and
`cannot create a nested|can no longer create|closed twice|双重关闭`
over `*.py` + `*.md`, whole tree.

### (a) Fixed in current files (this round)

| # | Location (pre-edit) | Old wording (verbatim) | Fix |
|---|---|---|---|
| 1 | `relaypatch/tests/test_recovery.py`, comment over `R7_SUBNETNS_PROBE_TEMPLATE` (~:598–604) | "it can no longer create a nested network namespace at all" / "The escape is therefore closed twice — the netns primitive is unavailable to the command" | Rewritten as an R10 correction: refusal is single-flag only; combined unshare succeeds (verified on this host); escape closed once, by the PID namespace. The old wording is quoted in the new comment only to name what was corrected. |
| 2 | `relaypatch/tests/test_recovery.py`, `ExecutionSafetyTests` docstring, R8 paragraph (~:1165–1167) | "it cannot create a nested network namespace any more (no CAP_SYS_ADMIN in the sandbox user namespace)" | Rewritten: lone unshare refused; combined succeeds and really creates a nested netns; PID namespace alone closes the escape; combined-flags regression proves it. |
| 3 | `relaypatch/tests/test_recovery.py`, `test_sub_netns_escape_is_killed_on_normal_exit` comment (~:2374–2375) | "the netns half of the escape is now closed at creation … Both halves are asserted below" | Narrowed: single-flag refusal asserted; no "closed twice"; combined-flags regression below proves the PID-namespace half against a real nested netns. |
| 4 | `relaypatch/tests/test_recovery.py`, `test_sub_netns_escape_is_killed_on_timeout` comment (~:2414) | "the netns creation is refused for the downgraded command (NETNS_DENIED)" | Narrowed: lone-unshare refusal; points at the normal-exit comment and the combined-flags regression. |
| 5 | `relaypatch/relaypatch/verification/verifiers.py`, `_run_restricted` docstring | (No inaccurate claim existed here — the PID-namespace wording, "including setsid escapees and nested-netns descendants", was already correct.) | One R10 sentence added: the guarantee does not depend on nested-netns creation being refused; combined unshare succeeds and the PID namespace still kills its descendants (names both new regressions). No logic touched. |
| 6 | `artifacts/W14/release_decision.md` | R8 update: "子 netns 逃逸的创建现已被降权直接拒绝"; R8 retained limitation: "命令无法再创建嵌套网络命名空间（降权所致的强化，非回归）" | New top section `## R10 更新` (correction + combined regression + "R10 为最后一轮"), plus dated R10 corrections appended to the "决定" W11 paragraph and the "局限与待办" W11 bullet. The R8/R9/R7/R5 history chapters are untouched, so the old wording still stands there as history — corrected by the R10 section, not rewritten. |

### (b) Not changed — frozen history evidence

- `artifacts/R8/p1_r7_01_fix.md:133` — the "can no longer create
  a nested network namespace at all" / "closed twice" paragraph
  (frozen R8 evidence; §1 explains which of its measurements the
  correction overturns and which stand — the lone-unshare EPERM
  and the map-write failure are still true).
- `artifacts/R8/r8_send_draft.md:16,21` — "降权命令无法创建嵌套
  netns，断言 NETNS_DENIED，逃逸双重关闭" / "命令无法再创建嵌套
  网络命名空间" (frozen R8 send draft).
- `artifacts/R2/gpt_r9_verdict.md:171–174` — the verdict text
  itself, source of the correction.
- `artifacts/R10/p1_r8_02_crossrun_fix.md` §6 item 6 (Worker A) —
  already records this item as "NOT done here"; not edited.
- `relaypatch/build/lib/relaypatch/verification/verifiers.py` —
  stale build copy; left alone per R7/R8 precedent.
- `artifacts/R8/wheel-unpack-check/relaypatch/verification/verifiers.py` —
  unpacked R8 wheel copy; frozen.

### (c) Not changed — other workers' files (listed for the coordinator)

- `artifacts/R1/review_package.md:265` — "逃逸因此双重关闭：
  netns 原语不可创建 + setsid 后代仍由 PID namespace 清理";
  `:284` — "命令无法再创建嵌套网络命名空间" (R8 remaining
  limitations list). `review_package.md` is outside this
  worker's file scope.
- `tasks/NEXT_ACTION.md:15` — "子 netns 探针改形（降权命令无法创建
  嵌套 netns，断言 NETNS_DENIED）" and "嵌套 netns 不可创建"
  (remaining limitations). Outside this worker's file scope.

### (d) Deliberately kept — still true

- The two `NETNS_DENIED` assertions in the R7 sub-netns tests
  (`test_recovery.py:2465,2503`): the lone `unshare(CLONE_NEWNET)`
  is still refused (EPERM) on this host and on GPT's host. They
  are kept as what they are — a single-flag refusal — and must not
  be cited again as proof that nested-netns creation is
  impossible.
- The R9 setuid C probe's `UNSHARE_NET` (`unshare(CLONE_NEWNET)`
  alone, `test_recovery.py:343`): single-flag, unaffected.
- Remaining hits for "can no longer create a nested" /
  "cannot create a nested" / "closed twice" / "双重关闭" in
  `test_recovery.py` and `release_decision.md` after this round
  are all quotations inside R10 correction comments/sections
  (naming the old wording), never assertions of it as fact.

## §3 Empirical basis — combined unshare on this host, production path

Before writing the regression, a scratch driver
(`/tmp/r10-netns-scratch/probe_combined.py`, ephemeral) ran a
combined-unshare probe through the production `_run_restricted`
path (`ExecutionSafetyTests._run_probe`, same harness the suite
uses). Host facts (as in Worker A §1): `/proc/self/uid_map` is
`0 131072 65536` (this VM's "root" is kuid 131072, not true
root); `/etc/subuid` and `/etc/subgid` are both 0 bytes. Verbatim
probe stdout:

```
BEFORE_NETNS net:[4026532874]
BEFORE_UID 1000 1000
COMBINED_NETNS_OK
AFTER_NETNS net:[4026532928]
AFTER_UID 65534 65534
UIDMAP
COMBINED_PROBE_DONE
```

Run record: `passed: True`, `exit_code: 0`, `timed_out: False`,
empty stderr. Host netns is `net:[4026532326]`, so BEFORE is the
run's outer netns and AFTER is a genuinely new, nested one. The
uid becomes 65534 (overflow uid in the unmapped nested userns —
exactly the state R8 said "cannot create a netns"), the uid_map
is empty (no map was written or needed), and the call still
succeeds. GPT verified the same combined call succeeding on the
true-root host (verdict §三); this round verifies it on the
kuid-131072 VM too, so the correction is not host-specific.

## §4 Combined-flags regression — design and results

### Design

New template `R10_COMBINED_NETNS_PROBE_TEMPLATE`
(`test_recovery.py`, next to `R7_SUBNETNS_PROBE_TEMPLATE`),
same shape as the R7 probe but with the combined call in the
main probe:

1. Print `BEFORE_NETNS` (the run's outer netns id).
2. `os.unshare(os.CLONE_NEWUSER | os.CLONE_NEWNET)`; print
   `COMBINED_NETNS_OK` on success, `COMBINED_NETNS_DENIED` on
   `OSError` (all prints `flush=True`, as in the R7 probe, so
   the timeout case still leaves them in captured stdout).
3. Print `AFTER_NETNS`.
4. Spawn the setsid child, which spawns the grandchild inside
   the nested netns; the grandchild writes a proof file in the
   worktree (relative path — a `/tmp` proof would land in the
   run's fresh per-run tmpfs and never reach the host, R10
   Worker A) before sleeping 30 s. Proof content is
   `"spawned " + <grandchild's own netns id>`, so the test can
   check the grandchild really lived in the nested netns.
5. Main probe sleeps `{mainsleep}` (2 s normal, 30 s timeout).

New tests (both on the production `_run_restricted` path via
`_run_probe`; helper `_combined_netns_ids` parses the two
netns-id lines):

- `test_combined_user_netns_escape_is_killed_on_normal_exit`
  — run completes normally (timeout 30, mainsleep 2). Asserts:
  `passed`, `exit_code == 0`, `COMBINED_NETNS_OK` in stdout,
  `COMBINED_NETNS_DENIED` absent, BEFORE != AFTER (a nested
  netns was genuinely created, not a no-op success),
  `stragglers_killed == 0` (the kernel did the killing, not the
  sweep), proof file exists with content starting `"spawned "`
  and containing AFTER_NETNS (grandchild was in the nested
  netns), then `_wait_no_residual(marker)` (no residual
  process).
- `test_combined_user_netns_escape_is_killed_on_timeout` —
  same shape, mainsleep 30 with a 2 s run timeout. Asserts:
  `timed_out`, `exit_code is None`, `COMBINED_NETNS_OK`,
  no `COMBINED_NETNS_DENIED`, BEFORE != AFTER, proof file
  exists with AFTER_NETNS in its content, then no residual.

The BEFORE != AFTER assertion is what makes these regressions
non-vacuous against the old claim: a test that only asserted
"no residual" after a *refused* unshare could pass while
nested-netns creation was still untested. Here the nested
netns is proved created (id change + grandchild's id matches)
*before* the cleanup is asserted.

### Results

```
test_combined_user_netns_escape_is_killed_on_normal_exit ... ok
test_combined_user_netns_escape_is_killed_on_timeout ... ok
Ran 2 tests in 4.467s — OK
```

The two pre-existing R7 sub-netns tests still pass unchanged
(`NETNS_DENIED` single-flag assertions intact), as do
`test_no_safe_identity_refuses_run` (Worker A d2 — confirmed
still passing in this round) and
`test_tmp_outside_worktree_isolated`.

## §5 Mutation check — without PID-namespace cleanup the regressions fail

Method: a scratch driver
(`/tmp/r10-netns-scratch/mutation_no_pidns.py`, ephemeral) runs
both new tests in a fresh process with the sandbox prefix
monkeypatched to drop the PID namespace —
`verifiers._SANDBOX_PREFIX_CANDIDATES = (("unshare", "-m", "-n"),)`
— so the launcher is no longer PID 1 and the kernel does not
kill the run's descendants on launcher exit. Everything else
(netns, mount cover, downgrade, killpg, netns sweep) stays as
is; the patch takes effect because `_probe_sandbox_prefix`
reads the constant at call time and the probe result is cached
once per process. This is the "remove the PID-ns cleanup"
mutation the task asks for (the production PID-namespace code
itself was not edited for the check).

Result: **2 tests run, 2 failures, 0 errors** (14.871 s).
Both fail at exactly the residual assertion, and nowhere
earlier — every prior assertion (passed, exit code / timed_out,
`COMBINED_NETNS_OK`, BEFORE != AFTER, proof file with
AFTER_NETNS) passed under the mutation, so the failure is the
cleanup and only the cleanup:

```
FAIL: test_combined_user_netns_escape_is_killed_on_normal_exit
  File ".../test_recovery.py", line 2572, in test_combined_user_netns_escape_is_killed_on_normal_exit
    self._wait_no_residual(marker)
  AssertionError: 0 == 0 : residual process for RELAYPATCH_R10_COMBINED_NETNS_11671: 11685

FAIL: test_combined_user_netns_escape_is_killed_on_timeout
  File ".../test_recovery.py", line 2616, in test_combined_user_netns_escape_is_killed_on_timeout
    self._wait_no_residual(marker)
  AssertionError: 0 == 0 : residual process for RELAYPATCH_R10_COMBINED_NETNS_T_11671: 11734
```

The surviving grandchild PIDs (11685 normal, 11734 timeout)
are the setsid-detached grandchildren inside the nested netns:
killpg cannot reach them (own session) and the netns sweep
cannot reach them (different netns from the run's own) — the
R6 blind spot, re-proved against a *genuinely created* nested
netns. With the PID namespace restored, both tests pass (§4).
The mutation driver's `finally` cleanup (`_kill_marker`) removed
both survivors; no residual process was left behind.

## §6 Files changed, suite and validator

- `relaypatch/tests/test_recovery.py` — before SHA256
  `ae361716cb90453441a250998ffc12493f7d4933da02f41d2a22db84d95d7e56`,
  129,392 B, 2,684 lines (Worker A state) → after SHA256
  `68e5ca7d52168da8f505b7e2588a360e397394cd1512db9ef7bb72c32a51481b`,
  139,608 B, 2,867 lines. New: `R10_COMBINED_NETNS_PROBE_TEMPLATE`,
  `_combined_netns_ids` helper, two combined-flags tests (§4).
  Corrected (wording only): R8 comment over
  `R7_SUBNETNS_PROBE_TEMPLATE`, `ExecutionSafetyTests` docstring
  R8 paragraph + R10 paragraph addition, both sub-netns test
  comments.
- `relaypatch/relaypatch/verification/verifiers.py` — before
  SHA256 `d39f9e78fbf09326611e7d5b5d5986f2485059a7305c0a5c1bb40e1a24a89113`,
  136,419 B, 3,060 lines (Worker A state) → after SHA256
  `8df19bf1ad4809294a8421dec1326ffc286a18a02fcf922e616b49477562ad23`,
  136,883 B, 3,067 lines. One R10 sentence in the
  `_run_restricted` docstring only; no logic, identity, lease,
  scan or tmpfs code touched.
- `artifacts/W14/release_decision.md` — after SHA256
  `7af6ead9f3aaaa784698cebd8284c607305ec3c92fc32cdda21b50215206e594`,
  39,017 B. New top section `## R10 更新` (R10 is the last
  round; Worker A cross-run summary + NETNS correction +
  verbatim correction list), dated R10 corrections appended to
  the "决定" W11 paragraph and the "局限与待办" W11 bullet.
  R9/R8/R7/R5 history chapters untouched.
- `artifacts/R10/extra_fixes_r10.md` — this file.
- Full suite (run by this worker, `cd relaypatch &&
  python3 -m unittest discover -s tests`): **315 tests, OK
  (skipped=2)** in 36.902 s — R9: 307; Worker A R10: 313; +2
  here. The 2 skips are pre-existing (live probe opt-in;
  setuid-bypass mutation unobservable on this host, R9 §1).
- Validator (`python3 artifacts/W13/validate_report.py`,
  re-run after the release_decision.md edits): **20/20 PASS,
  0 FAIL** (`ALL CHECKS PASSED`), including check 20
  `w11_status_consistent_with_evidence` (path (a)).
- Not touched: `tasks/progress.json`, `tasks/NEXT_ACTION.md`,
  `review_package.md`, `artifacts/R5/r5_evidence_index.md`,
  root `MANIFEST.sha256`, frozen `artifacts/W12/results/live3_run.json`
  and `artifacts/W12/make_live3_results.py`, `~/MEMORY.md`.

## §7 Remaining limitations

1. **True-root host:** the combined call succeeding was verified
   by GPT on the true-root host (verdict §三) and by this worker
   on the kuid-131072 VM (§3). The new tests assert the behaviour
   through the production path and should pass on GPT's host too,
   but they were not re-run there in this round.
2. **No network-escape claim:** the tests prove PID-namespace
   *cleanup* of nested-netns descendants, not network isolation
   of the nested netns itself. The nested netns is fresh (no
   interfaces) and the outer netns + sitecustomize blocker still
   apply, but no network probe was run from inside a nested
   netns in this round.
3. **Old wording survives elsewhere:** `artifacts/R1/review_package.md`
   (§2c) and `tasks/NEXT_ACTION.md` (§2c) still state the
   corrected claim as fact; they are other workers' files and are
   listed, not fixed, here. A review-package sweep before the R10
   send should correct or annotate them.
4. **Single-flag tests are partial evidence only:** the R7
   `NETNS_DENIED` tests prove the lone unshare is refused; they
   must not be cited again as proof that nested-netns creation
   is impossible — that is what the combined-flags tests are for.
5. **Worker A limitations stand:** lease-directory lifetime,
   scan scope/roots, live-ACL coverage, per-run tmpfs size — see
   `artifacts/R10/p1_r8_02_crossrun_fix.md` §6; not repeated here.
