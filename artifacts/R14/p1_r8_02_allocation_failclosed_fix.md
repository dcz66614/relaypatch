# R14 P1-R8-02 allocation fail-closed fix

This file records the R14 fix for the two fail-opens GPT reproduced with the final R13 wheel. It covers R14-01 through R14-07. R14-08 (manifest, release decision, indexes) is a different worker's job and is not covered here.

## Files changed

| File | Before (R13) | After (R14) |
|---|---|---|
| relaypatch/relaypatch/verification/verifiers.py | SHA256 36d19af7acf8fc69a94052e9c118c4699a8a64cfccd70adc04ac2c512d21c572, 215,970 B | SHA256 e5bb00f4bcd34f70a055a8bd06302a44037067953cde6c0ae17ad45b0c0ed618, 220,097 B |
| relaypatch/tests/test_recovery.py | SHA256 94b6d9b72a7ac3d5f317eb4300d0f7b97bb89e57f1843722a6e0b08228297809, 351,333 B | SHA256 8869fab060f6e5430d3a62aba31dcda67ff00e70772de8e582ca084cc3159149, 378,794 B |

Transcripts:

- Prefix (R13 product, fix not applied): artifacts/R14/r14_prefix_transcript.txt, SHA256 3c68f9a8f7752e9529bb0c4e87e48c26bacb7b8be9d94c43bfb3c67e603add3d, 13,683 B.
- Postfix (R14 product, fix applied): artifacts/R14/r14_postfix_transcript.txt, SHA256 1c30091a7ce813bba4350706160250bf1faa3f524fb2edc56249a54518601c08, 4,800 B.

The prefix run used the R13 product file. The build/lib copy hashes exactly to the R13 baseline (36d19af7...), so it served as the R13 source for the prefix check. It was swapped in for that run only, then the fixed file was restored and its hash checked again. The build/lib copy itself was not edited.

Nothing else was touched. MEMORY.md, tasks/progress.json, tasks/NEXT_ACTION.md, review_package.md, the main checklist, release_decision.md, the manifest, every artifacts/R13 file, the root MANIFEST.sha256, live3_run.json and make_live3_results.py are unchanged. All work was offline, with no model calls and no live calls.

## What was wrong

R13 had two /proc scans with different contracts.

_live_ids_in_proc_strict returned None when a single status entry could not be read, or when /proc could not be listed. _lease_is_stale used it, so the lease judgement was fail-closed.

_live_ids_in_proc skipped unreadable entries and returned an empty set when /proc could not be listed. _uid_in_use and _gid_in_use used it, and _id_usable used those, and _acquire_one_id used _id_usable. So the real allocation path read a blind scan as "nobody holds this identity".

The second problem sat in _lease_is_stale. Its caller-alive branch returned expiry plus grace for every lease without pidns or netns, including R11 leases that had recorded a sandbox_pid. A lease that had bound a sandbox was treated as if no sandbox had ever started.

## R14-01 and R14-02: the caller-alive lease branch

Function: _lease_is_stale, verifiers.py:3462. The old code set `bound = bool(data.get("pidns") or data.get("netns"))` and, when the tree was unknown and the caller was alive, returned `now > data["expires"] + _SANDBOX_LEASE_GRACE_SECONDS`.

The new code splits that test in two. `has_namespaces` keeps the old meaning. `has_sandbox_pid` is true when the lease recorded a sandbox_pid. When the tree is unknown and the caller is alive:

- A lease with a sandbox_pid returns LIVE. With no namespaces the tree can never be proven dead (_sandbox_tree_alive returns None, never False, for such a lease), so the reclaim condition, tree provably dead plus the strict scan confirming no live holder, can never be met while the caller lives. Expiry plus grace alone no longer reclaims it.
- Only a truly never-bound lease, no sandbox_pid and no pidns and no netns, can go stale past expiry plus grace while its caller lives. That is the run that never started a sandbox.

The _lease_is_stale docstring was rewritten to say this. The old wording said "caller alive, tree never bound, past expiry plus grace goes stale" without defining never bound. The new wording defines it as no sandbox_pid and no namespaces, and says a lease with a sandbox_pid stays live while its caller lives.

Before, an R11 lease with a live caller, a dead bootstrap, an expired lease and a live UID 60000 holder went stale. After, it stays live.

## R14-03: the allocation scan is fail-closed

Functions: _live_ids_in_proc (verifiers.py:2623), _uid_in_use (2906), _gid_in_use (2939), _id_usable (2996).

_live_ids_in_proc now delegates to _live_ids_in_proc_strict. The two scans had diverged, and the divergence was the bug, so there is now one scan and one contract. It returns None when /proc cannot be listed, and None when any single /proc/PID/status entry cannot be read with EACCES, EPERM, EIO or a malformed file. The one exception is unchanged: an entry that is provably gone (ENOENT and the path absent right now, see _scan_entry_is_gone) is skipped.

_uid_in_use and _gid_in_use now return bool or None. True means a name database hit or a live process holds the id. False means the scan completed and no live process holds it. None means the scan is unknown. The name database checks run first and still return True on a hit.

_id_usable treats None as unusable. It returns False when the in-use check is True or None, and only proceeds to the mappability check when the check is False.

Callers of the changed functions, checked by grep over the whole tree:

- _live_ids_in_proc is called only by _uid_in_use and _gid_in_use. Both return None when it returns None. No caller reads None as an empty set.
- _uid_in_use and _gid_in_use are called only by _id_usable in product code, plus tests. _id_usable treats None as unusable. The test helper _wait_until_identity_free in test_recovery.py also calls them; it was changed to treat None as blocked (`is not False`) instead of reading falsy None as free. That helper only runs on non-injected paths where the scan completes, so the change is a guard, not a behavior change in those paths.
- _id_usable is called by _select_one_id and by _acquire_one_id in both its branches (lease enabled and lease disabled). Both treat False as "skip this candidate", which is the fail-closed handling. No caller was left treating unknown as free.

## R14-04: a single unreadable status entry blocks the real acquire

This follows from R14-03. _acquire_one_id (verifiers.py:4040) was not restructured. It re-checks _id_usable under the lease lock for each candidate, and _id_usable now returns False for every candidate while the scan is unknown, because one unreadable entry makes the whole scan unknown and the scan cannot say which id the unreadable process holds. The acquire therefore raises RelayError instead of handing out any identity. The regression tests below drive the real _acquire_one_id and assert RelayError, not just _uid_in_use or _lease_is_stale.

## R14-05: an unlistable /proc blocks allocation and reclaim

This also follows from R14-03. os.listdir("/proc") failing makes _live_ids_in_proc return None, _uid_in_use and _gid_in_use return None, and _id_usable return False for every candidate, so _acquire_one_id raises RelayError. On the lease side, _lease_is_stale already returned LIVE when the tree scan could not list /proc, and the new holder checks below return LIVE when the strict holder scan is unknown. An unlistable /proc is never read as "nobody holds anything" on either side.

## R14-06: every stale verdict now needs a strict holder check

I audited every path that can free or hand out an identity. Two stale verdicts had no strict holder check, so I added one to each. After this change, every path that returns STALE in _lease_is_stale is preceded by a strict scan confirming no live process holds the lease's identity, or by a scan that returned unknown, which keeps the lease LIVE.

| Path | What is checked before STALE or hand-out |
|---|---|
| _lease_is_stale, tree provably alive | No reclaim. Returns LIVE whatever the expiry. |
| _lease_is_stale, tree provably dead, caller alive | No reclaim. Returns LIVE. The caller may still be tearing the tree down. |
| _lease_is_stale, tree provably dead, caller dead | New: returns _lease_identity_holder_dead(path). A complete namespace scan proves no tree member, not that no foreign process holds the identity. Unknown scan keeps the lease LIVE. |
| _lease_is_stale, tree unknown, namespaces recorded | No reclaim. Returns LIVE. |
| _lease_is_stale, tree unknown, no namespaces, caller alive, sandbox_pid recorded | No reclaim. Returns LIVE (R14-01/R14-02). |
| _lease_is_stale, tree unknown, no namespaces, caller alive, truly never bound | New: past expiry plus grace, then returns _lease_identity_holder_dead(path). A foreign holder keeps the lease LIVE. |
| _lease_is_stale, tree unknown, no namespaces, caller dead | Unchanged from R12/R13: sandbox_pid alive keeps it LIVE; unexpired keeps it LIVE; past expiry returns _lease_identity_holder_dead(path). |
| _lease_is_stale, caller liveness unknown | No reclaim. Returns LIVE. |
| _lease_is_stale, unparsable file | No identity is named, so no holder check applies. Stale only once the file is older than a full TTL by mtime. Unchanged. |
| _acquire_one_id, lease enabled | _id_usable (fail-closed scan) for each candidate, then _lease_is_stale, then O_EXCL create under the lease lock. |
| _acquire_one_id, lease disabled | _id_usable only (fail-closed scan). No lease file is created. |
| _select_one_id (advisory only) | _id_usable plus _lease_is_stale. It takes no lease, so its answer is not a reservation. |
| bind_sandbox_pid, _renew_lease_files | A foreign lease file is unlinked only when _lease_is_stale returns True. A live foreign lease raises RelayError instead. |
| _release_lease_files | Only unlinks files naming this run_id. It never reclaims a foreign identity. |
| _lease_identity_holder_dead | Strict scan only. Unparsable lease name or unknown scan returns False, treated as alive. Unchanged. |

## Repro 1: GPT's allocation repro, before and after

Same script both times (repro 1 in the transcripts): a real live UID/GID 60000 holder, EACCES injected on that holder's /proc/PID/status read only, then the real _acquire_one_id with the candidate list forced to 60000 (source 'forced-test-candidate'). No production function was modified; only the system file read was fault-injected.

Before (R13 product):

```
candidate_has_passwd_account=False
holder_pid=15442
holder_status_readable_before_injection=True
strict_scan_after_injection=None
uid_in_use_after_injection=False
id_usable_after_injection=True
preconditions:
  caller_alive=True
  holder_uid=60000
  R11_namespace_fields_absent=True
  lease_expired=True
strict_scan_unknown=True
best_effort_uid_in_use=False
lease_stale=True
second_acquire_result=(60000, 'forced-test-candidate')
new_lease_run_id=r13-second-run
live_holder_still_running=True
RESULT:
IDENTITY_REUSED_WHILE_LIVE_UID_HOLDER_EXISTS=True
```

After (R14 product):

```
candidate_has_passwd_account=False
holder_status_readable_before_injection=True
strict_scan_after_injection=None
uid_in_use_after_injection=None
id_usable_after_injection=False
strict_scan_unknown=True
best_effort_uid_in_use=None
lease_stale=False
second_acquire_result=RelayError: isolation_violation: no safe sandbox uid available (no usable subordinate range and no free, mappable id in the reserved range 60000-61183); refusing to run
new_lease_run_id=None
live_holder_still_running=True
RESULT:
IDENTITY_REUSED_WHILE_LIVE_UID_HOLDER_EXISTS=False
```

The strict scan already returned None in R13. What changed is that the allocation path now reads None as unknown instead of skipping past it, and the lease now reads the caller-alive expired R11 lease as live instead of stale. Either fix alone would have blocked this exact repro; both were needed because each fail-open could fire on its own.

## Repro 2: GPT's caller-alive lease repro, before and after

R11 lease, caller alive, bootstrap dead, expires plus grace expired, a real live UID 60000 holder, strict scan able to see the holder.

Before (R13 product):

```
caller_alive=True
sandbox_pid_dead=True
r11_lease_has_namespaces=False
strict_scan_contains_live_uid_holder=True
tree_alive=None
lease_stale=True
```

After (R14 product): identical preconditions, `lease_stale=False`.

## New tests (R14-07)

Thirteen new tests, all prefixed test_r14_*, all in test_recovery.py in the ExecutionSafetyTests class (helpers at 6285, tests at 6368 to 6783). Every test drives the real _acquire_one_id, not just _uid_in_use or _lease_is_stale. Direct lease and scan judgements sit alongside the acquire calls as the pre-fix discriminators, the same pattern the R13-04 test used, because a visible live holder blocks the acquire through _id_usable on its own and would otherwise mask the lease bug.

| Test | GPT regression | Pre-fix | Post-fix |
|---|---|---|---|
| test_r14_r11_lease_caller_alive_expired_live_holder_not_stale | 1 | FAIL (lease went stale) | ok |
| test_r14_r11_lease_caller_dead_expired_live_holder_not_stale | 2 | ok (pin; held on R13 via the strict holder check) | ok |
| test_r14_r11_lease_caller_alive_expired_no_holder_stays_live | R14-02 sharp end | FAIL (lease went stale, acquire took 60000) | ok |
| test_r14_r11_lease_caller_alive_never_bound_expired_goes_stale | R14-01 pin | ok (pin; truly never-bound reclaim still works) | ok |
| test_r14_acquire_uid_single_status_eacces_refuses_60000 | 3 | FAIL | ok |
| test_r14_acquire_uid_single_status_eperm_refuses_60000 | 3 | FAIL | ok |
| test_r14_acquire_uid_single_status_eio_refuses_60000 | 3 | FAIL | ok |
| test_r14_acquire_gid_single_status_eacces_refuses_60000 | 4 | FAIL | ok |
| test_r14_acquire_gid_single_status_eperm_refuses_60000 | 4 | FAIL | ok |
| test_r14_acquire_gid_single_status_eio_refuses_60000 | 4 | FAIL | ok |
| test_r14_never_bound_lease_live_while_foreign_holder_alive | R14-06 | FAIL | ok |
| test_r14_bound_dead_tree_live_while_foreign_holder_alive | R14-06 | FAIL | ok |
| test_r14_acquire_proc_listdir_failure_refuses_allocation | 5 | FAIL | ok |

Totals: pre-fix 11 fail and 2 pass (the two pins); post-fix 13 pass in 3.9 seconds. The two pins are honest pins, not discriminators: the caller-dead case already held on R13, and the never-bound reclaim is behaviour the fix must preserve. All six GPT required regressions are covered, with EACCES, EPERM and EIO variants for both uid and gid.

Two notes on the test design. First, in the unreadable-holder and listdir cases the acquire raises RelayError rather than returning a different id, because an unknown scan cannot prove any candidate free. The tests assert RelayError and that no 60000 lease file was created. Second, the no-holder caller-alive test (test 3 above) is the sharp end of R14-02: the lease stays live even with no holder at all, because the tree can never be proven dead without namespaces. That is a deliberate availability cost, listed below.

## One R12 test changed, and why

test_r12_expired_lease_not_reused_when_proc_scan_fails (test_recovery.py:5455) conflicted directly with GPT's P1 R14-05. Its R12 expectation was that a second acquire succeeds with a different identity while /proc is blind, relying on the live lease file as the backstop for the victim identity and on best-effort allocation for the rest. R14-05 says a blind /proc must refuse allocation entirely, so no different identity can be handed out either.

I changed the test to assert RelayError from _acquire_sandbox_outer_ids() instead of asserting a different uid. The safety property it guards is preserved in a stronger form: the victim identity is never reused, because nothing is handed out at all. The setup, the orphan assertions and the cleanup are unchanged. The updated test fails on the R13 product (the best-effort acquire succeeds and returns a different uid, so assertRaises fails) and passes on R14. This is a contract change mandated by a P1 verdict item, not a weakened assertion to get the suite green. The availability cost is listed below.

No other existing test was changed. The only other test edit is the _wait_until_identity_free guard described above.

## Mutation tests

Each mutation reverted one fix point in the final file, ran the 13 new tests, and restored the fixed file with its hash checked after (e5bb00f4... each time).

| Mutation | What was reverted | Result |
|---|---|---|
| A | The sandbox_pid gate in _lease_is_stale (R14-01/R14-02), holder checks kept | 1 fail: caller_alive_expired_no_holder_stays_live. The live-holder caller-alive test still passed, because the R14-06 holder check blocks it independently. Two gates cover that case. |
| B | The allocation scan: _live_ids_in_proc back to best-effort, _id_usable back to truthiness (R14-03/R14-05) | 7 fail: all 6 unreadable-holder tests plus the listdir test. The updated R12 proc-fail test also failed under this mutation. Lease tests passed. |
| C | The never-bound holder check in _lease_is_stale (R14-06) | 1 fail: never_bound_lease_live_while_foreign_holder_alive. |
| D | The tree-dead holder check in _lease_is_stale (R14-06) | 1 fail: bound_dead_tree_live_while_foreign_holder_alive. |

Each fix point carries at least one test that fails without it.

## Full suite

Command: `cd relaypatch && python3 -m unittest discover -s tests -v`.

Final tree: Ran 385 tests in 207.561s, OK (skipped=2). R13 baseline was 372; 385 is 372 plus the 13 new tests. All 10 R13 tests pass. ExecutionSafetyTests: 102 ok in this run, with 3 pre-existing ResourceWarning lines for unclosed files (tests still ok) and 1 pre-existing skip (host already sets NoNewPrivs=1, so the setuid bypass is unobservable here). No load flakes appeared in this run; no test names were dropped from the record.

An earlier full-suite run on the intermediate tree (before the R14-06 holder checks and before the R12 test update) showed the one conflict this fix resolves: test_r12_expired_lease_not_reused_when_proc_scan_fails errored with RelayError, because the acquire now refuses instead of returning a different uid. That run was 383 tests, 1 error, and the error is the R14-05 contract change, not a product defect.

## Remaining limitations

- Availability cost of R14-05. A blind /proc refuses the whole run with RelayError instead of allocating a different identity. Any transient /proc read problem that makes the strict scan unknown has the same effect: one unreadable status entry blocks every candidate, not just the affected id, because the scan cannot say which id the unreadable process holds.
- Availability cost of R14-02. A bound lease whose caller is still alive never goes stale, even past expiry with no live holder. Reclaim waits for the caller to die. In practice the caller releases the lease in its finally block; a caller that was killed is dead, so the caller-dead path applies. A caller process that lives on after orphaning a tree, without releasing, blocks that identity until it exits.
- The strict scan has one tolerated exception, unchanged from R12/R13: an entry that is provably gone (ENOENT and the path absent right now) is skipped. A process that exits between the listing and the read holds nothing.
- _uid_in_use and _gid_in_use returning None is a new contract for their callers. Product callers were all checked. Any future caller must treat None as "may be in use", never as free.
- The R14-06 holder checks add one strict /proc scan to two stale paths. The cost is the same order as the scans _lease_is_stale already does.
- Tested on Python 3.12.3 on this VM only. The R13 limits still stand: Python 3.11 and Windows untested, no per-run cgroup pids.max, live3 still inconclusive. The wheel rebuild, manifest sync and release decision are R14-08, a different worker's job.
