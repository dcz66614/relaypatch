# RelayPatch R13 — Release Acceptance (Worker D, 2026-11-30)

Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no live probe, no ChatGPT, no browser
task, no API keys read, no GitHub upload, `~/MEMORY.md` untouched,
`tasks/progress.json` and `tasks/NEXT_ACTION.md` untouched,
`artifacts/R1/review_package.md` untouched (Worker E's),
`artifacts/W14/release_decision.md` untouched (no R13-05 doc sync was
assigned to this task), `artifacts/R11`/`artifacts/R12` untouched.
Acceptance run: 2026-11-30 ~01:39–01:47 UTC (full suite ~01:39–01:43,
standalone ~01:43–01:46, W14 acceptance script ~01:45, finalisation
~01:47–01:55 UTC).

## Status (read first): W14 OFFLINE ACCEPTANCE PASSED 12/12, AND the full suite is green in Worker D's own runs

The R13 wheel passed the 12 offline W14 acceptance steps from a clean
venv (exit 0, `ALL RC CHECKS PASSED`, `all_passed: true` in
`install_matrix.json`), with core negative cases 10/10, the adapter
5/5 comparison, the unpack byte-identity checks, and the secrets
rescan with 0 true hits — all performed by Worker D in this task.
**Unlike R12, the post-build full suite is also green in Worker D's
hands (see §5): `Ran 372 tests in 209.182s — OK (skipped=2)`, and the
standalone ExecutionSafetyTests run is green too: `Ran 93 tests in
192.456s — OK (skipped=1)`.** Both counts match Worker A's claims
exactly (372 / 93); Worker D re-ran both independently rather than
copying Worker A's numbers. Whether this candidate may be published
remains subject to the R13 final review (`FINAL_VERDICT: PASS`
required) — this acceptance alone is not a publication decision.

Context: R12 final review FAIL (`FINAL_VERDICT: FAIL`,
`artifacts/R12/gpt_r12_verdict.md`, 12,821 B, SHA-256
`e564f49b…`). R12-01/02/04/05 ACCEPTED, IPC and residual scan carried
CLOSED; the only open blocker was P1-R8-02, still OPEN on the lease
judgment: GPT reproduced two fail-opens in the R12 wheel's R12-03
(§一.2–.4 of the verdict). Worker A fixed them in R13 (evidence
`artifacts/R13/p1_r8_02_lease_judgment_fix.md`, 25,434 B, SHA-256
`8ed71609…`): R13-01 no-namespace + dead bootstrap is unknown, never
dead; R13-02 namespace symlink read errors fail closed (NSpid depth
rule); R13-03 strict UID/GID scan single-entry read errors return
unknown; R13-04 R11-format lease + live UID holder production-path
regression; R13-05 per-PID readlink/status EACCES/EPERM (/EIO) fault
injection tests — 10 new tests, all in ExecutionSafetyTests.
`verifiers.py` SHA `36d19af7…`, 215,970 B;
`test_recovery.py` (Worker A) SHA `94b6d9b7…`, 351,333 B.
Worker A reports: full suite Ran 372 OK (skipped=2),
ExecutionSafetyTests 93 by loader count, validator 20/20, prefix
transcript 10/10 FAIL, postfix transcript 10/10 OK, three mutation
runs each failing exactly the tests its reverted fix covers.
live3 formal conclusion remains **INCONCLUSIVE**, unchanged.

## 0. Method note: why the W14 script was not run verbatim

`artifacts/W14/accept_release_candidate.py` run as-is would violate
the R13 iron rules: it rebuilds into `relaypatch/dist/` (overwriting
the old wheel file), copies the new wheel over
`artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
(same filename as the old wheel), and `run_rc_negative_cases.py`
overwrites `artifacts/W14/release_candidate/negative_cases.json`. So
the 12 offline steps were run through adapted copies in `/tmp`
(`/tmp/r13_accept.py`, `/tmp/r13_negative_cases.py`, adapted from the
W14 originals) whose changes vs. the W14 originals are path
redirections (verified by `diff -u`, only the hunks below):
`RC_DIR` → `artifacts/R13/release_candidate/`, venv →
`/tmp/relaypatch-rc-venv-r13`, workdir → `/tmp/rc-work-r13`, wheel
build `-w` → `/tmp/r13-wheel-dist` (same
`python3 -m pip wheel . --no-deps --no-build-isolation` command; the
new wheel is globbed from the build dir while `old_wheel_info` is
still captured from `relaypatch/dist/` before the build, and the
recorded `wheel.file` is the R13 candidate path), negative-cases
script → `/tmp/r13_negative_cases.py` with its output → the R13 dir,
`ROOT` set explicitly (the `/tmp` copies break the original
`parents[2]` calculation), and the experiment label → "R13
release-candidate acceptance". All step logic, assertions,
thresholds and the `openai==3.57.0` SDK install are unchanged. The
W14 originals were not edited (hashes re-checked after the run:
`accept_release_candidate.py` `1babf077a…`,
`run_rc_negative_cases.py` `58eeb7f0…`,
`run_rc_live_probe.py` `734e8794…` — identical to the pre-task
values and to R12's record).

One further change, required by this task (not a path redirection):
the no-live branch of step 13 now records the P1-R5-02 exemption
instead of "--live not passed" — `live: {"ran": false, "exempted":
true, "reason": "live probe exempted per P1-R5-02: adapter modules
byte-identical to W14 probe-passed wheel; re-checked R13 vs R12
wheel; see artifacts/R6/live_probe_exemption.md", "evidence":
"artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate":
0.0001198}`. The "re-checked R13 vs R12 wheel" phrase in that
record is **true when written**: the adapter re-check (§3.2) was
performed by Worker D in this same task before this file was
finalised. The step was **not** run and is **not** recorded as PASS;
it is recorded as exempted, with evidence.

One environment note (not a product failure): the `openai==3.57.0`
SDK install in step 3 returned rc=0; no model call and no live call
was made.

The `package-check.json` limitation about the live probe is written
in the R13 wording (no live probe ran in R13; exemption per
P1-R5-02, with the adapter re-check explicitly marked DONE in this
task) instead of the inherited "beyond the two-provider live probe"
phrasing, which is false for R13 — same correction R6/R7/R8/R9/R10/
R11/R12 made for their rounds. The limitation was edited after the
acceptance script ran (the script itself writes the generic
wording); the wheel hash/size in that file are the script's own
values, untouched by the edit.

Process note: during this task two `exec` results carried an
execution-risk check notice. Per the standing lesson (AGENTS.md
2026-11-20: such notice text appearing does not equal being
blocked), Worker D judged by the actual exit codes and outputs:
every command in this task returned exit 0 with real output and
nothing was actually refused. No step was skipped on the basis of
the notice text, and no approval was sought for it.

## 1. Freeze — current (R13 final) source tree

No git repository exists under the handoff root (`git status` → "not
a git repository"), so the freeze is a file list + SHA256, measured
on disk in this task (all values below were recomputed from disk,
not copied from the task brief):

| File | SHA256 | Size |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `36d19af7acf8fc69a94052e9c118c4699a8a64cfccd70adc04ac2c512d21c572` | 215,970 B |
| `relaypatch/tests/test_recovery.py` | `94b6d9b72a7ac3d5f317eb4300d0f7b97bb89e57f1843722a6e0b08228297809` | 351,333 B |
| `relaypatch/relaypatch/report.py` | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | 56,763 B |
| `artifacts/W13/report.json` | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | 36,310 B |
| `relaypatch/examples/report.html` | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | 29,271 B |
| `artifacts/W12/live3.md` | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | 36,528 B |
| `artifacts/W13/validate_report.py` | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` | 25,615 B |
| `artifacts/W13/report_validation.json` | `3e61b3cc2d015d7677ee31745bfd51ea8dc8846bf43a59bcee9dd3fc82e5e7fe` | 3,141 B |
| `artifacts/W14/release_decision.md` | `15f8adc83f7cd114ea7118a23771cbad146f9315a53dba700c15f3fae4762298` | 47,645 B |
| `artifacts/R1/review_package.md` | `4fd76bad9ce98ecc7155d52e1433c714ac3db60825bd779b003e46b9487eb350` | 167,492 B |
| `MANIFEST.sha256` (root freeze snapshot) | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | 9,604 B |

Notes on the freeze values:

- `live3.md` is `019b3ea6…` — the current hash, **not** the R5 value
  `563a37a6…`. It was measured on disk in this task.
- `review_package.md` is `4fd76bad…` — the current disk hash (the
  R12 section is included; the R13 section is Worker E's, not this
  task's; unchanged by this task).
- `release_decision.md` is `15f8adc8…` — the current disk hash (the
  R12-05 sync by Worker B is included; unchanged by this task).
- `verifiers.py` is `36d19af7…` and `test_recovery.py` is
  `94b6d9b7…` — the R13 final hashes from Worker A's evidence file,
  re-verified by Worker D on disk before and after the build
  (identical both times).
- Root `MANIFEST.sha256` was **not modified** (hash above, unchanged
  before and after this task).

Freeze checks performed on disk:

- `verifiers.py` contains the R13 mechanisms: `_nspid_depth()`,
  `_proc_ns_member()`, the rewritten no-namespace branch
  (`_pid_alive_strict` only proves life, never death), the strict
  scan's fail-closed except block; plus the carried R12 mechanisms:
  `PR_SET_NO_NEW_PRIVS` (9 occurrences in the packaged wheel, §3.3),
  both unshare candidates with `"-i"`, `PR_SET_PDEATHSIG` (11
  occurrences in the packaged wheel), `_SANDBOX_LEASE_RENEW_INTERVAL_SECONDS = 60`,
  `_lease_data_home()` / `sandbox-leases-<uid>`; and **zero**
  `RELAYPATCH_CALLER_PID` references (the R12-02 removal, still
  holding).
- **Whole-tree phrase check — reported exactly, not as zero:** the
  measured result is: `whole-tree` 0, `whole_tree` 0, `完整终止` 0 —
  but **`whole tree` (space-separated) 3 hits**, on disk and in the
  packaged wheel. All three are the R12-03 design comments carried
  over unchanged ("the binding is now to the verifiable whole tree",
  "a lease can prove the whole tree is alive", "whole tree, not one
  bootstrap pid") — the intended R12 terminology, not a defect, and
  it is **not** written here as 0 hits.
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
  run in this task (§5.3).

## 2. Wheels — old (not candidates) vs. new (R13 candidate)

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
| **Old — SUPERSEDED** | `artifacts/R12/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `e582eb23ffafa9a56766ec6dfe63136068898227b5de14ab81eb8598d580f9d3` | 167,140 B |
| **New — R13 candidate** | `artifacts/R13/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `0cd6455883ccc677b1d79a9f00145eb5ea27398f084a73f8109bcf5c5c766b9d` | 168,941 B |

Old-wheel disposition: **not deleted, not overwritten, not renamed,
not masked.** All ten old copies remain byte-identical (same SHA256
before and after this task; the post-finalisation re-listing matches
the pre-build measurement). The R12 wheel is now labelled SUPERSEDED
(its packaged `verifiers.py` lacks the R13 lease-judgment
fail-closed mechanisms); the W14 copies remain the probe-passed
wheels referenced by the P1-R5-02 exemption linkage. The
`artifacts/W14/release_candidate/`, `artifacts/R5/` …
`artifacts/R12/release_candidate/` directories are untouched. (The
R12 pre-fix-up build `ebf9c958…`, 165,971 B, no longer exists as a
file — it was overwritten by R12's own fix-up-round-2 rebuild; its
hash/size are carried in `manifest.json` from R12's record.)

New wheel build: `cd relaypatch && python3 -m pip wheel . --no-deps
--no-build-isolation -w /tmp/r13-wheel-dist` (setuptools 68.1.2, wheel
0.42.0, Python 3.12.3), built 2026-11-30 01:45 UTC. **The candidate
is the wheel the acceptance run actually built and installed:
`0cd64558…`, 168,941 B, 41 entries** (entry count confirmed by
unpack re-check in this task, §3.3). No rebuild was performed after
the acceptance run: the tree did not change between the build and
finalisation (freeze hashes re-verified after finalisation,
identical). Note on build reproducibility (carried from R12): wheel
builds from the same tree are not byte-identical across builds, so
the candidate is defined by this hash, not by "rebuild and compare".

New candidate manifest: `artifacts/R13/release_candidate/manifest.json`
(new wheel + old wheels + freeze hashes + acceptance pointer; SHA256
`0dcf5e5a0fca4cee9c889d1c492a36e4bde896aac2a207026baa38d81effdee2`,
5,174 B).

## 3. W14 acceptance — 12 offline steps re-run from the installed wheel (+ step 13 exempted, re-check DONE)

Clean venv: `/tmp/relaypatch-rc-venv-r13`, Python 3.12.3; wheel installed with
`pip install --no-index`; `openai==3.57.0` installed per the W14 script
(rc=0; no model call, no live call was made). Workdir `/tmp/rc-work-r13`
(outside the source tree, `PYTHONPATH` stripped). Command:
`python3 /tmp/r13_accept.py` (no `--live`), exit 0, `ALL RC CHECKS PASSED`.
Full step output is in `artifacts/R13/release_candidate/install_matrix.json`
(`all_passed: true`; SHA256
`5aaeb356d48c0b3e67a9a35e5af12cf74b6d5fcca8e78c881decebca4501680d`,
2,718 B).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w /tmp/r13-wheel-dist` → `relaypatch-0.0.1-py3-none-any.whl`, 168,941 B, sha256 `0cd6455883ccc677…`; copied to `artifacts/R13/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv `/tmp/relaypatch-rc-venv-r13`, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R13 copy) rc=0 — **10/10** (see §3.1). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: schema version, live budget $0, max single $0, gpu 0, publish/send/telemetry false, decimal budgets — failed: [] (`config_check.json`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`). |
| 13 | `live_two_provider_end_to_end` | **EXEMPTED — NOT RUN (re-check DONE)** | No `--live` passed and no live call was made. Per P1-R5-02 (`artifacts/R6/live_probe_exemption.md`) the step is recorded as exempted in `install_matrix.json` with evidence and `probe_cost_usd_list_estimate` 0.0001198. The adapter 5/5 re-check that supports the exemption for the R13 wheel **was performed in this task (§3.2)**. This is an exemption record, **not** a passed live probe. No keys were read. |

**Acceptance conclusion: 12/12 offline steps passed; step 13 exempted
(not run) with its supporting adapter re-check DONE. This is NOT 13/13,
and it is not a publication decision.** The post-build full suite is
reported separately in §5, where it is green in Worker D's runs this
round — that does not change the 12/12 step results above, and the
12/12 does not by itself claim a green suite; §5 is the suite claim.

### 3.1 Core negative cases — 10/10

From `artifacts/R13/release_candidate/negative_cases.json`
(`all_passed: true`, SHA256
`e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` —
byte-identical to the R11/R12 file, same cases and same results):
`validate_request_missing_model`,
`adapter_config_unknown_provider`, `map_error_401_authentication_no_retry`
(401 → `authentication_error`, no retry), `map_error_429_rate_limited_retry`
(429 → `rate_limited`, retry allowed), `stale_delta_rejected`,
`duplicate_offer_ack_idempotent` (state `OFFERED`), `complete_wrong_answer_fails_closed`
(`passed=False`), `stale_receiver_epoch_rejected`,
`unknown_revision_stays_unknown`, `invoke_native_unsupported`.

### 3.2 Adapter re-check (R13 vs R12) — DONE, 5/5 identical

Unpacked the R13 wheel read-only and the R12 wheel read-only in a
single exec session (both wheels unpacked fresh, then compared —
the R12 incident note applies: `/tmp` is not shared across exec
sessions on this VM, so a cross-session comparison would compare
missing directories; this check was done in one session):

| File (`relaypatch/adapters/…`) | SHA256 — R13 wheel | SHA256 — R12 wheel | Identical |
|---|---|---|---|
| `__init__.py` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | YES |
| `base.py` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | YES |
| `capabilities.py` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | YES |
| `openai_compatible.py` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | YES |
| `probe.py` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | YES |

**Result: 5/5 adapter files byte-identical (same SHA256).** The five
hashes are also exactly the W14 probe-passed values in
`artifacts/R6/live_probe_exemption.md` §2, so the R13 adapters are
byte-identical to the W14 probe-passed wheel directly as well as to
R12. The P1-R5-02 exemption chain remains valid. `manifest.json`
(`live_probe.adapter_recheck`) and `package-check.json` (limitation
wording) record this measured result. No adapter file changed since
R11 (R12 and R13 changed only `verifiers.py` in shipped code).

### 3.3 Unpack check — DONE, all byte-identical

Unpacked the R13 wheel read-only (41 entries, confirmed): packaged
`report.html` SHA256 `1fd5393f…` = disk, INCONCLUSIVE (5
occurrences), no `verdict PASS` (0 occurrences); packaged
`verifiers.py` SHA256 `36d19af7…` = disk (the R13 final hash),
contains `PR_SET_NO_NEW_PRIVS` (9×), both unshare candidates with
`"-i"`, `PR_SET_PDEATHSIG` (11×), `_nspid_depth` and
`_proc_ns_member` present, `RELAYPATCH_CALLER_PID` 0 hits,
`whole-tree` / `whole_tree` / `完整终止` 0 hits and `whole tree` 3
hits (see §1 — the three are R12-03 design comments);
`test_recovery.py` is **not** shipped in the wheel (as in all prior
rounds); packaged `report.py` SHA256 `9463bdd5…` = disk, contains
`CORRECTED_VERDICT_REASON` (3×) and `CORRECTED_STRICT_READING_NOTE`
(3×). Full-wheel R13-vs-R12 entry diff: only
`relaypatch-0.0.1.dist-info/RECORD` and
`relaypatch/verification/verifiers.py` differ; 39 entries identical,
no entries added or removed — exactly as expected, since R13 changed
only `verifiers.py` in shipped code.

### 3.4 Secrets rescan — DONE, 0 true hits

Strict patterns on the unpacked wheel **and** on the R13 candidate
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
never sent anywhere; no live call was made; the packaged line is
byte-identical to the disk source line). Same 12-count composition
as R9/R10/R11/R12. No live-probe evidence exists in the R13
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
R13 changes nothing about /tmp, /dev/shm, or /var/tmp handling; the
R11 canonical stands unchanged, including the dated notes that the
IPC sentence now reads "fixed by Worker A, pending R12 final review
裁定" (now pending the R13 final review instead) and the tempdir
lease-directory row is superseded by the lease directory move to
`~/.local/share/relaypatch/sandbox-leases-<uid>`. This unification
changes wording only; it does not close P1-R8-02, does not change the
R12 `FINAL_VERDICT: FAIL`, and does not change GitHub public upload
NOT APPROVED.

## 5. Regression check — full suite and standalone, both green in Worker D's runs

### 5.1 Worker D's runs on the R13 final tree

| # | When / by whom | Command | Result |
|---|---|---|---|
| 1 | Worker A, final | full suite | **Ran 372 in 205.505s, OK (skipped=2)** — log `/tmp/r13_full_suite.txt` (SHA256 `fda97b56…`) |
| 2 | Worker A, final | 10 new tests | **Ran 10 in 32.643s, OK** — transcript `artifacts/R13/r13_postfix_transcript.txt` |
| 3 | Worker A, pre-fix | 10 new tests | **Ran 10 in 32.475s, FAILED (failures=10)** — transcript `artifacts/R13/r13_prefix_transcript.txt` |
| 4 | **D, full suite (this task)** | `cd relaypatch && python3 -m unittest discover -s tests` | **Ran 372 in 209.182s, OK (skipped=2)**, 0 `FAIL:` lines. Transcript `artifacts/R13/r13_d_full_suite.txt` (15,938 B, SHA256 `9ed81f08d6fbb27abe9f998db47da525d16d5483f6356bdb73794aa545a988fe`) |
| 5 | **D, standalone (this task)** | `cd relaypatch && PYTHONPATH=tests python3 -m unittest test_recovery.ExecutionSafetyTests` | **Ran 93 in 192.456s, OK (skipped=1)**, 0 `FAIL:` lines. Transcript `artifacts/R13/r13_d_standalone.txt` (1,910 B, SHA256 `5034f913c07f5d0a8ba106724264f78926a54a5ca508b99c9b272010702ac0a9`) |

**Reading the table:** Worker D's counts match Worker A's exactly
(372 full, 93 standalone) — but they are independent re-runs, not
copies: the transcripts above are Worker D's own files with their
own SHA256. The two `{"status": "ERROR", ...}` JSON lines printed
after the full suite (`demo-full requires a new database path`,
`verification database does not exist`) are test-printed known
non-failure output — they also appear in R12's green runs and do not
affect the OK conclusion. No run was omitted: Worker D ran the full
suite once and the standalone once, and both passed on the first
attempt. This contrasts with R12, where Worker D's final-tree full
suite FAILED 4 tests (§5.2 of the R12 acceptance doc) and the flake
pattern had to be recorded; **no such failure occurred in R13, and
none is claimed to have been hidden** — had one occurred, it would
have been recorded the same way (the R12 run-19 precedent). The
R12 flake history is not erased by this green run: a single green
run does not prove the load-dependent flake pattern is gone (R12's
own table shows the same tree passing sometimes and failing other
times); it only proves this tree passed in these two runs. The R13
final review must weigh that.

No leftover state after the runs: no `/tmp/relaypatch-sandbox-*`
directories, 0 processes with uid 60000, lease data home empty.

### 5.2 Retained regressions — all present, all passing inside the green runs

ExecutionSafetyTests, counted by loader on the final tree: **93
total** (57 baseline + 25 R12 + 1 fix-up-round-2 residual-scan
regression + 10 R13), of which **10 are `test_r13_*`** and **25 are
`test_r12_*`** (grep counts on `test_recovery.py` agree: 10 / 25).
The 10 new R13 tests are listed in Worker A's evidence §四 (all
`test_r13_*`, R13-01–R13-05); their pre/post transcripts are in
`artifacts/R13/` (§6).

Retained regressions sampled by name (all verified present by grep
in `test_recovery.py`; all inside the green full-suite and
standalone runs above — no subset-only run is used for the
acceptance claim; the full-suite counts in §5.1 are the claim):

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
- R11 IPC 5 + lease 9 + scan 7 (carried; IPC and scan were not
  redone in R13).
- R12 25 (§R12-01–R12-04 in Worker A's R12 evidence file) + the
  fix-up-round-2 `test_residual_scan_tolerates_vanished_entry`.
- R13 10 (§R13-01–R13-05 in Worker A's R13 evidence file).

### 5.3 Validator (final tree, this task)

`python3 artifacts/W13/validate_report.py` → **20 PASS, 0 FAIL,
`ALL CHECKS PASSED`** (20/20, counted from `^PASS`/`^FAIL` lines).

## 6. Verdict §四 acceptance — 6 items, each against Worker A's evidence

From `artifacts/R12/gpt_r12_verdict.md` §四 (the R13 brief), with
Worker A's evidence cited per item (Worker D re-verified the
transcripts' hashes and the fix file's hash on disk; the test
outcomes below are Worker A's, stated as such — Worker D's own
re-runs in §5.1 confirm the post-fix state at suite level, not each
item in isolation):

1. R11 格式租约：caller 和 bootstrap 已死，但 UID 60000 仍被存活进程使用，
   第二次 acquire 不得取得 UID 60000。——满足（Worker A 证据）。
   `test_r13_r11_lease_with_live_uid_holder_blocks_second_acquire`
   修前失败、修后通过；`_acquire_sandbox_outer_ids()` 与第二轮
   `_run_restricted` 均断言 `uid != 60000`（证据 §三.1、§二 Fail-open 1、
   §四；并见 §四关于 `_id_usable` 纵深防御的诚实说明：修前这两处生产路径
   断言也被 `_id_usable` 的存活进程检查挡住，真正区分修前/修后的是其上的
   直接租约判定断言 `False is not None`）。
2. 没有 namespace 信息、bootstrap 已死，不得单凭 bootstrap PID 死亡证明整个树死亡。——满足（Worker A 证据）。
   `test_r13_no_namespace_dead_bootstrap_is_unknown_not_dead` 修前失败、修后通过；
   `_sandbox_tree_alive()` 返回 `None`（证据 §三.2、§一 R13-01）。
3. 已绑定 namespace，但一个进程的 namespace symlink 无法读取，必须判定 LIVE/UNKNOWN，
   不能 STALE。——满足（Worker A 证据）。3 个 readlink 注入测试（EACCES / EPERM / EIO）修前失败、修后通过；
   扫描返回 `None`，租约 LIVE（证据 §三.3、§一 R13-02、§二 Fail-open 2a）。
   区分依据：可证明非成员（NSpid 深度）的条目才跳过；其余一律未知。
4. 严格 UID/GID 扫描遇到单条目读取错误，不能把未知状态当作空集合。——满足（Worker A 证据）。
   5 个 status 注入测试（Uid：EACCES / EPERM / EIO；Gid：EACCES / EPERM）修前失败、修后通过；
   扫描返回 `None`（证据 §三.4、§一 R13-03、§二 Fail-open 2b；变异测试 C 隔离证明注入断言本身区分修前/修后）。
5. 修复前必须能够重新复现本轮两个实际问题；修复后必须证明反转。——满足（Worker A 证据）。
   修前笔录 `artifacts/R13/r13_prefix_transcript.txt`（10,174 B，SHA256
   `4f5d35092fee566a370d95a31f5718c0e046c3cca9f1d6a7ff35e43132477126`）：
   `Ran 10 tests — FAILED (failures=10)`；修后笔录
   `artifacts/R13/r13_postfix_transcript.txt`（2,103 B，SHA256
   `152f98d678e1073a3fdbf0afeb442602b5542ca92dc5dd9946c5ac06213144f2`）：
   `Ran 10 tests — OK`。两份笔录的哈希由 Worker D 在磁盘上重核，与任务简报一致。
   另有三份变异日志（`/tmp/r13_mutation_{A,B,C}.txt`，Worker A 的，哈希见其证据 §四）：
   变异 A 7 失败、变异 B 3 失败（恰好 3 个 readlink 测试）、变异 C 5 失败（恰好 5 个 strict 测试）——
   三处修复各自独立承载、互不掩盖。
6. R12-01、R12-02、R12-04、IPC、残留扫描已有的通过区域全部保留。——满足。
   全量套件 372 通过（R12 的 362 + 新增 10），standalone ExecutionSafetyTests 93 通过
   （R12 的 83 + 新增 10），0 个 `FAIL:` 行 — Worker A 的数字，Worker D 在 §5.1 中独立重跑核对一致。

## 7. Files produced / changed by this task

- **New:** `artifacts/R13/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (168,941 B, sha256 `0cd6455883ccc677b1d79a9f00145eb5ea27398f084a73f8109bcf5c5c766b9d`,
  41 entries),
  `artifacts/R13/release_candidate/{install_matrix.json, negative_cases.json,
  config_check.json, savings_sweep.json, manifest.json}`,
  `artifacts/R13/release_acceptance.md` (this file),
  `artifacts/R13/r13_d_full_suite.txt`,
  `artifacts/R13/r13_d_standalone.txt`.
- **Updated:** `relaypatch/validation/package-check.json` (new wheel hash/size;
  `wheel.file` points at the R13 candidate path; limitation reworded to R13 as in §0,
  with the adapter re-check marked DONE; SHA256
  `703e70881f32f1ec6e89355af5b4b62f533bc0ee9eef8551d105aa476f5c6e44`,
  1,492 B).
- **Untouched (verified by hash before and after):** root `MANIFEST.sha256`
  (`d0367615…`), all ten old wheels (`a0c54013…` ×2, 103,662 B; `6e1f579a…`,
  124,292 B; `f6cb106a…`, 125,927 B; `2887c253…`, 127,932 B; `6e865d4d…`,
  133,312 B; `d33cf1b0…`, 139,415 B; `51d5f394…`, 148,517 B; `ab753a97…`,
  160,100 B; `e582eb23…`, 167,140 B),
  `artifacts/W14/release_candidate/`, `artifacts/R5/release_candidate/`,
  `artifacts/R6/release_candidate/`, `artifacts/R7/release_candidate/`,
  `artifacts/R8/release_candidate/`, `artifacts/R9/release_candidate/`,
  `artifacts/R10/release_candidate/`, `artifacts/R11/release_candidate/`
  and `artifacts/R12/release_candidate/` in full,
  `artifacts/W12/results/live3_run.json` (`2c47f9b3…`),
  `artifacts/W12/make_live3_results.py` (`77f48658…`),
  `verifiers.py`, `test_recovery.py`, `report.py`, `report.json`,
  `report.html`, `live3.md`, `release_decision.md`, `validate_report.py`,
  `report_validation.json`, `review_package.md`, `tasks/progress.json`,
  `tasks/NEXT_ACTION.md`, and the W14 acceptance scripts
  (`accept_release_candidate.py` `1babf077a…`,
  `run_rc_negative_cases.py` `58eeb7f0…`, `run_rc_live_probe.py`
  `734e8794…`). No source or test file was modified by Worker D — no
  source problem was found during acceptance that required a fix-up.

## 8. Remaining limitations (honest record)

- **Wheel build hash is not unique.** Rebuilding the same tree does
  not guarantee byte-identical output (R12's lesson, carried): the
  candidate is defined by the hash of the wheel actually built and
  installed in this task (`0cd64558…`), not by any rebuild. A future
  rebuild from the same tree would produce a different hash and
  would need its own acceptance run.
- **Python 3.11 and Windows still untested** (carried from
  R6/R7/R8/R9/R10/R11/R12): acceptance ran on Linux x86_64 + Python
  3.12.3 only; Python 3.11 and Windows are NOT_RUN, not guessed
  compatible.
- **live3 remains INCONCLUSIVE** (unchanged): cost completeness is a
  necessary condition for PASS and is not met (410 unknown-cost runs);
  this acceptance does not change that.
- **W11 overall still NOT CLOSED**: whether W11's full execution-safety
  properties are closed is for the R13 final review to decide;
  `release_decision.md` still says NOT CLOSED (R11 section, dated
  2026-11-29; R12-05 is a doc-sync section only). This acceptance
  does not close it.
- **Step 13 not run**: the two-provider live probe is covered only by
  the P1-R5-02 exemption record, whose R13 adapter re-check is DONE
  (§3.2). No keys were read in this task. The exemption covers the
  adapter modules only; the R13 verifier code itself was not the
  code that ran in the W14 probe (same scope note as R6 §7.2).
- **R13-02 netns skip is one grade weaker than pidns.** The pidns
  NSpid-depth proof is a kernel-level fact; the netns side's skip
  of the same process rests on a product invariant (one unshare
  enters both namespaces at once, no path enters only one) plus a
  readability argument (a foreign process lacks our CAP_SYS_ADMIN
  and cannot setns into ours). If a future product path put a
  process into only the recorded netns, that process could be
  missed. Mitigation: the R13-02 tests cover pidns (as did GPT's
  reproduction); netns-only leases do not exist in the product, and
  a netns read failure still strictly returns unknown. (Worker A
  evidence §六.1, stated as-is.)
- **Best-effort scan unchanged.** `_live_ids_in_proc()` (used by
  `_uid_in_use` / `_id_usable` as defence in depth) still skips
  unreadable entries — it is a defence-in-depth gate, not the lease
  stale gate. Consequence: a never-leased identity whose holder's
  status happens to be unreadable could in principle be selected by
  acquire; once leased, the strict gate takes over. Pre-existing R12
  behaviour, untouched this round. (Worker A evidence §六.3.)
- **Availability cost of fail-closed /proc.** Persistent `/proc`
  unreadability (strict scan or ns scan returning `None`) keeps the
  affected identity LIVE until the host restarts or `/proc`
  recovers — the same trade-off as R12's listdir rule. The
  permanently resident foreign processes on this host do not
  trigger it (the depth rule covers them), but an extreme `/proc`
  fault still would. (Worker A evidence §六.4.)
- **A single green run does not retire the R12 flake pattern.**
  R12's table shows the same tree passing the full suite sometimes
  and failing it other times under load; this round's two green
  runs (§5.1) are consistent with the flake being absent, not proof
  of it. The R12 failure modes (uid-skip `60001 != 60000`,
  residual-scan TOCTOU refusal on a vanishing run dir, victim
  dying early under memory pressure) remain known load-dependent
  behaviours of this VM; free memory during this task's runs was
  142–229 MB.
- **No per-run cgroup `pids.max`** (R10 legacy limitation, unchanged):
  the per-run cgroup could not be established on this host, so process
  limits rest on the downgraded-uid NPROC mechanism.
- **Known pre-existing OOM flake — `test_r12_concurrent_runs_never_publish_caller_pid_env`** (from
  `artifacts/R12/r12_standalone_fixup.md`, "Known pre-existing flake",
  and Worker A's R12 evidence §7 limitation 6, stated as-is): eight
  simultaneous sandboxes exceed this VM's memory (131–149 MB free at
  the time) and one or two are SIGKILLed with exit 137 — a
  pre-existing peak-load ceiling, not an R12 defect. It passed in
  this round's runs, but the ceiling has not gone away.
- **Worker A residual limitations** (from
  `artifacts/R13/p1_r8_02_lease_judgment_fix.md` §六, stated as-is,
  not softened):
  1. **NSpid depth rule assumes the recorded pidns is a strict child
     namespace of the caller's pidns.** True for namespaces recorded
     by `bind_sandbox_tree`; the degenerate case (recorded pidns is
     the caller's own) is guarded by an early `return True`. The
     rule computes on relative depth if the caller itself runs in
     nested pidns, but that environment was not tested.
  2. **Kill-asap 15-second bound is still a judgement value; OOM
     mechanism unproven** (R12 legacy, unchanged): the kill-asap
     loop is supporting evidence only; the deterministic proof is
     the pause-seam kill-point tests.
  3. **Test helpers are platform-limited.** `_r13_spawn_pidns_member`
     uses `os.unshare(CLONE_NEWPID)` (Linux only);
     `_r13_spawn_uid_holder` uses `setuid(60000)` (needs root) —
     same premises as the rest of the suite.
  4. **Host privilege.** This VM's host sets `NoNewPrivs: 1` for all
     processes and the VM runs as kuid 131072, not true root. No
     proof here depends on real-root behaviour and none was
     attempted.
  5. **Process note.** The first pre-fix transcript's R13-04 test
     once failed on a lease-bind race (read the lease before bind
     was written); fixed by waiting for bind (30 s cap) and the
     pre-fix transcript re-recorded with the final tests. A
     `_r13_spawn_pidns_member` pipe-read defect (read-to-EOF blocked
     ~60 s per run while the grandchild held the write end) was
     fixed to a single read; the run containing it was killed and
     discarded, not recorded. Pre/post transcripts are products of
     the final tests.
- **Worker B residual limitations** (from
  `artifacts/R11/p1_r8_02_lease_fix.md`, stated as-is; R11 lease
  work, carried into R13):
  - **Startup-window orphan (~2%, kill-asap mode)**: if the caller dies
    while the tree is still starting up, the tree can rarely survive.
    Each mechanism was verified in isolation; the end-to-end kill-asap
    window still has an un-isolated rare interaction. Impact is bounded:
    the lease stays fail-closed until expiry + grace; the tree is
    bounded by the command timeout. (R12-01–R12-04 addressed the
    pipe/channel/tree-binding parts; the residual window statement
    is Worker B's original.)
  - **Renewal-interval window**: after the lease directory is deleted,
    rebuild happens at the next renewal tick (up to 60 seconds by
    default, 1 second in tests); inside the window the run loses lease-file
    protection, but the sandbox itself and the live-process check still hold.
  - **Identity recyclable after expiry + grace**: even if a damaged run is
    still executing, its identity can be taken by another run once TTL +
    300-second grace have passed — inherent to TTL recycling; renewal only
    mitigates while the caller lives. (R12 deletes the unconditional
    past-expiry+grace reclaim for bound trees; the never-bound acquire
    path keeps a version of it.)
  - **Old tempdir lease directories are not migrated and not deleted**:
    leases there expire naturally by TTL; deleting them could collide
    with a running R10 process's release.
  - **No literal true-root run**: all measurements on kuid-131072; the
    kuid-0 host argument is constructive, not a claim of having run as
    literal root.
  - Also: only the lease leaf directory's 0700 is enforced, not
    intermediate directories under the data home; the (b)/(d)
    production-path identity assertions are carried jointly by the lease
    + the live-process check.
