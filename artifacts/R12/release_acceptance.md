# RelayPatch R12 — Release Acceptance (Worker D, 2026-11-29)

Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no live probe, no ChatGPT, no browser
task, no API keys read, no GitHub upload, `~/MEMORY.md` untouched,
`tasks/progress.json` and `tasks/NEXT_ACTION.md` untouched,
`artifacts/R1/review_package.md` untouched (Worker E's),
`artifacts/W14/release_decision.md` untouched (Worker B's R12-05 sync,
already final), `artifacts/R11` untouched.
Acceptance run: 2026-11-29 ~21:33–21:34 UTC (W14 script); finalisation
~22:55–23:02 UTC after the coordinator's fix-up release.

## Status (read first): W14 OFFLINE ACCEPTANCE PASSED 12/12 — but the post-build full suite is NOT green in Worker D's final run

The R12 wheel passed the 12 offline W14 acceptance steps from a clean
venv (exit 0, `ALL RC CHECKS PASSED`, `all_passed: true` in
`install_matrix.json`), with core negative cases 10/10, the adapter
5/5 comparison, the unpack byte-identity checks, and the secrets
rescan with 0 true hits — all performed by Worker D in this task.
**However, the post-build full-suite re-run on the final tree FAILED
in Worker D's hands (see §5): `Ran 361 tests in 182.394s, FAILED
(failures=4, skipped=2)`.** The same tree passed the full suite in
other runs (Worker A, the fix-up worker, and one of Worker D's own
runs — §5.1), and the four failing tests pass targeted in isolation
(§5.2), so this is a load-dependent flake pattern, not a
deterministic product regression — but it is recorded here as a
failure, not smoothed over. Whether this candidate may be published
remains subject to the R12 final review (`FINAL_VERDICT: PASS`
required) — this acceptance alone is not a publication decision, and
the suite flake history (§5) is part of what the review must weigh.

Context: R11 final review FAIL (`FINAL_VERDICT: FAIL`,
`artifacts/R11/gpt_r11_verdict.md`, 11,352 B, SHA-256
`bee94b99…`). IPC namespace (`-i` + `/dev/mqueue` remount), POSIX MQ,
System V IPC, and residual-scan fail-closed are CLOSED and were not
redone. The only open blocker was the lease lifecycle (P1-R8-02),
fixed by Worker A in R12 (evidence
`artifacts/R12/p1_r8_02_lease_failclosed_fix.md`, 35,237 B, SHA-256
`e4c197b7…`): R12-01 parent-death pipe fail-closed (8 tests), R12-02
caller PID via a per-call channel, never the global environ (5
tests), R12-03 lease bound to the verifiable whole tree with stale
fail-closed (6 tests), R12-04 deterministic startup-window death
tests (6 tests) — 25 new tests, all in ExecutionSafetyTests.
`verifiers.py` SHA `9a4689c7…`, 4,477 lines, 205,923 B;
`test_recovery.py` (Worker A) SHA `cf4f8df9…`, 5,957 lines, 283,621 B.
Worker A reports: full suite Ran 361 OK (skipped=2),
ExecutionSafetyTests 82 by loader count, validator 20/20.
R12-05 doc sync is DONE by Worker B (`release_decision.md` now
47,645 B, SHA-256 `15f8adc8…`). live3 formal conclusion remains
**INCONCLUSIVE**, unchanged.

## 0. Method note: why the W14 script was not run verbatim, and the hold

`artifacts/W14/accept_release_candidate.py` run as-is would violate
the R12 iron rules: it rebuilds into `relaypatch/dist/` (overwriting
the old wheel file), copies the new wheel over
`artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
(same filename as the old wheel), and `run_rc_negative_cases.py`
overwrites `artifacts/W14/release_candidate/negative_cases.json`. So
the 12 offline steps were run through adapted copies in `/tmp`
(`/tmp/r12_accept.py`, `/tmp/r12_negative_cases.py`, adapted from the
W14 originals) whose changes vs. the W14 originals are path
redirections (verified by `diff -u`, only the hunks below):
`RC_DIR` → `artifacts/R12/release_candidate/`, venv →
`/tmp/relaypatch-rc-venv-r12`, workdir → `/tmp/rc-work-r12`, wheel
build `-w` → `/tmp/r12-wheel-dist` (same
`python3 -m pip wheel . --no-deps --no-build-isolation` command; the
new wheel is globbed from the build dir while `old_wheel_info` is
still captured from `relaypatch/dist/` before the build, and the
recorded `wheel.file` is the R12 candidate path), negative-cases
script → `/tmp/r12_negative_cases.py` with its output → the R12 dir,
`ROOT` set explicitly (the `/tmp` copies break the original
`parents[2]` calculation), and the experiment label → "R12
release-candidate acceptance". All step logic, assertions,
thresholds and the `openai==3.57.0` SDK install are unchanged. The
W14 originals were not edited (hashes re-checked after the run:
`accept_release_candidate.py` `1babf077a…`,
`run_rc_negative_cases.py` `58eeb7f0…`,
`run_rc_live_probe.py` `734e8794…`).

One further change, required by this task (not a path redirection):
the no-live branch of step 13 now records the P1-R5-02 exemption
instead of "--live not passed" — `live: {"ran": false, "exempted":
true, "reason": "live probe exempted per P1-R5-02: adapter modules
byte-identical to W14 probe-passed wheel; re-checked R12 vs R11
wheel; see artifacts/R6/live_probe_exemption.md", "evidence":
"artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate":
0.0001198}`. The "re-checked R12 vs R11 wheel" phrase in that
record is **true when written**: the adapter re-check (§3.2) was
performed by Worker D in this same task before this file was
finalised. The step was **not** run and is **not** recorded as PASS;
it is recorded as exempted, with evidence.

One environment note (not a product failure): the `openai==3.57.0`
SDK install in step 3 returned rc=0; no model call and no live call
was made.

The `package-check.json` limitation about the live probe is written
in the R12 wording (no live probe ran in R12; exemption per
P1-R5-02, with the adapter re-check explicitly marked DONE in this
task) instead of the inherited "beyond the two-provider live probe"
phrasing, which is false for R12 — same correction R6/R7/R8/R9/R10/
R11 made for their rounds. The limitation was edited after the
acceptance script ran (the script itself writes the generic
wording); the wheel hash/size in that file are the script's own
values, untouched by the edit.

### The hold, and why no rebuild was needed

The wheel was built at 21:33 UTC as a scratch build. At 21:47 UTC
the coordinator held finalisation: its own verification had found
the standalone ExecutionSafetyTests run failing 4–5 tests (varying
between runs) even though the full suite passed 361 OK, and a
fix-up worker was dispatched. Worker D stopped finalising (no
manifest, no acceptance doc, no package-check finalisation) and
reported status. At 22:55 UTC the coordinator released the hold:
the fix-up was DONE and verified from disk, `verifiers.py` is
**UNCHANGED** (SHA-256
`9a4689c73f2d09da0f6a70550ec4c6688a375508733088dd38954d3603d6b0bf`,
205,923 B — Worker D re-verified this hash itself, §2), so the
scratch wheel is the FINAL wheel and no rebuild was needed. Only
`test_recovery.py` changed (now `fb68d540…`, 301,400 B, 6,308
lines), plus the new addendum
`artifacts/R12/r12_standalone_fixup.md` (18,388 B, SHA-256
`21cbc407…`). The fix-up, its verification, and the flake history
are recorded in §5 — including Worker D's own final-tree suite run,
which FAILED again (§5.2).

## 1. Freeze — current (post-fix, post-fix-up) source tree

No git repository exists under the handoff root (`git status` → "not
a git repository"), so the freeze is a file list + SHA256, measured
on disk in this task (all values below were recomputed from disk,
not copied from the task brief; a post-finalisation re-measurement
returned the same values):

| File | SHA256 | Size |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `9a4689c73f2d09da0f6a70550ec4c6688a375508733088dd38954d3603d6b0bf` | 205,923 B |
| `relaypatch/tests/test_recovery.py` | `fb68d54023f671a6d7ca9b374e1e59677fbefc449235ce4eb90347290642cc26` | 301,400 B |
| `relaypatch/relaypatch/report.py` | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | 56,763 B |
| `artifacts/W13/report.json` | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | 36,310 B |
| `relaypatch/examples/report.html` | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | 29,271 B |
| `artifacts/W12/live3.md` | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | 36,528 B |
| `artifacts/W13/validate_report.py` | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` | 25,615 B |
| `artifacts/W13/report_validation.json` | `3e61b3cc2d015d7677ee31745bfd51ea8dc8846bf43a59bcee9dd3fc82e5e7fe` | 3,141 B |
| `artifacts/W14/release_decision.md` | `15f8adc83f7cd114ea7118a23771cbad146f9315a53dba700c15f3fae4762298` | 47,645 B |
| `artifacts/R1/review_package.md` | `f54d40c2c1d923b80836f2919446693a26ce9079ddaef97218cf00a4d8829831` | 144,129 B |
| `MANIFEST.sha256` (root freeze snapshot) | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | 9,604 B |

Notes on the freeze values:

- `live3.md` is `019b3ea6…` — the current hash, **not** the R5 value
  `563a37a6…`. It was measured on disk in this task, before and after
  the build (identical).
- `review_package.md` is `f54d40c2…` — the current disk hash (the R11
  section is included; the R12 section is Worker E's, not this
  task's; unchanged by this task).
- `release_decision.md` is `15f8adc8…` — the current disk hash (the
  R12-05 sync by Worker B is included; unchanged by this task).
- `test_recovery.py` is `fb68d540…` — the POST-FIX-UP hash. Worker
  A's pre-fix-up value was `cf4f8df9…` (283,621 B, 5,957 lines); the
  fix-up changed tests only (+17,779 B, 6,308 lines). `verifiers.py`
  is byte-identical to Worker A's value, so the wheel built from
  Worker A's tree is the final wheel (§0, §2).
- Root `MANIFEST.sha256` was **not modified** (hash above, unchanged
  before and after this task).

Freeze checks performed on disk (pre-build, re-checked post-fix-up
where noted):

- `verifiers.py` contains the R12 mechanisms: `PR_SET_NO_NEW_PRIVS`
  (9 occurrences in the packaged wheel, §3.3), both unshare
  candidates with `"-i"` (`_SANDBOX_PREFIX_CANDIDATES`, packaged
  wheel :774–775), `PR_SET_PDEATHSIG` (11 occurrences in the
  packaged wheel — R11 had 12; R12 restructured the checks),
  `_SANDBOX_LEASE_RENEW_INTERVAL_SECONDS = 60`,
  `_lease_data_home()` / `sandbox-leases-<uid>`; and **zero**
  `RELAYPATCH_CALLER_PID` / `_parent_pid` references (the R12-02
  removal, verified by grep returning nothing on disk).
- **Whole-tree phrase check — reported exactly, not as zero:** the
  task brief asked for 0 hits for `whole-tree` / `whole tree` /
  `完整终止` in the embedded `verifiers.py`. The measured result is:
  `whole-tree` 0, `whole_tree` 0, `完整终止` 0 — but **`whole tree`
  (space-separated) 3 hits**, on disk and in the packaged wheel
  (lines 846, 1792, 4006). All three are comments/docstrings
  describing the R12-03 design ("the binding is now to the
  verifiable whole tree", "a lease can prove the whole tree is
  alive", "whole tree, not one bootstrap pid") — the intended R12
  terminology, matching Worker A's evidence file, which uses the
  same phrase throughout §R12-03. The R11 zero-hit result does not
  carry over because R12 deliberately binds the lease to the whole
  tree (pidns/netns). This is a terminology change, not a defect,
  and it is **not** written here as 0 hits.
- `report.py` contains `CORRECTED_VERDICT_REASON` (3 occurrences)
  and `CORRECTED_STRICT_READING_NOTE` (3 occurrences).
- `artifacts/W13/report.json`: `verdict.verdict == "INCONCLUSIVE"`,
  `verdict.reason` is the corrected fee composition (249 re-attempted
  jobs $0.0196632 + 51 single-call orphans $0.0029822, the two sum to
  $0.0226454); old phrase `first-attempt costs of re-attempted jobs
  0.0226454` absent. (Covered by the validator, §5.3, which passes
  `verdict_reason_fee_composition_correct`.)
- `relaypatch/examples/report.html`: INCONCLUSIVE (5 occurrences), no
  `verdict PASS` string (0 occurrences).
- Validators: `python3 artifacts/W13/validate_report.py` → **20/20
  PASS** (20 `^PASS` lines, 0 `^FAIL` lines, `ALL CHECKS PASSED`),
  run after the finalisation (§5.3).

## 2. Wheels — old (not candidates) vs. new (R12 candidate)

| Wheel | Location | SHA256 | Size |
|---|---|---|---|
| **Old — NOT A CANDIDATE** | `relaypatch/dist/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — NOT A CANDIDATE** (identical copy) | `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — SUPERSEDED** | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7` | 124,292 B |
| **Old — SUPERSEDED** | `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `f6cb106ad092c75fb5f46455d73e5ff06e30353fd625fa2871c89a190fb376aa` | 125,927 B |
| **Old — SUPERSEDED** | `artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `2887c2531709b750370e068ee303e520922e23ba66a28683f515e2e721dad209` | 127,932 B |
| **Old — SUPERSEDED** | `artifacts/R8/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e865d4de275e6dc33e122cb5f82b2ebe275a81482bcda099a191c5439039b97` | 133,312 B |
| **Old — SUPERSEDED** | `artifacts/R9/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `d33cf1b0834678b08f066360bd599d8d4ca14dfa97ce30c8ff94866ead25dee8` | 139,415 B |
| **Old — SUPERSEDED** | `artifacts/R10/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `51d5f394c2e3abeef08f76606e553da703bc9d03d6202d49692b3b582b42f44c` | 148,517 B |
| **Old — SUPERSEDED** | `artifacts/R11/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `ab753a971ea52e88645e4379ee5df90de24e3f5ca1ffa50ceae5338f48351a59` | 160,100 B |
| **New — R12 candidate** | `artifacts/R12/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `ebf9c9583c18386423624855baba71678970d7e6d04dc1e158a8059b7a76607f` | 165,971 B |

Old-wheel disposition: **not deleted, not overwritten, not renamed,
not masked.** All nine old copies remain byte-identical (same SHA256
before and after this task; the post-finalisation re-listing matches
the pre-build measurement). The R11 wheel is now labelled SUPERSEDED
(its packaged `verifiers.py` lacks the R12 lease fail-closed
mechanisms); the W14 copies remain the probe-passed wheels
referenced by the P1-R5-02 exemption linkage. The
`artifacts/W14/release_candidate/`, `artifacts/R5/` …
`artifacts/R11/release_candidate/` directories are untouched.

New wheel build: `cd relaypatch && python3 -m pip wheel . --no-deps
--no-build-isolation -w /tmp/r12-wheel-dist` (setuptools 68.1.2, wheel
0.42.0, Python 3.12.3), built 2026-11-29 21:33 UTC. **The candidate
is the wheel the acceptance run actually built and installed:
`ebf9c958…`, 165,971 B, 41 entries** (entry count confirmed by
unpack re-check in this task, §3.3). No rebuild was performed after
the fix-up because the fix-up changed no shipped file (§0) — Worker
D verified the wheel hash itself (`ebf9c958…`) and the unpacked
wheel's `verifiers.py` hash (`9a4689c7…` = disk) after the release.

New candidate manifest: `artifacts/R12/release_candidate/manifest.json`
(new wheel + old wheels + freeze hashes + acceptance pointer; SHA256
`b1cce362add6aabf747050d6b11edd9777d677e701a9436f15162575ab1d0ad2`,
4,492 B).

## 3. W14 acceptance — 12 offline steps re-run from the installed wheel (+ step 13 exempted, re-check DONE)

Clean venv: `/tmp/relaypatch-rc-venv-r12`, Python 3.12.3; wheel installed with
`pip install --no-index`; `openai==3.57.0` installed per the W14 script
(rc=0; no model call, no live call was made). Workdir `/tmp/rc-work-r12`
(outside the source tree, `PYTHONPATH` stripped). Command:
`python3 /tmp/r12_accept.py` (no `--live`), exit 0, `ALL RC CHECKS PASSED`.
Full step output is in `artifacts/R12/release_candidate/install_matrix.json`
(`all_passed: true`; SHA256
`bd685948a8532bfc59e1818cbf69462fe16a38955652822e43ad1952a70ab529`,
2,718 B).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w /tmp/r12-wheel-dist` → `relaypatch-0.0.1-py3-none-any.whl`, 165,971 B, sha256 `ebf9c9583c183864…`; copied to `artifacts/R12/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv `/tmp/relaypatch-rc-venv-r12`, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R12 copy) rc=0 — **10/10** (see §3.1). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: schema version, live budget $0, max single $0, gpu 0, publish/send/telemetry false, decimal budgets — failed: [] (`config_check.json`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`). |
| 13 | `live_two_provider_end_to_end` | **EXEMPTED — NOT RUN (re-check DONE)** | No `--live` passed and no live call was made. Per P1-R5-02 (`artifacts/R6/live_probe_exemption.md`) the step is recorded as exempted in `install_matrix.json` with evidence and `probe_cost_usd_list_estimate` 0.0001198. The adapter 5/5 re-check that supports the exemption for the R12 wheel **was performed in this task (§3.2)**. This is an exemption record, **not** a passed live probe. No keys were read. |

**Acceptance conclusion: 12/12 offline steps passed; step 13 exempted
(not run) with its supporting adapter re-check DONE. This is NOT 13/13,
and it is not a publication decision.** The post-build full suite is
reported separately in §5, where it FAILED in Worker D's final run —
that failure does not change the 12/12 step results above, and the
12/12 does not erase the suite failure.

### 3.1 Core negative cases — 10/10

From `artifacts/R12/release_candidate/negative_cases.json`
(`all_passed: true`, SHA256
`e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` —
byte-identical to the R11 file, same cases and same results, read back
by plain viewing):
`validate_request_missing_model`,
`adapter_config_unknown_provider`, `map_error_401_authentication_no_retry`
(401 → `authentication_error`, no retry), `map_error_429_rate_limited_retry`
(429 → `rate_limited`, retry allowed), `stale_delta_rejected`,
`duplicate_offer_ack_idempotent` (state `OFFERED`), `complete_wrong_answer_fails_closed`
(`passed=False`), `stale_receiver_epoch_rejected`,
`unknown_revision_stays_unknown`, `invoke_native_unsupported`.

### 3.2 Adapter re-check (R12 vs R11) — DONE, 5/5 identical

Unpacked the R12 wheel read-only and the R11 wheel read-only;
per-file SHA256 compared (re-done in a single exec session after the
finalisation, with both wheels unpacked fresh — see the incident note
below):

| File (`relaypatch/adapters/…`) | SHA256 — R12 wheel | SHA256 — R11 wheel | Identical |
|---|---|---|---|
| `__init__.py` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | YES |
| `base.py` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | YES |
| `capabilities.py` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | YES |
| `openai_compatible.py` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | YES |
| `probe.py` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | YES |

**Result: 5/5 adapter files byte-identical (same SHA256).** The five
hashes are also exactly the W14 probe-passed values in
`artifacts/R6/live_probe_exemption.md` §2, so the R12 adapters are
byte-identical to the W14 probe-passed wheel directly as well as to
R11. The P1-R5-02 exemption chain remains valid. `manifest.json`
(`live_probe.adapter_recheck`) and `package-check.json` (limitation
wording) record this measured result.

Incident note (caught, not hidden): the first adapter re-check
attempt after finalisation compared empty strings — `/tmp` is not
shared across exec sessions on this VM (AGENTS.md 2026-11-26
lesson), so the earlier `/tmp/r12-wheel-scan` and
`/tmp/r11-wheel-scan` directories no longer existed and both
`sha256sum` calls failed. The "YES" output from that attempt was
bogus. Worker D re-did the comparison properly in a single exec
session (unpack both wheels, compare, all in one command); the 5/5
table above is from that redone check, with real hashes printed.

### 3.3 Unpack check — DONE, all byte-identical

Unpacked the R12 wheel read-only (41 entries, confirmed — the entry
list is §2's list): packaged `report.html` SHA256 `1fd5393f…` =
disk, INCONCLUSIVE (5 occurrences), no `verdict PASS` (0
occurrences); packaged `verifiers.py` SHA256 `9a4689c7…` = disk,
contains `PR_SET_NO_NEW_PRIVS` (9×), both unshare candidates with
`"-i"` (:774–775), `PR_SET_PDEATHSIG` (11×), `whole-tree` /
`whole_tree` / `完整终止` 0 hits and `whole tree` 3 hits (see §1 —
the three are R12-03 design comments); packaged `report.py` SHA256
`9463bdd5…` = disk, contains `CORRECTED_VERDICT_REASON` (3×) and
`CORRECTED_STRICT_READING_NOTE` (3×). Full-wheel R12-vs-R11 entry
diff: only `relaypatch-0.0.1.dist-info/RECORD` and
`relaypatch/verification/verifiers.py` differ; 39 entries identical,
no entries added or removed — exactly as expected, since R12 changed
only `verifiers.py` in shipped code (`test_recovery.py` is not
shipped in the wheel, and the fix-up changed only tests).

### 3.4 Secrets rescan — DONE, 0 true hits

Strict patterns on the unpacked wheel **and** on the R12 candidate
directory (`sk-[A-Za-z0-9_-]{20,}`, `sk-proj-`, `AKIA[0-9A-Z]{16}`,
`ghp_`, `github_pat_`, `BEGIN … PRIVATE KEY`, `xox[baprs]-`,
`sk-ant-`, `AIza`): **0 hits** in both places. Bare `sk-`
occurrences in the unpacked wheel: **12 total, all non-credentials**
— 6× `sk-condition` (in `task-condition` identifiers: `report.py` ×3,
`report.html` ×3), 2× `sk-unit` (in `task-unit`: `report.py` ×1,
`report.html` ×1), 2× `sk-a` identifiers
(`contracts/test_vectors.json` ×2), 1× `sk-budget` (in `task-budget`,
`runtime.py` ×1), 1× the `bad_adapter` fixture token in
`adapters/probe.py:129` (20 chars total, 17 after the `sk-` prefix —
below the strict-shape threshold, a test fixture passed as `api_key=`
to `OpenAICompatibleAdapter` in the authentication-error probe step,
never sent anywhere; no live call was made). Same 12-count
composition as R9/R10/R11. No live-probe evidence exists in the R12
candidate dir (no live run), so the W14 failure mode (provider error
text with a masked test key in evidence files) cannot recur here.

## 4. /tmp wording — unified per the R11 canonical (Worker C)

Per `artifacts/R11/tmpfs_wording_canonical.md` §1 (standard
paragraph, quoted for the /tmp half; the IPC and lease sentences are
updated per the R11 dated notes, as Worker C's own addendum to the
IPC evidence file directs):

> 自 R10 起（仅 full tier），每 run 的 launcher 在 mount 树私有化后，于 /tmp 与 /dev/shm
> （/dev/shm 经 realpath 解析，若不存在则跳过）各挂一个 fresh 空 tmpfs
> （`size=256M,mode=1777`，`NOSUID|NODEV`，无 `NOEXEC`），只把本 run 的工作树与 run 目录
> （及 `_SANDBOX_TMP_BIND_BACKS` seam 额外项，生产为空）绑回；宿主 /tmp、/dev/shm 的内容
> 在 run 内不可见。/var/tmp 由 /var 遮盖，同样不可见。因此 R6–R10 文件中
> “/tmp 外部工作树可读 / /tmp 树外可读”作为保留限制的表述自 R10 起撤回
> （仅指 full tier 的 /tmp、/dev/shm、/var/tmp 三处）；它不扩大为
> “工作树外一切皆不可读”：未被遮盖、未被 tmpfs 覆盖的路径上，world-readable 文件仍可见、
> 可读（命令以降权非 root uid 运行、supplementary groups 已清空，故仅 world-readable 可读；
> 0600 私有文件与 0640 group 文件仍不可读）。

**This file therefore does NOT list "/tmp outside the worktree is
readable" as a retained limitation** — that wording is withdrawn as of
R10 (full tier, /tmp + /dev/shm + /var/tmp only). What remains true,
narrowed to the canonical §2(b) class-3 paths, is: on paths neither
covered by tmpfs nor by mount-cover, world-readable files remain
visible/readable (0600 private and 0640 group files still unreadable).
R12 changes nothing about /tmp, /dev/shm, or /var/tmp handling; the
R11 canonical stands unchanged, including the dated notes that the
IPC sentence now reads "fixed by Worker A, pending R11 final review
裁定" (now pending the R12 final review instead) and the tempdir
lease-directory row is superseded by the lease directory move to
`~/.local/share/relaypatch/sandbox-leases-<uid>`. This unification
changes wording only; it does not close P1-R8-02, does not change the
R11 `FINAL_VERDICT: FAIL`, and does not change GitHub public upload
NOT APPROVED.

## 5. Regression check — the flake history, honestly

### 5.1 Every full-suite / standalone run on the R12 tree, in order

No run is omitted. "D" = Worker D (this task), "A" = Worker A, "C" =
the coordinator, "F" = the fix-up worker. All counts are the counts
actually observed in that run.

| # | When / by whom | Command | Result |
|---|---|---|---|
| 1 | Worker A, final | full suite | **Ran 361 in 225.169s, OK (skipped=2)** — transcript `artifacts/R12/r12_full_suite_transcript.txt` |
| 2 | Worker A, final | 25 new tests | **Ran 25 in 129.708s, OK** — transcript `artifacts/R12/r12_postfix_transcript.txt` |
| 3 | D, post-build run 1 | full suite | **FAILED (failures=2, skipped=2)** — failure names NOT captured (output was tail-truncated; transcript not saved). Honest gap: the count is real, the names are lost. |
| 4 | D, post-build run 2 | full suite | **FAILED (failures=5, skipped=2)**, 236.412s — `test_caller_death_kills_sandbox_tree_and_frees_lease`, `test_lease_blocks_live_and_reclaims_stale`, `test_lease_renewal_disabled_allows_takeover`, `test_r12_expired_lease_live_while_tree_alive` ("victim died early"), `test_r12_expired_lease_not_reused_when_proc_scan_fails` ("orphan tree died"). Transcript `artifacts/R12/r12_acceptance_suite_run2.txt` |
| 5 | D, targeted-5 | the 5 failing tests from run 2 | **Ran 5, FAILED (failures=1)** — 4 pass; `test_r12_expired_lease_not_reused_when_proc_scan_fails` fails ("orphan tree died"). Transcript `artifacts/R12/r12_acceptance_targeted5.txt` |
| 6 | D, single-test ×3 | `test_r12_expired_lease_not_reused_when_proc_scan_fails` alone | **OK, 3/3** (~5 s each) |
| 7 | D, post-build run 3 | full suite | **Ran 361 in 261.583s, OK (skipped=2)**. Transcript `artifacts/R12/r12_acceptance_suite_run3.txt` |
| 8 | C, standalone run 1 | `ExecutionSafetyTests` alone | **FAILED (failures=5, skipped=1)** — test names not captured |
| 9 | C, standalone run 2 | `ExecutionSafetyTests` alone | **FAILED (failures=4, skipped=1)**, 359.795s — `test_cross_run_leaks_when_tmpfs_and_scan_disabled`, `test_lease_blocks_live_and_reclaims_stale`, `test_lease_renewal_disabled_allows_takeover` (all `60001 != 60000`), `test_r12_kill_asap_loop_no_orphans` (orphans in iterations 1, 2, 11, 12, 13). Transcript `/tmp/r12_estandalone_rerun.txt` (coordinator's) |
| 10 | F, repro (no concurrency) | `ExecutionSafetyTests` alone | **Ran 82 in 242.635s, OK (skipped=1)** |
| 11 | F, H1 targeted-4 | the 4 failing tests from run 9 | **Ran 4 in 76.996s, OK** |
| 12 | F, H1 targeted-3 + background run | 3 × `60000` tests with a background 90 s sandbox run holding uid 60000 | **Ran 3 in 91.245s, OK**; background run survived (`BG RUN DONE exit=0`) |
| 13 | F, H1 clean runs | `ExecutionSafetyTests` alone ×4 | OK, **FAILED (failures=1 — a different test, see §7)**, OK, OK (each ~226–227 s) |
| 14 | F, H1 full suite | full suite | **Ran 361 in 237.047s, OK (skipped=2)** |
| 15 | F, H2 redux | kill-asap alone + background 90 s run planted 20 s in | **Ran 1 in 12.237s, OK**; background run survived |
| 16 | F, H2-1 | `ExecutionSafetyTests` alone | **Ran 82 in 169.032s, OK (skipped=1)** |
| 17 | F, H2-2 | `ExecutionSafetyTests` alone | **Ran 82 in 168.954s, OK (skipped=1)** |
| 18 | F, H2 full suite | full suite | **Ran 361 in 181.562s, OK (skipped=2)** |
| 19 | **D, FINAL-tree full suite (this task)** | full suite | **Ran 361 in 182.394s, FAILED (failures=4, skipped=2)** — §5.2. Transcript `artifacts/R12/r12_acceptance_suite_final.txt` |
| 20 | D, targeted-4 | the 4 failing tests from run 19 | **Ran 4 in 18.559s, OK**. Transcript `artifacts/R12/r12_acceptance_targeted4_final.txt` |

**Reading the table:** the same tree passes the full suite
sometimes (runs 1, 7, 14, 18) and fails it other times (runs 3, 4,
19), with different failure sets each time; the standalone suite
fails under concurrency (runs 8, 9) and passes without it (runs 10,
16, 17). No single run is the truth. The fix-up (§5.3) removed two
identified causes, but run 19 shows full-suite flakiness persists
on this VM after the fix-up. The four run-19 failures pass targeted
(run 20), which points at load/order interaction rather than a
deterministic product defect — but that is an inference, not a
proof, and it does not turn run 19 into a pass.

### 5.2 Worker D's final-tree full-suite run — FAILED (4 failures)

`cd relaypatch && python3 -m unittest discover -s tests`,
2026-11-29 ~22:56 UTC, on the final tree (`verifiers.py`
`9a4689c7…`, `test_recovery.py` `fb68d540…`):

```
Ran 361 tests in 182.394s
FAILED (failures=4, skipped=2)
```

1. `test_lease_blocks_live_and_reclaims_stale`
   (`test_recovery.py:2782`): `AssertionError: 60001 != 60000` on
   `uid2`. **This is the same signature the fix-up's root cause 1
   was supposed to remove** (concurrent work holding uid 60000
   trips the allocator's correct skip gates; fixed test-side with
   `_wait_until_identity_free()`). It recurred in the full suite
   after the fix-up. The wait helper only waits before the reclaim
   acquire; a holder arriving between the wait and the acquire, or
   a leaked holder from an earlier test in the same suite process,
   still produces 60001. No concurrent work of Worker D's was
   running during run 19, so the holder, if any, came from inside
   the suite run itself or from another agent's concurrent work —
   Worker D did not identify which. Recorded as an open recurrence,
   not explained away.
2. `test_lease_renewal_refuses_to_clobber_live_foreign_lease`
   (`test_recovery.py:4185`): `AssertionError: 60001 != 60000 :
   thief did not take the victim identity`. Same uid-skip
   signature; this test's known race (a renewal already inside
   `_renew_lease_files` recreating the victim lease after the
   `rmtree`) was documented by Worker A and fixed test-side by
   waiting for renewal quiet — it recurred here with the same
   outward signature.
3. `test_r12_concurrent_runs_never_publish_caller_pid_env`
   (`test_recovery.py:4837`): run 2 failed with
   `RelayError("isolation_violation: sandbox identity scan cannot
   stat /tmp/relaypatch-sandbox-v3euptc4: [Errno 2] No such file or
   directory: '/tmp/relaypatch-sandbox-v3euptc4'; refusing to run
   without proof the filesystem is clean")`. **A failure mode not
   in the fix-up addendum and not the documented OOM exit-137
   flake:** under 8 concurrent runs, one run's residual scan tried
   to stat another run's worktree directory after that run had
   cleaned it up — a TOCTOU between concurrent scan and cleanup,
   refused fail-closed by the R11 scan contract. The refusal is
   the designed fail-closed behaviour; the test's expectation (all
   8 concurrent runs succeed) does not hold when the scan meets a
   vanishing directory. Whether the scan should tolerate a
   disappearing directory (a benign race) or keep refusing is a
   product decision, not taken here.
4. `test_r12_expired_lease_live_while_tree_alive`
   (`test_recovery.py:5062`): `AssertionError: [] is not true :
   victim died early`. The victim sandbox tree died before the
   assertion — same signature as run 2. Free memory during these
   runs was 146–221 MB; the R12 evidence limitation 6 documents
   peak-load SIGKILL under this VM's memory pressure, but no OOM
   confirmation was obtainable (`dmesg` restricted), so the
   mechanism is stated as unproven, not as a proven OOM kill.

Targeted re-run of exactly these four tests, same tree, minutes
later: **Ran 4 in 18.559s, OK** (run 20). The two `{"status":
"ERROR", ...}` JSON lines printed after the suite are from CLI demo
fixtures, not test failures (the suite reports FAILED for the four
above, not for those lines).

### 5.3 The fix-up (what it found, what it fixed, what it verified)

From `artifacts/R12/r12_standalone_fixup.md` (18,388 B, SHA-256
`21cbc407…`), stated as-is; Worker D did not re-derive it.

- **Root cause 1 — the three `60001 != 60000` failures** (coordinator
  run 2, tests 1–3): identity selection correctly skips any
  candidate held by a concurrent run, through three independent
  gates — `_uid_in_use` (live process holding the uid),
  `_lease_is_stale` never-bound branch (`_lease_identity_holder_dead`
  false while a holder lives), and `_scan_residual_owners`
  (candidate owning a file under `/tmp`, `/var/tmp`, `/dev/shm`).
  A concurrent sandbox run holding uid 60000 therefore makes the
  test's acquire return 60001 and the hardcoded `60000` assertions
  fail. Proved with minimal repros (live-uid sleeper, stale-lease +
  live holder, residual file — each flips the acquire 60000 ↔
  60001). Fix, test-side only: new helper
  `_wait_until_identity_free(uid, gid, lease_dir, timeout=120.0)`
  polling the three gates; the three tests wait for the contended
  identity to free before acquiring. Assertions unchanged.
- **Root cause 2 — `test_r12_kill_asap_loop_no_orphans`** (test 4):
  two test-side defects. (H1) The orphan check scanned **all** new
  `/tmp/relaypatch-sandbox-*` directories, including concurrent
  runs' directories, and the cleanup swept/killed processes in all
  of them — a concurrent run's live processes were reported as this
  iteration's orphans. Fix: scope to the own run dir (resolved from
  the lease file's `sandbox_pid` → `/proc/<pid>/cmdline`), LEASED
  timeout 60→120 s plus driver diagnostics. (H2) Even scoped, a
  post-kill scan **by netns id string** is unsound: the kernel
  recycles a dead namespace's inode number, so a later namespace
  can reuse the id and a scan for the dead id matches a foreign
  run's live processes (proved with a debug copy: iteration 6's
  `net:[4026532878]` matched the background run's unshare/launcher/
  sleep after recycling; both dirs named the same id). Fix:
  snapshot-before-kill — snapshot the own tree's pids while the
  namespace is alive (id unambiguous then), wait-until (15 s) for
  victim-uid pids gone and snapshot pids dead; cleanup kills only
  snapshotted pids. Product impact assessed: no product change
  needed; the only product-side effect is `_lease_is_stale` →
  `_sandbox_tree_alive` false-alive on a recycled netns id —
  fail-closed, transient, self-healing, recorded as an observation
  (§7). The handoff's claim that `net:[4026532874]` is the host
  netns was wrong: the host netns is `net:[4026532326]`.
- **Fix-up verification (no other sandbox work running):** two
  consecutive clean standalone runs, H2-1 `Ran 82 in 169.032s, OK
  (skipped=1)` and H2-2 `Ran 82 in 168.954s, OK (skipped=1)`; full
  suite `Ran 361 in 181.562s, OK (skipped=2)`; validator 20/20.
  No assertion GPT relies on was weakened (kill-asap still
  deterministically proves no orphans over 20 iterations with
  own-tree attribution; the cross-run leak assertion is
  byte-identical).
- **What the fix-up did NOT fix:** the kill-asap "driver never
  leased" misses were not directly reproduced (root cause inferred:
  60 s test wait vs the driver's own 120 s LEASED deadline under
  load, or an OOM exit 137 of the driver); the OOM exit-137 flake
  in `test_r12_concurrent_runs_never_publish_caller_pid_env`
  remains (see §7); and run 19 above shows the full-suite flake
  pattern persists after the fix-up on this VM.

### 5.4 Validator (final tree, this task)

`python3 artifacts/W13/validate_report.py` → **20 PASS, 0 FAIL,
`ALL CHECKS PASSED`** (20/20, counted from `^PASS`/`^FAIL` lines).

ExecutionSafetyTests, counted by loader on the final tree: **82
total** (57 baseline + 25 R12), of which **25 are `test_r12_*`**.

Retained regressions — all present in `test_recovery.py` and all
passing inside the targeted re-runs where checked (the full suite
itself is NOT green in run 19, §5.2; no subset-only run is used for
the acceptance claim — the full-suite counts above are the claim):

- P1-R8-01: `test_no_new_privs_flag_set_for_command`,
  `test_no_new_privs_env_seam`,
  `test_setuid_bypass_succeeds_when_no_new_privs_disabled`.
- PID namespace, normal exit and timeout:
  `test_sub_netns_escape_is_killed_on_normal_exit`,
  `test_sub_netns_escape_is_killed_on_timeout`.
- R9 0600/0640: `test_downgrade_identity_private_files_denied`
  (0600 canaries + root-owned group 0640 file),
  `test_supplementary_groups_cleared_in_sandbox`.
- R10 cross-run 6: `test_cross_run_private_files_not_readable`,
  `test_concurrent_runs_get_distinct_identities`,
  `test_concurrent_runs_share_identity_when_lease_disabled`,
  `test_cross_run_leaks_when_tmpfs_and_scan_disabled`,
  `test_residual_scan_excludes_uid_gid_and_acl`,
  `test_lease_blocks_live_and_reclaims_stale`; plus
  `test_tmp_outside_worktree_isolated`.
- R10 NETNS combination 2:
  `test_combined_user_netns_escape_is_killed_on_normal_exit`,
  `test_combined_user_netns_escape_is_killed_on_timeout`.
- R11 IPC 12 (5 IPC/mqueue + 7 scan fail-closed) and lease 9.
- R12 25 (§R12-01–R12-04 in Worker A's evidence file): pipe
  fail-closed 8, caller-PID channel 5, lease tree binding 6,
  deterministic kill points 6 — all 25 test names verified present
  by grep and passing in Worker A's post-fix transcript; in Worker
  D's runs they pass targeted and fail only in the flaky full-suite
  context (§5.1–5.2).

## 6. Files produced / changed by this task

- **New:** `artifacts/R12/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (165,971 B, sha256 `ebf9c9583c18386423624855baba71678970d7e6d04dc1e158a8059b7a76607f`,
  41 entries),
  `artifacts/R12/release_candidate/{install_matrix.json, negative_cases.json,
  config_check.json, savings_sweep.json, manifest.json}`,
  `artifacts/R12/release_acceptance.md` (this file),
  `artifacts/R12/r12_acceptance_suite_run2.txt`,
  `artifacts/R12/r12_acceptance_targeted5.txt`,
  `artifacts/R12/r12_acceptance_suite_run3.txt`,
  `artifacts/R12/r12_acceptance_suite_final.txt`,
  `artifacts/R12/r12_acceptance_targeted4_final.txt`.
- **Updated:** `relaypatch/validation/package-check.json` (new wheel hash/size;
  `wheel.file` points at the R12 candidate path; limitation reworded to R12 as in §0,
  with the adapter re-check marked DONE; SHA256
  `4e433e9f2a81a0537052be4678a8f98311e2cd733ab3f2fab83b648bdbbc919c`,
  1,499 B).
- **Untouched (verified by hash before and after):** root `MANIFEST.sha256`
  (`d0367615…`), all nine old wheels (`a0c54013…` ×2, 103,662 B; `6e1f579a…`,
  124,292 B; `f6cb106a…`, 125,927 B; `2887c253…`, 127,932 B; `6e865d4d…`,
  133,312 B; `d33cf1b0…`, 139,415 B; `51d5f394…`, 148,517 B; `ab753a97…`,
  160,100 B),
  `artifacts/W14/release_candidate/`, `artifacts/R5/release_candidate/`,
  `artifacts/R6/release_candidate/`, `artifacts/R7/release_candidate/`,
  `artifacts/R8/release_candidate/`, `artifacts/R9/release_candidate/`,
  `artifacts/R10/release_candidate/` and
  `artifacts/R11/release_candidate/` in full, `artifacts/W12/results/live3_run.json`
  (`2c47f9b3…`), `artifacts/W12/make_live3_results.py` (`77f48658…`),
  `verifiers.py`, `report.py`, `report.json`,
  `report.html`, `live3.md`, `release_decision.md`, `validate_report.py`,
  `report_validation.json`, `review_package.md`, `tasks/progress.json`,
  `tasks/NEXT_ACTION.md`, and the W14 acceptance scripts
  (`accept_release_candidate.py` `1babf077a…`,
  `run_rc_negative_cases.py` `58eeb7f0…`, `run_rc_live_probe.py`
  `734e8794…`). `test_recovery.py` was changed by the fix-up worker,
  not by this task (`cf4f8df9…` → `fb68d540…`); no source or test file
  was modified by Worker D — any source problem found during
  acceptance was recorded for the coordinator, not fixed here.

## 7. Remaining limitations (honest record)

- **The post-build full suite is NOT green in Worker D's final run**
  (§5.2): `Ran 361, FAILED (failures=4, skipped=2)` on the final
  tree, after the fix-up. The same tree passed the full suite in
  other runs (§5.1 runs 1, 7, 14, 18) and the four failing tests
  pass targeted (run 20). The R12 final review must weigh this
  flake pattern; this acceptance does not claim a green suite.
- **Python 3.11 and Windows still untested** (carried from R6/R7/R8/R9/R10/R11):
  acceptance ran on Linux x86_64 + Python 3.12.3 only; Python 3.11 and
  Windows are NOT_RUN, not guessed compatible.
- **live3 remains INCONCLUSIVE** (unchanged): cost completeness is a
  necessary condition for PASS and is not met (410 unknown-cost runs);
  this acceptance does not change that.
- **W11 overall still NOT CLOSED**: whether W11's full execution-safety
  properties are closed is for the R12 final review to decide;
  `release_decision.md` still says NOT CLOSED (R11 section, dated
  2026-11-29; R12-05 is a doc-sync section only).
- **Step 13 not run**: the two-provider live probe is covered only by
  the P1-R5-02 exemption record, whose R12 adapter re-check is DONE
  (§3.2). No keys were read in this task.
- **No per-run cgroup `pids.max`** (R10 legacy limitation, unchanged):
  the per-run cgroup could not be established on this host, so process
  limits rest on the downgraded-uid NPROC mechanism.
- **Known pre-existing OOM flake — `test_r12_concurrent_runs_never_publish_caller_pid_env`** (from
  `artifacts/R12/r12_standalone_fixup.md`, "Known pre-existing flake",
  and Worker A's evidence §7 limitation 6, stated as-is): eight
  simultaneous sandboxes exceed this VM's memory (131–149 MB free at
  the time) and one or two are SIGKILLed with exit 137 — a
  pre-existing peak-load ceiling, not an R12 defect: the pre-fix run
  of the same test already lost run 5 to exit 137; sequential runs
  pass 8/8; four simultaneous pass 2/2 at 936 MB available but fail
  1/2 at 552 MB available; eight with 0.5 s stagger pass (4/4 probe
  trials, 3/3 as the test). The stagger caps peak live sandboxes at
  ~3. It does not weaken the regression: the monitor assertion
  (samples `os.environ` every 1 ms; pre-fix the variable is set
  during every Popen call) is stagger-independent, and the exit-0
  assertion cannot detect the race pre-fix anyway (the `getppid()`
  fallback passes while the parent lives). No assertion was removed
  or weakened; only the start timing changed. Direct OOM-killer
  confirmation was not obtainable (`dmesg` restricted, no OOM lines
  in readable logs), so the mechanism is stated as "peak-load
  SIGKILL, most consistent with OOM under this VM's memory
  pressure", not as a proven OOM kill. The fix-up worker observed
  the same test failing once with exit 137 during its H1 clean
  runs (free memory 131 MB at the time) and left it untouched as
  out of scope. Note: in Worker D's final run (§5.2) this test
  failed in a **different** mode — a residual-scan TOCTOU refusal
  (`cannot stat` a vanished run dir), not exit 137 — so the test
  has at least two distinct load-dependent failure modes.
- **Worker A residual limitations** (from
  `artifacts/R12/p1_r8_02_lease_failclosed_fix.md`, stated as-is,
  not softened):
  1. **Host privilege.** This VM's host sets `NoNewPrivs: 1` for all
     processes and the VM runs as kuid 131072, not true root. The
     sandbox paths are exercised as this unprivileged user, which is
     the production shape for this project, but no proof here depends
     on real-root behaviour and none was attempted.
  2. **Kill-asap loop is probabilistic.** Pre-fix 0/20 and post-fix
     0/20 orphans. At the known ~2–5% per-iteration rate the pre-fix
     0/20 has probability ≈54%, so the loop alone proves nothing
     either way. The deterministic proof is the pause-seam kill-point
     tests (§R12-04), not the loop.
  3. **Pause-seam pre-fix failures were setup failures.** The four
     kill-point tests failed pre-fix because the synchronisation
     seams did not exist (pause file never appeared), not because an
     orphan was observed. Their pre-fix FAIL is "no seam", and the
     mechanism proof is the post-fix pass paired with the PDEATHSIG-off
     mutation variants (which assert the orphan DOES appear without
     the mechanism).
  4. **Never-bound lease reclaim rests on the identity-holder scan.**
     When a lease records no namespaces and no sandbox pid, staleness
     requires the recorded bootstrap pid dead/absent AND past expiry
     AND no live process holding the identity (strict `/proc` scan).
     If `/proc` is unreadable at that point the lease is judged live
     — that is the fail-closed trade-off, and it means a never-bound
     lease can block its identity until `/proc` is readable again.
  5. **A live tree now protects its identity indefinitely.** The R11
     "past expiry + grace → stale whatever is alive" rule is deleted
     by design (verdict §3). The bound on a damaged run is the renewal
     thread terminating it at the lifetime cap (3600 s) plus the
     launcher-side command timeout. If both were somehow defeated, a
     run could hold its identity indefinitely — the fail-closed
     trade-off chosen per the verdict, not an oversight.
  6. **Concurrent test uses a 0.5 s start stagger** (see the OOM flake
     entry above).
  7. **Launcher `fork()` warning (cosmetic).** The monitor thread makes
     the launcher multi-threaded, so CPython prints
     `DeprecationWarning: This process (pid=1) is multi-threaded, use of
     fork() may lead to deadlocks in the child` at the command fork
     (`launcher.py:322`). It appears in the run's stderr; the command
     still runs. No action taken — it is a warning, not a failure.
  8. **Two ResourceWarnings in the pre-fix transcript** (unclosed driver
     stdout/stderr pipes in the test harness for
     `test_r12_kill_caller_before_bootstrap_fork`; an unclosed file at
     `verifiers.py:2558` in pre-existing product code). Cosmetic,
     out of scope, not fixed.
  9. **Exact micro-race of the ~2–5% kill-asap orphan was not isolated
     from first principles.** Each R11 mechanism is sound in isolation
     (PDEATHSIG at three points, the parent-death pipe one-shot check);
     the R12 answer is structural, not a patch to one race: a continuous
     monitor thread on the pipe (any EOF/data/error exits PID 1, which
     the kernel turns into SIGKILL for the namespace) plus a fail-closed
     pipe check at every point, plus deterministic kill-point tests at
     each startup stage. The kill-asap loop (0/20 post-fix) is supporting
     evidence only.
- **Worker B residual limitations** (from
  `artifacts/R11/p1_r8_02_lease_fix.md`, stated as-is; R11 lease
  work, carried into R12):
  - **Startup-window orphan (~2%, kill-asap mode)**: if the caller dies
    while the tree is still starting up, the tree can rarely survive
    (observed: launcher + sleep alive, P1/P2 dead). Each mechanism was
    verified in isolation; the end-to-end kill-asap window still has an
    un-isolated rare interaction, so the (a) regression kills only after
    the tree is fully up. Impact is bounded: the lease stays fail-closed
    until expiry + grace (stale rule (c) + live-process check prevent
    identity reuse while the tree lives); the tree is bounded by the
    command timeout.
  - **Renewal-interval window**: after the lease directory is deleted,
    rebuild happens at the next renewal tick (up to 60 seconds by
    default, 1 second in tests); inside the window the run loses lease-file
    protection, but the sandbox itself and the live-process check still hold.
  - **Identity recyclable after expiry + grace**: even if a damaged run is
    still executing, its identity can be taken by another run once TTL +
    300-second grace have passed — inherent to TTL recycling; renewal only
    mitigates while the caller lives. (R12 deletes the unconditional
    past-expiry+grace reclaim for bound trees; the never-bound acquire
    path keeps a version of it — see Worker A limitation 4 above.)
  - **Pipe check fail-open fallback**: if the launcher cannot get the
    parent-death pipe fd (EBADF) or bootstrap failed to create the pipe
    (no env var), the check falls back to a vacuous getppid comparison
    and the run proceeds with PDEATHSIG protection only (same as the old
    code). The fd passing was verified reachable on the real chain.
    (R12-01 makes the pipe mandatory and fail-closed — this R11
    limitation is superseded by the R12 fix for the pipe paths; it is
    retained here as Worker B's original statement.)
  - **Old tempdir lease directories are not migrated and not deleted**:
    leases there expire naturally by TTL; deleting them could collide
    with a running R10 process's release.
  - **No literal true-root run**: all measurements on kuid-131072; the
    kuid-0 host argument is constructive, not a claim of having run as
    literal root.
  - Also: only the lease leaf directory's 0700 is enforced, not
    intermediate directories under the data home; the (b)/(d)
    production-path identity assertions are carried jointly by the lease
    + the live-process check (the renewal on/off flip is proven
    independently at the acquire layer); `RELAYPATCH_CALLER_PID` falls
    back to before/after getppid comparison under concurrent
    `_popen_sandbox` calls. (The last point is superseded by R12-02,
    which removes the global-environ publication entirely.)
- **Fix-up limitations** (from `artifacts/R12/r12_standalone_fixup.md`,
  stated as-is):
  - **"Driver never leased" was not directly reproduced.** The two
    misses in the coordinator's run 2 are consistent with the 60 s
    test wait being shorter than the driver's own 120 s LEASED
    deadline under load, or with an OOM exit 137 of the driver. The
    fix raises the wait to 120 s and records driver diagnostics
    (exit code, stderr tail) on a miss, but the root cause of those
    two specific misses is inferred, not proven. If a "driver never
    leased" entry ever recurs, the diagnostics now attached to it
    will say whether the driver died or was merely slow.
  - **The OOM flake above remains** (see the OOM flake entry).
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
  - **The H1-only clean runs were superseded by the H2 change.** The
    acceptance greens are H2-1 and H2-2 (§5.3), run after the final
    fix.
  - Environment: the VM is memory-starved throughout (free ~131–512
    MB, available ~364–1147 MB); Worker A documented the pre-existing
    peak-load SIGKILL exit 137 under load.
- **R10 retained limits (still standing, per canonical §2(b)–(c))**:
  worktree-outside un-covered paths remain world-readable (narrowed
  sense, §4); mount-cover targets still invisible / read-empty;
  `/etc/crontab` not exercised; a degraded host refuses all verification;
  named-path cover is not a full filesystem; no seccomp/cgroups; per-run
  /tmp tmpfs cap 256M; residual scan covers only /tmp, /var/tmp,
  /dev/shm with a 100k-entry cap (over-limit fail-closed); live POSIX ACL
  end-to-end not done (parser unit tests + injected-reader scan tests
  only — this VM's filesystems accept no POSIX ACL).
- Wheel builds are not guaranteed byte-identical across rebuilds; the
  candidate is the wheel actually installed and tested here (sha
  `ebf9c958…`), not any later rebuild hash.

## 8. Status

The R12 release candidate (`ebf9c958…`, 165,971 B, 41 entries) was built
and passed the full offline W14 acceptance from a clean venv (12/12
offline steps + 10/10 negative cases), the 20/20 report validator, the
unpack byte-identity checks, the adapter 5/5 comparison, and the
secrets rescan with 0 true hits. The live-probe step was **not** run
(offline scope; no authorization, no keys) — it is recorded as exempted
per P1-R5-02, with the R12 adapter re-check DONE in this task. The R11
wheel is SUPERSEDED. **The post-build full suite on the final tree
FAILED in Worker D's run (`Ran 361, FAILED (failures=4, skipped=2)`,
§5.2), after passing in other runs on the same tree (§5.1); the four
failing tests pass targeted.** This acceptance is complete — no resume
steps are outstanding from Worker D — but it is **not a green-suite
acceptance**, and it is not a publication decision. Whether the
candidate may be published remains subject to the R12 final review
(`FINAL_VERDICT: PASS` required).

## §9 Rebuild after fix-up round 2 (Worker D2, 2026-11-30 ~00:01–00:12 UTC)

**Scope of this section:** Worker D2 (rebuild + re-acceptance) only.
**§1–§8 above are untouched** — verified before appending: the file
was still 54,904 B, SHA-256
`79fb7596e2fbe474d7391a2f4d7be1a4d98999f112ad904d980c9116c89799b4`,
exactly Worker D's finalisation hash. Run 19's four failures (§5.2)
and the §8 statement that this acceptance is "not a green-suite
acceptance" remain the historical record of the pre-fix-up-round-2
tree. Nothing in this section rewrites them. What this section
reports is a **new fact about a new tree**: after fix-up round 2
(Worker A3) changed shipped code, the wheel was rebuilt and the
full suite on the new tree is green in Worker D2's run (below).
Whether the candidate may be published remains subject to the R12
final review (`FINAL_VERDICT: PASS` required) — this section is not
a publication decision.

### §9.1 What changed since §8, and why a rebuild was required

Fix-up round 2 (Worker A3,
`artifacts/R12/r12_fixup2.md`, 30,009 B, SHA-256
`a311512393a170071092b3ab14f8c887ff7c209125acedd6a2360ef74663606b`,
plus 13 `r12_fixup2_*.txt` transcripts, all verified present on
disk) changed **shipped code**, not only tests:

- `relaypatch/relaypatch/verification/verifiers.py`:
  `9a4689c73f2d09da0f6a70550ec4c6688a375508733088dd38954d3603d6b0bf`,
  205,923 B → **`2969122b21dec9746f9631c3fb00165c618d1b725d93fb4492eefd89cd02118c`,
  209,827 B** (+3,904 B, 4,552 lines). Product change: `_scan_entry_is_gone`
  + ENOENT tolerance at the three residual-scan sites + docstrings;
  `import errno` added (§3 of the addendum). The scan now tolerates
  an entry that is provably gone (ENOENT **and** `os.access` proves
  absence right now) and keeps refusing on everything else.
- `relaypatch/tests/test_recovery.py`:
  `fb68d54023f671a6d7ca9b374e1e59677fbefc449235ce4eb90347290642cc26`,
  301,400 B → **`e2666b7cff13d7d4282814ee6e7d1313e1f964b7cc2d32205865906a1ac6f9a8`,
  321,697 B** (+20,297 B, 6,713 lines). Test-side fixes
  (`_acquire_expected_identity` retry, guarded renewal wrapper,
  `_r12_victim_diag` + liveness pre-check, `_r12_pid_diag`) and one
  new regression, `test_residual_scan_tolerates_vanished_entry`
  (verified present by grep; deliberately without the `r12` prefix,
  so the `test_r12_*` count stays 25, verified by grep: 25).
- Suite total is now **362** (was 361); ExecutionSafetyTests by
  loader **83** (was 82); validator unchanged.

Worker D's wheel (`ebf9c9583c18386423624855baba71678970d7e6d04dc1e158a8059b7a76607f`,
165,971 B) was built from the old `verifiers.py` and is
**SUPERSEDED**. Its file in `artifacts/R12/release_candidate/` was
overwritten by the rebuild in this task, as instructed; the hash
and size above are from §2 of this document, and the superseded
entry is recorded in the new manifest with that provenance. The
R11 wheel (`ab753a97…`, 160,100 B) is untouched, not deleted, not
renamed, still labelled SUPERSEDED; all nine old wheels were
re-checked byte-identical after this task (hashes in §9.7).

### §9.2 The new wheel — three builds, one candidate

Wheel builds are **not byte-identical across rebuilds** (proved in
this task, not assumed): three builds of the same tree, all
167,140 B, 41 entries, gave three different hashes. The candidate
is therefore defined, as in §7, as the wheel the acceptance run
actually built and installed — the acceptance-script build:

| Build | SHA256 | Size | Entries | Status |
|---|---|---|---|---|
| Interim (Worker D2 scratch build, `wheel-dist1`) | `34ba8681de800bc0c7dc13713f3077675cce6808017ee65767dbbdc34ed3cc18` | 167,140 B | 41 | superseded by the acceptance build |
| Determinism probe (`wheel-dist2`, same tree, ~1 min later) | `53f7bf8f782ebd67745f459d504b8e5a0e840a428185ff4876fd9a1fb032516f` | 167,140 B | 41 | probe only, never installed |
| **Acceptance build — THE CANDIDATE** (`artifacts/R12/release_candidate/relaypatch-0.0.1-py3-none-any.whl`, built by the adapted acceptance script, step 2) | **`e582eb23ffafa9a56766ec6dfe63136068898227b5de14ab81eb8598d580f9d3`** | **167,140 B** | **41** | **candidate** |

Build command (all three): `cd relaypatch && python3 -m pip wheel .
--no-deps --no-build-isolation -w <build dir>` (setuptools 68.1.2,
wheel 0.42.0, Python 3.12.3).

**Unpack check on the candidate** (fresh unpack in this task):
41 entries; `RECORD` 41 lines; embedded `verifiers.py` SHA-256
`2969122b…` = disk (4,552 lines; `PR_SET_PDEATHSIG` 11×, both
unshare candidates with `"-i"` at :775–776, `RELAYPATCH_CALLER_PID`
0 hits, `_scan_entry_is_gone` present at :2995, `import errno`
present); embedded `report.html` SHA-256 `1fd5393f…` = disk,
INCONCLUSIVE 5 occurrences, no `verdict PASS` (0 occurrences);
embedded `report.py` SHA-256 `9463bdd5…` = disk. Full-wheel
R12-vs-R11 entry diff: only `relaypatch-0.0.1.dist-info/RECORD`
and `relaypatch/verification/verifiers.py` differ; 39 entries
identical, no entries added or removed — exactly as expected,
since fix-up round 2 changed only `verifiers.py` in shipped code.
The interim wheel (34ba8681…) was unpack-checked the same way
before the acceptance run (same embedded hashes, 41 entries,
RECORD 41) and gave identical adapter/secrets results; its
numbers are retained here so the rebuild history is complete.

### §9.3 Manifest and package-check — recomputed from disk

- **New manifest:** `artifacts/R12/release_candidate/manifest.json`,
  5,485 B, SHA-256
  **`1072cac7d0080cc05616660b27e987f1693c1df98940231c8e15d55561622380`**
  (was `b1cce362…`, 4,492 B). Freeze table rewritten from current
  disk hashes: `live3.md` `019b3ea6…` (36,528 B),
  `review_package.md` `f54d40c2…` (144,129 B),
  `release_decision.md` `15f8adc8…` (47,645 B),
  `verifiers.py` `2969122b…` (209,827 B),
  `test_recovery.py` `e2666b7c…` (321,697 B),
  `report.py` `9463bdd5…`, `report.json` `8a8114d3…`,
  `report.html` `1fd5393f…`, `validate_report.py` `3dd5bd6e…`,
  `report_validation.json` `3e61b3cc…`, root `MANIFEST.sha256`
  `d0367615…`; candidate wheel `e582eb23…`, 167,140 B, 41 entries;
  adapter re-check marked DONE by Worker D2 (§9.5); the superseded
  D wheel (`ebf9c958…`, 165,971 B) appended to the superseded list
  with its provenance. No old hash value was written back.
- **New package-check:** `relaypatch/validation/package-check.json`,
  1,498 B, SHA-256
  **`e8ac73ddd8048fcc6e4fd47a71eb0b6a78d109083c3bc7de06b30c27351d590a`**
  (was `4e433e9f…`, 1,499 B). **Status PASS, 12/12 checks PASS**
  (all twelve step names PASS, counted from the file). The wheel
  hash/size in the file are the acceptance script's own values
  (`e582eb23…`, 167,140 B), untouched by the post-run edit; the
  edit changed only the limitation wording to the R12 wording
  (no live probe ran in R12; exemption per P1-R5-02, adapter
  re-check DONE by Worker D2, §9.5), as §0 did for Worker D's run.

### §9.4 Full suite, validator, standalone — all green on the new tree

| Run (Worker D2, this task) | Command | Result | Transcript |
|---|---|---|---|
| Full suite | `cd relaypatch && python3 -m unittest discover -s tests`, 2026-11-30 ~00:02–00:05 UTC | **Ran 362 tests in 174.518s, OK (skipped=2)** | `artifacts/R12/r12_d2_full_suite.txt` (15,928 B, SHA-256 `fe8812e1e58b56b19d787334ca8574287f00f394972138b3cb1efad55fbf5ddf`) — 0 `FAIL:` lines |
| Validator | `python3 artifacts/W13/validate_report.py` | **20 PASS, 0 FAIL, `ALL CHECKS PASSED`** | counted from `^PASS`/`^FAIL` lines (20/0), exit 0 |
| Standalone ExecutionSafetyTests | `PYTHONPATH=tests python3 -m unittest test_recovery.ExecutionSafetyTests`, 2026-11-30 ~00:07–00:10 UTC | **Ran 83 tests in 162.036s, OK (skipped=1)** | `artifacts/R12/r12_d2_standalone.txt` (1,900 B, SHA-256 `edfc2fe9ee761044186d563a8be2cf936f4bd865fe75244c057cfae82188a207`) |

Notes, honestly recorded:

- The four run-19 failures (§5.2) pass inside this full suite —
  the suite reports `OK` with 0 failures, so all four are green
  in-suite, not merely targeted. The two `{"status": "ERROR", ...}`
  JSON lines in the transcript are the known demo-fixture output,
  not failures (as in §5.2).
- **Standalone false start (Worker D2's mistake, not a product
  failure):** the first standalone invocation,
  `python3 -m unittest test_recovery.ExecutionSafetyTests` from
  `relaypatch/` without `PYTHONPATH`, failed in 0.000s with
  `ModuleNotFoundError: No module named 'test_recovery'` — no test
  ran, no sandbox work happened. It was re-run correctly with
  `PYTHONPATH=tests`; the green result above is the correct run.
  The false start wrote nothing into `artifacts/R12/`.
- **The kill-asap flake did NOT recur in this run:** standalone
  #2 of fix-up round 2 failed once on
  `test_r12_kill_asap_loop_no_orphans` iter 14 (addendum §5); in
  Worker D2's standalone run the test passed. One green run does
  not prove the 15 s bound is safe — see §9.8.
- No other sandbox work was running during these runs (checked
  with `ps` before each run). Free memory: 182 MB at suite start,
  156 MB at standalone start, 237 MB at acceptance time.
- Loader counts on the new tree: 362 total, ExecutionSafetyTests
  83, `test_r12_*` 25 (grep).

### §9.5 Adapter re-check (R12 candidate vs R11) — DONE, 5/5 identical

Unpacked the candidate wheel and the R11 wheel read-only (single
exec session, persistent scratch dir — no `/tmp` cross-session
hazard this time); per-file SHA256 compared. The five hashes are
exactly the values in §3.2 and exactly the W14 probe-passed values
in `artifacts/R6/live_probe_exemption.md` §2:

| File (`relaypatch/adapters/…`) | SHA256 — R12 candidate | SHA256 — R11 wheel | Identical |
|---|---|---|---|
| `__init__.py` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | YES |
| `base.py` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | YES |
| `capabilities.py` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | YES |
| `openai_compatible.py` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | YES |
| `probe.py` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | YES |

**Result: 5/5 adapter files byte-identical.** The `verifiers.py`
change does not affect the exemption chain (adapters are a
separate module set; no adapter file changed). The P1-R5-02
exemption chain remains valid. The same 5/5 result was obtained
earlier in this task against the interim wheel (34ba8681…) with
identical hashes; the table above is the re-check against the
final candidate.

### §9.6 Secrets rescan — DONE, 0 true hits

Strict patterns on the unpacked **candidate** wheel **and** on the
R12 candidate directory (`sk-[A-Za-z0-9_-]{20,}`, `sk-proj-`,
`AKIA[0-9A-Z]{16}`, `ghp_`, `github_pat_`, `BEGIN … PRIVATE KEY`,
`xox[baprs]-`, `sk-ant-`, `AIza`): **0 hits** in both places. Bare
`sk-` occurrences in the unpacked candidate wheel: **12 total, all
non-credentials** — same composition as §3.4 (6× `sk-condition`,
2× `sk-unit`, 2× `sk-a` identifiers, 1× `sk-budget`, 1× the
`bad_adapter` fixture token in `adapters/probe.py`, below the
strict-shape threshold). Same 12-count was measured on the interim
wheel before the acceptance run.

### §9.7 Clean-environment acceptance — 12/12 offline steps, step 13 exempted (not run)

Adapted copies in `~/workspace/r12-d2-scratch/` (`r12_accept.py`,
`r12_negative_cases.py`); W14 originals untouched (hashes
re-checked after the run: `accept_release_candidate.py`
`1babf077a…`, `run_rc_negative_cases.py` `58eeb7f0…`,
`run_rc_live_probe.py` `734e8794…`). Diff vs. the W14 originals
verified by `diff -u`: **path redirections only** (RC_DIR →
`artifacts/R12/release_candidate/`, venv → the scratch venv,
workdir → the scratch workdir, wheel build `-w` → the scratch
build dir while `old_wheel_info` is still captured from
`relaypatch/dist/` before the build, recorded `wheel.file` →
the R12 candidate path, negative-cases script → the scratch copy,
`ROOT` set explicitly, experiment label → "R12 release-candidate
acceptance") **plus the same step-13 change §0 required** (the
no-live branch records the P1-R5-02 exemption instead of
"--live not passed"). All step logic, assertions, thresholds and
the `openai==3.57.0` SDK install are unchanged. One deliberate
deviation from Worker D's method: the adapted scripts, venv and
workdir live under `~/workspace/r12-d2-scratch/` instead of
`/tmp/`, because `/tmp` is not shared across exec sessions on
this VM (AGENTS.md 2026-11-26 lesson) — path values only, no
logic difference. The `openai==3.57.0` SDK install returned rc=0;
no model call and no live call was made. Clean venv
`/home/hatch/workspace/r12-d2-scratch/rc-venv`, Python 3.12.3;
workdir `/home/hatch/workspace/r12-d2-scratch/rc-work` (outside
the source tree, `PYTHONPATH` stripped). Command:
`python3 ~/workspace/r12-d2-scratch/r12_accept.py` (no `--live`),
2026-11-30 ~00:10–00:11 UTC, exit 0, `ALL RC CHECKS PASSED`.
Full step output is in
`artifacts/R12/release_candidate/install_matrix.json`
(`all_passed: true`; SHA-256
`0042e8ee56bd966cbbf0ca48833de54db42726b77c4f71aef4b8541ce93fa487`,
2,780 B).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w <scratch build dir>` → `relaypatch-0.0.1-py3-none-any.whl`, 167,140 B, sha256 `e582eb23ffafa9a5…`; copied to `artifacts/R12/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R12 copy) rc=0 — **10/10** (`negative_cases.json` SHA-256 `e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` — byte-identical to the R11 file, same cases and same results). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: all 8 checks true, failed: [] (`config_check.json`, SHA-256 `3ed9fe4cc1e380c6c165ef46a2ada083e3512343d81df75b96d8c4002cc916d3`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`, SHA-256 `5a000668d8b2d8abfe240d4c428fc095c432329622888cc88ccdbdcf236fb143`). |
| 13 | `live_two_provider_end_to_end` | **EXEMPTED — NOT RUN (re-check DONE)** | No `--live` passed and no live call was made. Per P1-R5-02 (`artifacts/R6/live_probe_exemption.md`) the step is recorded as exempted in `install_matrix.json` with evidence and `probe_cost_usd_list_estimate` 0.0001198. The adapter 5/5 re-check that supports the exemption for the R12 candidate wheel **was performed in this task (§9.5)**. This is an exemption record, **not** a passed live probe. No keys were read. |

**Acceptance conclusion: 12/12 offline steps passed; step 13
exempted (not run) with its supporting adapter re-check DONE.
This is NOT 13/13, and it is not a publication decision.**

### §9.8 Remaining limitations (honest record — this round)

- **The kill-asap 15 s bound remains a judgement call** (A3
  addendum §7, stated as-is): standalone #2 of fix-up round 2
  shows one tree process can outlive it under load; the
  diagnostic added there will attribute the next recurrence, but
  the bound itself was not changed. Worker D2's standalone run
  passed the test, which is one more green data point, not proof
  the bound is safe.
- **Failure 4's OOM mechanism is still unproven** (A3 addendum
  §7, stated as-is): the victim's early death is now diagnosable
  (exit code, stderr, free memory at the failure point), but no
  recurrence happened during fix-up round 2's verification runs
  or Worker D2's runs, so the diagnostic has not yet fired on a
  real failure. `dmesg` remains restricted.
- **Determinism is proven under the stated conditions, not in
  general** (A3 addendum §7, stated as-is): all green runs here
  had no other sandbox work running. The retry loops and the scan
  tolerance make the suite robust to transient foreign holders
  and vanishing entries, but a sufficiently long-lived foreign
  holder still fails the 60000-asserting tests with a clear
  blocker message — by design. Concurrent full-suite runs by
  multiple agents on this memory-starved VM remain the main
  unmitigated load source. Worker D2 ran the full suite and the
  standalone suite **once each** (not four times, as A3 did);
  the green result is one observation per suite, not a
  repetition proof.
- **The renewal guard is test-side, not product** (A3 addendum
  §7, stated as-is). **The scan tolerance relies on `os.access`
  being independent of `os.lstat`** (A3 addendum §7, stated
  as-is); the R11 lstat test guards this.
- **Carried from §7 (unchanged):** Python 3.11 and Windows still
  untested (Linux x86_64 + Python 3.12.3 only); live3 remains
  INCONCLUSIVE; W11 overall still NOT CLOSED; step 13 not run
  (exemption only, §9.7); no per-run cgroup `pids.max`; the
  pre-existing OOM flake in
  `test_r12_concurrent_runs_never_publish_caller_pid_env`
  (peak-load SIGKILL exit 137) remains a documented
  environmental ceiling — it did not occur in Worker D2's runs,
  and the TOCTOU failure mode of that test is now closed by the
  product scan change (§9.1).
- **Environment note:** one `exec` result during this task
  carried an execution-risk check notice, while the command
  itself exited 0 and nothing was actually refused. Per the
  2026-11-20 AGENTS.md lesson, prompt text alone is not a
  block; the work continued as assigned (offline build/unpack/
  test only, no live call, no key read) and the notice is
  recorded here rather than treated as a refusal.

### §9.9 Files produced / changed by this task (Worker D2)

- **New:** `artifacts/R12/r12_d2_full_suite.txt`,
  `artifacts/R12/r12_d2_standalone.txt` (transcripts above).
- **Overwritten (as instructed):**
  `artifacts/R12/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (`ebf9c958…`, 165,971 B → `e582eb23…`, 167,140 B, 41 entries).
- **Updated:** `artifacts/R12/release_candidate/manifest.json`
  (new SHA `1072cac7…`, 5,485 B),
  `relaypatch/validation/package-check.json` (new SHA `e8ac73dd…`,
  1,498 B, PASS 12/12; limitation wording only),
  `artifacts/R12/release_candidate/{install_matrix.json,
  negative_cases.json, config_check.json, savings_sweep.json}`
  (rewritten by the acceptance script run; hashes in §9.7),
  `artifacts/R12/release_acceptance.md` (this §9 appended only).
- **Untouched (verified by hash before and after):** root
  `MANIFEST.sha256` (`d0367615…`),
  `artifacts/W12/results/live3_run.json` (`2c47f9b3…`),
  `artifacts/W12/make_live3_results.py` (`77f48658…`), all nine
  old wheels (`a0c54013…` ×2, 103,662 B; `6e1f579a…`, 124,292 B;
  `f6cb106a…`, 125,927 B; `2887c253…`, 127,932 B; `6e865d4d…`,
  133,312 B; `d33cf1b0…`, 139,415 B; `51d5f394…`, 148,517 B;
  `ab753a97…`, 160,100 B),
  `artifacts/W14/release_candidate/`, `artifacts/R5/` …
  `artifacts/R11/release_candidate/` in full, the W14 acceptance
  scripts (`1babf077a…`, `58eeb7f0…`, `734e8794…`),
  `verifiers.py`, `test_recovery.py`, `report.py`, `report.json`,
  `report.html`, `live3.md`, `release_decision.md`,
  `validate_report.py`, `report_validation.json`,
  `review_package.md`, `tasks/progress.json`,
  `tasks/NEXT_ACTION.md`. No source or test file was modified by
  Worker D2. Adapted scripts, venv, workdir and unpack dirs live
  under `~/workspace/r12-d2-scratch/` (outside the handoff tree).

### §9.10 Status (this round)

The R12 release candidate after fix-up round 2
(**`e582eb23ffafa9a56766ec6dfe63136068898227b5de14ab81eb8598d580f9d3`,
167,140 B, 41 entries**) was built and passed the full offline
W14 acceptance from a clean venv (12/12 offline steps + 10/10
negative cases), the 20/20 report validator, the unpack
byte-identity checks, the adapter 5/5 comparison, and the
secrets rescan with 0 true hits. The live-probe step was **not**
run (offline scope; no authorization, no keys) — it is recorded
as exempted per P1-R5-02, with the R12 adapter re-check DONE in
this task. **Unlike §8, the post-build full suite on the new tree
IS green in Worker D2's run (`Ran 362 in 174.518s, OK
(skipped=2)`), and the standalone ExecutionSafetyTests are green
too (`Ran 83 in 162.036s, OK (skipped=1)`).** That green result
belongs to the new tree (fix-up round 2) and does not rewrite
run 19's failure on the old tree (§5.2, retained above). Whether
the candidate may be published remains subject to the R12 final
review (`FINAL_VERDICT: PASS` required).
