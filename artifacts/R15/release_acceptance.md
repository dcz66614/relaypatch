# RelayPatch R15 — Release Acceptance (Worker D, 2026-11-30)

Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no live probe, no ChatGPT, no browser
task, no API keys read, no GitHub upload, `~/MEMORY.md` untouched,
`tasks/progress.json` and `tasks/NEXT_ACTION.md` untouched,
`artifacts/R1/review_package.md` untouched (Worker E's),
`artifacts/W14/release_decision.md` untouched,
`artifacts/R14` untouched, root `MANIFEST.sha256` untouched.
Acceptance run: 2026-11-30 ~19:20–19:29 UTC (full suite ~205.8 s,
standalone ~197.5 s, validator 20/20, W14 acceptance run 1 ~19:27,
12/12 on the first attempt — no failed acceptance run this round).

## Status (read first): W14 OFFLINE ACCEPTANCE PASSED 12/12, AND the full suite is green in Worker D's own runs

The R15 wheel passed the 12 offline W14 acceptance steps from a clean
venv (run 1, exit 0, `ALL RC CHECKS PASSED`, `all_passed: true` in
`install_matrix.json`), with core negative cases 10/10, the adapter
5/5 comparison, the unpack byte-identity checks, and the secrets
rescan with 0 true hits — all performed by Worker D in this task.
**The post-build full suite is also green in Worker D's hands (see
§5): `Ran 390 tests in 205.819s — OK (skipped=2)`, and the standalone
ExecutionSafetyTests run is green too: `Ran 111 tests in 197.462s —
OK (skipped=1)`.** Both counts match Worker A's claims for the full
suite and the standalone exactly (390 and 111 — contrast R14, where
Worker A's standalone "102" differed from the loader-verified 106;
no such discrepancy this round). Worker D re-ran both independently
rather than copying Worker A's numbers. Whether this candidate may be
published remains subject to the R15 final review (`FINAL_VERDICT:
PASS` required) — this acceptance alone is not a publication decision.

Context: R14 final review FAIL (`FINAL_VERDICT: FAIL`,
`artifacts/R14/gpt_r14_verdict.md`, 10,501 B, SHA-256
`590a5f4b…`). Accepted: R14-01, R14-02, R14-03, R14-04, R14-05,
R14-08; R14-07 accepted but incomplete coverage; R14-06 NOT
ACCEPTED. The single open blocker was P1-R8-02, still OPEN on the
lease-staleness path: GPT reproduced a fail-open in the R14 wheel
with the real `_acquire_one_id()` (verdict §一): caller dead, R11
lease expired, sandbox_pid still alive, `/proc/<sandbox_pid>/stat`
injected EACCES, sandbox_pid liveness None, no UID 60000 holder yet,
`_sandbox_tree_alive()` None → `lease_stale=True`, real
`_acquire_one_id()` took UID 60000. Worker A fixed it in R15
(evidence `artifacts/R15/p1_r8_02_sandbox_pid_unknown_fix.md`,
13,651 B, SHA-256 `c2461c91…`): R15-01 sandbox PID unknown-state
fail-closed — in the caller-dead, no-namespace old-format lease
branch of `_lease_is_stale()`, `_pid_alive_strict()` returning None
now keeps the lease LIVE (`if sandbox_alive is not False: return
False`), instead of falling through like False. `verifiers.py` SHA
`d83a566b…`, 221,115 B (+1,018 B vs R14); `test_recovery.py`
(Worker A) SHA `b509437f…`, 391,016 B (R14 + 5 new `test_r15_*`).
Worker A reports: full suite Ran 390 OK (skipped=2), standalone
Ran 111 OK (skipped=1), validator 20/20, prefix transcript 5 new
tests 4 FAIL / 1 ok, postfix transcript 5/5 OK, both GPT repro
points reversed, one mutation run (M1) failing exactly the 4 tests
its reverted fix covers.
live3 formal conclusion remains **INCONCLUSIVE**, unchanged.

## 0. Method note: how the W14 script was adapted — and the execution-risk notice, recorded, not erased

`artifacts/W14/accept_release_candidate.py` run as-is would violate
the R15 iron rules: it rebuilds into `relaypatch/dist/` (overwriting
the old wheel file), copies the new wheel over
`artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
(same filename as the old wheel), and `run_rc_negative_cases.py`
overwrites `artifacts/W14/release_candidate/negative_cases.json`. So
the 12 offline steps were run through adapted copies in
`artifacts/R15/` (`r15_accept.py`, `r15_negative_cases.py` — kept on
disk in the workspace this round, unlike R14's `/tmp` copies, so the
adaptation itself is reviewable; `/tmp` is not shared across exec
sessions on this VM) whose changes vs. the W14 originals are path
redirections (verified by `diff -u`, only the hunks below):
`ROOT` set explicitly, `RC_DIR` →
`artifacts/R15/release_candidate/`, venv →
`/tmp/relaypatch-rc-venv-r15`, workdir → `/tmp/rc-work-r15`, wheel
build `-w` → `/tmp/r15-wheel-dist` (same
`python3 -m pip wheel . --no-deps --no-build-isolation` command; the
new wheel is globbed from the build dir while `old_wheel_info` is
still captured from `relaypatch/dist/` before the build, and the
recorded `wheel.file` is the R15 candidate path), negative-cases
script → `artifacts/R15/r15_negative_cases.py` with its output → the
R15 dir, and the experiment label → "R15 release-candidate
acceptance". All step logic, assertions, thresholds and the
`openai==3.57.0` SDK install are unchanged. The W14 originals were
not edited (hashes re-checked after the run:
`accept_release_candidate.py` `1babf077a…`,
`run_rc_negative_cases.py` `58eeb7f0…`,
`run_rc_live_probe.py` `734e8794…` — identical to the pre-task
values and to R14's record).

One further change, required by this task (not a path redirection):
the no-live branch of step 13 now records the P1-R5-02 exemption
instead of "--live not passed" — `live: {"ran": false, "exempted":
true, "reason": "live probe exempted per P1-R5-02: adapter modules
byte-identical to W14 probe-passed wheel; re-checked R15 vs R14
wheel; see artifacts/R6/live_probe_exemption.md", "evidence":
"artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate":
0.0001198}`. The "re-checked R15 vs R14 wheel" phrase in that
record is **true when written**: the adapter re-check (§3.2) was
performed by Worker D in this same task before this file was
finalised. The step was **not** run and is **not** recorded as PASS;
it is recorded as exempted, with evidence.

One environment note (not a product failure): the `openai==3.57.0`
SDK install in step 3 returned rc=0; no model call and no live call
was made.

The `package-check.json` limitation about the live probe is written
in the R15 wording (no live probe ran in R15; exemption per
P1-R5-02, with the adapter re-check explicitly marked DONE in this
task) instead of the inherited "beyond the two-provider live probe"
phrasing, which is false for R15 — same correction R6/R7/R8/R9/R10/
R11/R12/R13/R14 made for their rounds. The limitation was edited after
the acceptance script ran (the script itself writes the generic
wording); the wheel hash/size in that file are the script's own
values, untouched by the edit.

Execution-risk notice, recorded honestly: during this task one exec
result (the read-only `sha256sum`/`cat` of the acceptance outputs,
~19:27 UTC) arrived with an execution-risk check notice attached.
No command was actually refused — every command in this task
returned exit 0 with real output, including that one — and no file
was blocked from being read. Per the 2026-11-20 lesson recorded in
`AGENTS.md` (such notice text is not itself a block; the command's
actual exit code and output govern), work continued; the flagged
result contained only JSON text (install_matrix.json and
package-check.json), which was read as text, not executed. No
credential, upload, or live action was involved. This note is here
so the notice is not silently missing from the record, not because
anything was stopped or bypassed.

## 1. Freeze — current (R15 final) source tree

No git repository exists under the handoff root (`git status` → "not
a git repository"), so the freeze is a file list + SHA256, measured
on disk in this task (all values below were recomputed from disk,
not copied from the task brief):

| File | SHA256 | Size |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `d83a566b96ed9ee162f9f53cf348a7dac75f28cf00acef5c1c16b27871aef08f` | 221,115 B |
| `relaypatch/tests/test_recovery.py` | `b509437f67b912a57a26e16ce93fbaad85976c4d7994b58a41a2c41b8b37bdec` | 391,016 B |
| `relaypatch/relaypatch/report.py` | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | 56,763 B |
| `artifacts/W13/report.json` | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | 36,310 B |
| `relaypatch/examples/report.html` | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | 29,271 B |
| `artifacts/W12/live3.md` | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | 36,528 B |
| `artifacts/W13/validate_report.py` | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` | 25,615 B |
| `artifacts/W13/report_validation.json` | `3e61b3cc2d015d7677ee31745bfd51ea8dc8846bf43a59bcee9dd3fc82e5e7fe` | 3,141 B |
| `artifacts/W14/release_decision.md` | `0bcefb44d14fd45b9939477d9c5da337c99eaafc7abe9d589ee406d13d5dacad` | 51,238 B |
| `artifacts/R1/review_package.md` | `c3667713c1901b7b69eb7e04c701a2265536df41e89ebeb05fdc85acc96ecd72` | 214,590 B |
| `MANIFEST.sha256` (root freeze snapshot) | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | 9,604 B |

Notes on the freeze values:

- `live3.md` is `019b3ea6…` — the current hash, **not** the R5 value
  `563a37a6…`. It was measured on disk in this task.
- `review_package.md` is `c3667713…` (214,590 B) — the current disk
  hash, recorded in `manifest.json` as a **pending** value with an
  explicit dated note (2026-11-30 ~19:28 UTC): the title/status
  lines already say "R15 同一新对话第 5 轮待发" and the R14 section
  (line 20) refers to the "R15 更新" section, but **no such section
  exists in the file yet** — Worker E has not appended it. The
  R14-final value `2c884a5c…` (212,816 B) is **not** used as the R15
  value anywhere. After Worker E appends the R15 section, the
  coordinator must rewrite the manifest item to the new final
  hash/size; until then the manifest entry is pending, not final
  (same handling as R14's `ea20cf0d…` pending entry, later rewritten
  by Worker D2 to `2c884a5c…`).
- `release_decision.md` is `0bcefb44…` — the current disk hash
  (Worker B's R14-08(b) sync, including the R13 verdict FAIL record
  at the top; unchanged by this task; no R15 sync by this worker).
- `verifiers.py` is `d83a566b…` and `test_recovery.py` is
  `b509437f…` — the R15 final hashes from Worker A's evidence file,
  re-verified by Worker D on disk before and after the build
  (identical both times).
- Root `MANIFEST.sha256` was **not modified** (hash above, unchanged
  before and after this task).

Freeze checks performed on disk:

- `verifiers.py` contains the R15 mechanism: the caller-dead,
  no-namespace old-format lease branch now reads
  `sandbox_alive = _pid_alive_strict(sandbox_pid)` followed by
  `if sandbox_alive is not False: return False` (:3604–3605), with
  the R15 tri-state comment (:3593–3603); plus the carried R14
  mechanisms (`_live_ids_in_proc` delegating to
  `_live_ids_in_proc_strict`, `_uid_in_use` / `_gid_in_use`
  returning `bool | None`, `_id_usable` treating `None` as unusable,
  `_lease_identity_holder_dead` and the `has_sandbox_pid` split in
  `_lease_is_stale` (:3462)); plus the carried R13 mechanisms
  (`_nspid_depth()`, `_proc_ns_member()`, the strict scan's
  fail-closed except block); plus the carried R12 mechanisms
  (`PR_SET_NO_NEW_PRIVS` (9 occurrences in the packaged wheel,
  §3.3), both unshare candidates with `"-i"`,
  `PR_SET_PDEATHSIG` (11 occurrences in the packaged wheel),
  `_SANDBOX_LEASE_RENEW_INTERVAL_SECONDS = 60`,
  `_lease_data_home()` / `sandbox-leases-<uid>`); and **zero**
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

## 2. Wheels — old (not candidates) vs. new (R15 candidate)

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
| **Old — SUPERSEDED** | `artifacts/R13/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `0cd6455883ccc677b1d79a9f00145eb5ea27398f084a73f8109bcf5c5c766b9d` | 168,941 B |
| **Old — SUPERSEDED** | `artifacts/R14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6aa1d0128cb99dca179f350385bf1c6f7accbc1eac85212047ea9d093e0ebb72` | 170,146 B |
| **New — R15 candidate** | `artifacts/R15/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `e0fe7905d60b2512320e820d0b08a44949f1bde90ef264f460e110c436eb8194` | 170,474 B |

Old-wheel disposition: **not deleted, not overwritten, not renamed,
not masked.** All twelve old copies remain byte-identical (same SHA256
before and after this task; the post-finalisation re-listing matches
the pre-build measurement). The R14 wheel is now labelled SUPERSEDED
(its packaged `verifiers.py` still tests only truthiness of
`_pid_alive_strict(sandbox_pid)` in the caller-dead old-format lease
branch — the GPT-reproduced fail-open); the W14 copies remain the
probe-passed wheels referenced by the P1-R5-02 exemption linkage.
The `artifacts/W14/release_candidate/`, `artifacts/R5/` …
`artifacts/R14/release_candidate/` directories are untouched. (The
R12 pre-fix-up build `ebf9c958…`, 165,971 B, no longer exists as a
file — it was overwritten by R12's own fix-up-round-2 rebuild; its
hash/size are carried in `manifest.json` from R12's record. The R14
run-1 build is recorded the same way in the R14 manifest as a
`sha256_prefix` only.)

New wheel build: `cd relaypatch && python3 -m pip wheel . --no-deps
--no-build-isolation -w /tmp/r15-wheel-dist` (setuptools 68.1.2, wheel
0.42.0, Python 3.12.3), built 2026-11-30 ~19:27 UTC (run 1, the only
acceptance run this round).
**The candidate is the wheel the acceptance run actually built and
installed: `e0fe7905…`, 170,474 B, 41 entries** (entry count
confirmed by unpack re-check in this task, §3.3). No rebuild was
performed after the acceptance run: the tree did not change between
the build and finalisation (freeze hashes re-verified after
finalisation, identical). Note on build reproducibility (carried from
R12/R13/R14): wheel builds from the same tree are not byte-identical
across builds, so the candidate is defined by this hash, not by
"rebuild and compare".

New candidate manifest: `artifacts/R15/release_candidate/manifest.json`
(new wheel + old wheels + freeze hashes + acceptance pointer; SHA256
`b6deab715bbfb86df7d2ed1ac147b1f2283e7418f89194c366ccf1a52bd4b41e`,
6,684 B).

## 3. W14 acceptance — 12 offline steps re-run from the installed wheel (+ step 13 exempted, re-check DONE)

Clean venv: `/tmp/relaypatch-rc-venv-r15`, Python 3.12.3; wheel installed with
`pip install --no-index`; `openai==3.57.0` installed per the W14 script
(rc=0; no model call, no live call was made). Workdir `/tmp/rc-work-r15`
(outside the source tree, `PYTHONPATH` stripped). Command:
`python3 artifacts/R15/r15_accept.py` (no `--live`), run 1 exit 0,
`ALL RC CHECKS PASSED`. Full step output is in
`artifacts/R15/release_candidate/install_matrix.json`
(`all_passed: true`; SHA256
`1e82077cb0e52d406ac547c31c25668296790371dc7157877b8992ba44d758dd`,
2,718 B). The script's own stdout is saved as
`artifacts/R15/r15_d_accept_run1.txt` (SHA256
`26e23d0633a806a5f907f526496f081a5c907c9295be765994848c25a5900237`).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w /tmp/r15-wheel-dist` → `relaypatch-0.0.1-py3-none-any.whl`, 170,474 B, sha256 `e0fe7905d60b2512`; copied to `artifacts/R15/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv `/tmp/relaypatch-rc-venv-r15`, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R15 copy) rc=0 — **10/10** (see §3.1). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: schema version, live budget $0, max single $0, gpu 0, publish/send/telemetry false, decimal budgets — failed: [] (`config_check.json`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`). |
| 13 | `live_two_provider_end_to_end` | **EXEMPTED — NOT RUN (re-check DONE)** | No `--live` passed and no live call was made. Per P1-R5-02 (`artifacts/R6/live_probe_exemption.md`) the step is recorded as exempted in `install_matrix.json` with evidence and `probe_cost_usd_list_estimate` 0.0001198. The adapter 5/5 re-check that supports the exemption for the R15 wheel **was performed in this task (§3.2)**. This is an exemption record, **not** a passed live probe. No keys were read. |

**Acceptance conclusion: 12/12 offline steps passed (run 1, first
attempt); step 13 exempted (not run) with its supporting adapter
re-check DONE. This is NOT 13/13, and it is not a publication
decision.** There was no failed acceptance run this round (contrast
R14 run 1, 11/12 on an adaptation bug). The post-build full suite
is reported separately in §5, where it is green in Worker D's runs
this round — that does not change the 12/12 step results above,
and the 12/12 does not by itself claim a green suite; §5 is the
suite claim.

### 3.1 Core negative cases — 10/10

From `artifacts/R15/release_candidate/negative_cases.json`
(`all_passed: true`, SHA256
`e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` —
byte-identical to the R11/R12/R13/R14 file, same cases and same results):
`validate_request_missing_model`,
`adapter_config_unknown_provider`, `map_error_401_authentication_no_retry`
(401 → `authentication_error`, no retry), `map_error_429_rate_limited_retry`
(429 → `rate_limited`, retry allowed), `stale_delta_rejected`,
`duplicate_offer_ack_idempotent` (state `OFFERED`), `complete_wrong_answer_fails_closed`
(`passed=False`), `stale_receiver_epoch_rejected`,
`unknown_revision_stays_unknown`, `invoke_native_unsupported`.

### 3.2 Adapter re-check (R15 vs R14) — DONE, 5/5 identical

Unpacked the R15 wheel read-only and the R14 wheel read-only in a
single exec session (both wheels unpacked fresh, then compared —
the R12 incident note applies: `/tmp` is not shared across exec
sessions on this VM, so a cross-session comparison would compare
missing directories; this check was done in one session):

| File (`relaypatch/adapters/…`) | SHA256 — R15 wheel | SHA256 — R14 wheel | Identical |
|---|---|---|---|
| `__init__.py` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | YES |
| `base.py` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | YES |
| `capabilities.py` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | YES |
| `openai_compatible.py` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | YES |
| `probe.py` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | YES |

**Result: 5/5 adapter files byte-identical (same SHA256 and same
size).** The five hashes are also exactly the W14 probe-passed values in
`artifacts/R6/live_probe_exemption.md` §2 (and equal the disk source
files under `relaypatch/relaypatch/adapters/`, re-checked in this
task), so the R15 adapters are byte-identical to the W14
probe-passed wheel directly as well as to R14. The P1-R5-02
exemption chain remains valid. `manifest.json`
(`live_probe.adapter_recheck`) and `package-check.json` (limitation
wording) record this measured result. No adapter file changed since
R11 (R12, R13, R14 and R15 changed only `verifiers.py` in shipped code).

### 3.3 Unpack check — DONE, all byte-identical

Unpacked the R15 wheel read-only (41 entries, confirmed): packaged
`report.html` SHA256 `1fd5393f…` = disk, INCONCLUSIVE (5
occurrences), no `verdict PASS` (0 occurrences); packaged
`verifiers.py` SHA256 `d83a566b…` = disk (the R15 final hash),
contains `PR_SET_NO_NEW_PRIVS` (9×), both unshare candidates with
`"-i"`, `PR_SET_PDEATHSIG` (11×), `_live_ids_in_proc` delegating to
the strict scan, `RELAYPATCH_CALLER_PID` 0 hits,
`whole-tree` / `whole_tree` / `完整终止` 0 hits and `whole tree` 3
hits (see §1 — the three are R12-03 design comments);
`test_recovery.py` is **not** shipped in the wheel (as in all prior
rounds); packaged `report.py` SHA256 `9463bdd5…` = disk, contains
`CORRECTED_VERDICT_REASON` (3×) and `CORRECTED_STRICT_READING_NOTE`
(3×). RECORD check: 40 hashed entries verified against the zip
(0 mismatches); the RECORD file itself is the single no-hash entry
(standard); RECORD names == zip names. Full-wheel R15-vs-R14 entry
diff: only `relaypatch-0.0.1.dist-info/RECORD` and
`relaypatch/verification/verifiers.py` differ; 39 entries identical,
no entries added or removed — exactly as expected, since R15 changed
only `verifiers.py` in shipped code.

### 3.4 Secrets rescan — DONE, 0 true hits

Strict patterns on the unpacked wheel **and** on the R15 candidate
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
byte-identical to the disk source line — the file hash
`56ace795…` matches disk, R14 and the W14 probe-passed value, so
the line is identical by hash transitivity; the token value itself
is not quoted here). Same 12-count composition as R9/R10/R11/R12/
R13/R14. No live-probe evidence exists in the R15 candidate dir (no
live run), so the W14 failure mode (provider error text with a
masked test key in evidence files) cannot recur here. The candidate
directory's JSON files contain 0 bare `sk-` occurrences.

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
R15 changes nothing about /tmp, /dev/shm, or /var/tmp handling; the
R11 canonical stands unchanged, including the dated notes that the
IPC sentence now reads "fixed by Worker A, pending R15 final review
裁定" (was "pending the R14 final review" in R14) and the tempdir
lease-directory row is superseded by the lease directory move to
`~/.local/share/relaypatch/sandbox-leases-<uid>`. This unification
changes wording only; it does not close P1-R8-02, does not change the
R14 `FINAL_VERDICT: FAIL`, and does not change GitHub public upload
NOT APPROVED.

## 5. Regression check — full suite and standalone, both green in Worker D's runs

### 5.1 Worker D's runs on the R15 final tree

| # | When / by whom | Command | Result |
|---|---|---|---|
| 1 | Worker A, final | full suite | **Ran 390 in 220.296s, OK (skipped=2)** — evidence `artifacts/R15/p1_r8_02_sandbox_pid_unknown_fix.md` §7 |
| 2 | Worker A, final | 5 new tests | **Ran 5 in 0.029s, OK** — postfix transcript `artifacts/R15/r15_postfix_transcript.txt` |
| 3 | Worker A, pre-fix | 5 new tests | **Ran 5, FAILED (failures=4)** — prefix transcript `artifacts/R15/r15_prefix_transcript.txt` |
| 4 | **D, full suite (this task)** | `cd relaypatch && python3 -m unittest discover -s tests` | **Ran 390 in 205.819s, OK (skipped=2)**, 0 `FAIL:` lines, 0 `ERROR:` lines. Exit 0. |
| 5 | **D, standalone (this task)** | `cd relaypatch && PYTHONPATH=tests python3 -m unittest test_recovery.ExecutionSafetyTests` | **Ran 111 in 197.462s, OK (skipped=1)**, 0 `FAIL:` lines. Exit 0. |
| 6 | **D, 5 new tests by name (this task)** | `PYTHONPATH=tests python3 -m unittest test_recovery.ExecutionSafetyTests.test_r15_…` (5 names) | **Ran 5 in 0.030s, OK** |

**Reading the table:** Worker D's full-suite count matches Worker A's
exactly (390), and the standalone count matches Worker A's exactly
too (111) — no R14-style discrepancy this round. The 111 is
loader-verified in this task: `unittest.TestLoader` count on
`ExecutionSafetyTests` = 111, split 58 other + 25 `test_r12_*` +
10 `test_r13_*` + 13 `test_r14_*` + 5 `test_r15_*` — i.e. R14's
106 + 5 new = 111, exactly as the full-suite arithmetic requires
(385 + 5 = 390). This acceptance claim rests on Worker D's own runs
(rows 4–6).

The two `{"status": "ERROR", ...}` JSON lines printed after the full
suite (`demo-full requires a new database path`,
`verification database does not exist`) are test-printed known
non-failure output — they also appear in R12's, R13's and R14's green runs
and do not affect the OK conclusion. The ResourceWarning lines for
unclosed files (6 unclosed-file warnings in each transcript, 12 lines
mentioning ResourceWarning) are pre-existing and do not fail any test.
No run was omitted: Worker D ran the full suite once and the standalone
once, and both passed on the first attempt. No leftover state after the runs: no
`/tmp/relaypatch-sandbox-*` directories, lease data home contains only the 0-byte `.lock` file.

### 5.2 Retained regressions — all present, all passing inside the green runs

ExecutionSafetyTests, counted by loader on the final tree: **111
total** (58 baseline incl. the R12 fix-up-round-2 residual-scan
regression + 25 R12 + 10 R13 + 13 R14 + 5 R15), of which **5 are
`test_r15_*`**, **13 are `test_r14_*`** and **10 are `test_r13_*`**
(grep counts on `test_recovery.py` agree: 5 / 13 / 10 / 25).
The 5 new R15 tests are listed in Worker A's evidence §4 (all
`test_r15_*`, R15-01); their pre/post transcripts are in
`artifacts/R15/` (§6).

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
  redone in R15).
- R12 25 (§R12-01–R12-04 in Worker A's R12 evidence file) + the
  fix-up-round-2 `test_residual_scan_tolerates_vanished_entry` —
  **including the updated**
  `test_r12_expired_lease_not_reused_when_proc_scan_fails`, which
  now asserts `RelayError` (blind /proc refuses the whole
  allocation) instead of a different identity. This is the R14-05
  contract change mandated by GPT's §四 item 5, not a weakened
  assertion: the safety property is preserved in a stronger form
  (the victim identity is never reused, because nothing is handed
  out at all), and the test fails on the R13 product and passes on
  R14/R15. See §6 item 5 of the R14 acceptance and Worker A's
  evidence §"One R12 test changed, and why".
- R13 10 (§R13-01–R13-05 in Worker A's R13 evidence file).
- R14 13 (§R14-01–R14-07 in Worker A's R14 evidence file).
- R15 5 (§R15-01 in Worker A's R15 evidence file §4, all driving
  the real `_acquire_one_id()`).

### 5.3 Validator (final tree, this task)

`python3 artifacts/W13/validate_report.py` → **20 PASS, 0 FAIL,
`ALL CHECKS PASSED`** (20/20, counted from `^PASS`/`^FAIL` lines).
Output saved as `artifacts/R15/r15_d_validator.txt` (SHA256
`c82480eead46e1d12d3a15ef6ed5e2dfe4be93d5aefad08f542fa96faf7eeb98`).

## 6. Verdict §三 acceptance — R15-01, against Worker A's evidence

From `artifacts/R14/gpt_r14_verdict.md` §三 (the R15 rework
requirement), with Worker A's evidence cited (Worker D re-verified
the transcripts' hashes and the fix file's hash on disk; the test
outcomes below are Worker A's, stated as such — Worker D's own
re-runs in §5.1 confirm the post-fix state at suite level, and the
5 new tests individually in §5.1 row 6):

1. Sandbox PID unknown-state fail-closed (the single R15 item). —
   满足 (Worker A evidence). The GPT repro, re-run on the R14
   product, matches the verdict verbatim (9 key lines,
   `IDENTITY_REUSED_WHILE_SANDBOX_PID_LIVENESS_UNKNOWN=True`,
   `lease_stale=True`, real `_acquire_one_id()` took UID 60000);
   on the fixed product both points reverse
   (`lease_stale=False`, real acquire raises `RelayError`,
   victim lease run_id stays `r15-victim`,
   `IDENTITY_REUSED…=False`). The 5 new tests: pre-fix 4 FAIL / 1
   ok (the 4th, `test_r15_caller_dead_no_holder_expired_not_reclaimed`,
   is the end-to-end GPT repro; the 5th,
   `test_r15_sandbox_pid_dead_expired_still_reclaimed`, is the
   must-keep reclaim behaviour and passes pre-fix as required),
   post-fix 5/5 OK. Mutation M1 (branch reverted to the R14 code,
   everything else unchanged) fails exactly the same 4 tests,
   proving the 5 tests are driven by this branch's fix, not by
   scaffolding. Transcripts re-verified on disk by Worker D:
   prefix `artifacts/R15/r15_prefix_transcript.txt` (5,916 B, SHA256
   `7dfeab0897282cc0cace23e695e6fe565a5d95b339803ee5b7baff0a3853bd8d`),
   postfix `artifacts/R15/r15_postfix_transcript.txt` (2,671 B, SHA256
   `7551135a81a99826e2822616ffd244732db1e7094f9c80cb74f099972e909650`);
   both match the task brief. Fix file
   `artifacts/R15/p1_r8_02_sandbox_pid_unknown_fix.md` (13,651 B,
   SHA256 `c2461c918a5516dfdc946959fc8f7d1f73dcd68294fee2e676d2d2e79926c80b`)
   also matches the brief.
2. Retain all previously passing tests, weaken no assertion (§四
   total requirement, carried). — 满足, full suite 390 passed
   (R14's 385 + new 5), standalone 111 passed (R14's 106 + new 5),
   0 `FAIL:` lines — Worker A's numbers, Worker D in §5.1
   independently re-ran and confirmed both counts exactly. No old
   assertion was changed in R15 (Worker A evidence §3: only the
   one branch, its comment, and the `_lease_is_stale` docstring note
   changed in `verifiers.py`).

## 7. Files produced / changed by this task

- **New:** `artifacts/R15/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (170,474 B, sha256 `e0fe7905d60b2512320e820d0b08a44949f1bde90ef264f460e110c436eb8194`,
  41 entries),
  `artifacts/R15/release_candidate/{install_matrix.json, negative_cases.json,
  config_check.json, savings_sweep.json, manifest.json}`,
  `artifacts/R15/release_acceptance.md` (this file),
  `artifacts/R15/{r15_accept.py, r15_negative_cases.py}` (adapted W14
  acceptance scripts, diff-verified),
  `artifacts/R15/{r15_d_full_suite.txt, r15_d_standalone.txt,
  r15_d_validator.txt, r15_d_accept_run1.txt}` (Worker D's own run
  transcripts).
- **Updated:** `relaypatch/validation/package-check.json` (new wheel hash/size;
  `wheel.file` points at the R15 candidate path; limitation reworded to R15 as in §0,
  with the adapter re-check marked DONE; SHA256
  `5c09c374843687d0d4444414426348801847bddc5495e483362068317dae0bff`,
  1,492 B).
- **Untouched (verified by hash before and after):** root `MANIFEST.sha256`
  (`d0367615…`), all twelve old wheels (`a0c54013…` ×2, 103,662 B; `6e1f579a…`,
  124,292 B; `f6cb106a…`, 125,927 B; `2887c253…`, 127,932 B; `6e865d4d…`,
  133,312 B; `d33cf1b0…`, 139,415 B; `51d5f394…`, 148,517 B; `ab753a97…`,
  160,100 B; `e582eb23…`, 167,140 B; `0cd64558…`, 168,941 B; `6aa1d012…`,
  170,146 B),
  `artifacts/W14/release_candidate/`, `artifacts/R5/release_candidate/`,
  `artifacts/R6/release_candidate/`, `artifacts/R7/release_candidate/`,
  `artifacts/R8/release_candidate/`, `artifacts/R9/release_candidate/`,
  `artifacts/R10/release_candidate/`, `artifacts/R11/release_candidate/`,
  `artifacts/R12/release_candidate/`, `artifacts/R13/release_candidate/`
  and `artifacts/R14/release_candidate/` in full,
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
  (`/tmp/r15-wheel-dist`, `/tmp/relaypatch-rc-venv-r15` and
  `/tmp/rc-work-r15` are this task's build/venv/work dirs; the
  adapted scripts live in `artifacts/R15/` instead of `/tmp`, see §0.)

## 8. Remaining limitations (honest record)

- **Wheel build hash is not unique.** Rebuilding the same tree does
  not guarantee byte-identical output (R12's lesson, carried, and
  re-demonstrated in R14: run 1 and run 2 built the same tree to the
  same size with different hashes): the candidate is defined by the
  hash of the wheel actually built and installed in this task
  (`e0fe7905…`), not by any rebuild. A future rebuild from the same
  tree would produce a different hash and would need its own
  acceptance run.
- **Python 3.11 and Windows still untested** (carried from
  R6/R7/R8/R9/R10/R11/R12/R13/R14): acceptance ran on Linux x86_64 + Python
  3.12.3 only; Python 3.11 and Windows are NOT_RUN, not guessed
  compatible.
- **live3 remains INCONCLUSIVE** (unchanged): cost completeness is a
  necessary condition for PASS and is not met (410 unknown-cost runs);
  this acceptance does not change that.
- **W11 overall still NOT CLOSED**: whether W11's full execution-safety
  properties are closed is for the R15 final review to decide;
  `release_decision.md` still says NOT CLOSED (R11 section, dated
  2026-11-29; the R13/R14 syncs are doc-sync sections only). This acceptance does not close it.
- **Step 13 not run**: the two-provider live probe is covered only by
  the P1-R5-02 exemption record, whose R15 adapter re-check is DONE
  (§3.2). No keys were read in this task. The exemption covers the
  adapter modules only; the R15 verifier code itself was not the
  code that ran in the W14 probe (same scope note as R6 §7.2).
- **R13-02 netns skip is one grade weaker than pidns** (carried from
  R13). The pidns NSpid-depth proof is a kernel-level fact; the netns
  side's skip of the same process rests on a product invariant (one
  unshare enters both namespaces at once, no path enters only one)
  plus a readability argument (a foreign process lacks our
  CAP_SYS_ADMIN and cannot setns into ours). If a future product path
  put a process into only the recorded netns, that process could be
  missed. Mitigation: the R13-02 tests cover pidns (as did GPT's
  reproduction); netns-only leases do not exist in the product, and
  a netns read failure still strictly returns unknown. (Worker A
  evidence §六.1 of R13, stated as-is.)
- **R14-05 availability cost: a blind /proc refuses the whole
  allocation.** One unreadable status entry makes the whole scan
  unknown, and `_id_usable` returns False for every candidate, so
  `_acquire_one_id()` raises `RelayError` instead of handing out a
  different identity. Any transient /proc read problem has the same
  effect: the run is refused, not degraded. This is the deliberate
  fail-closed trade-off GPT's R14-05 requires, and it replaces the
  R12/R13 behaviour (best-effort allocation of a different identity
  while the victim identity was protected by its lease file). The
  R13 limitation "best-effort scan unchanged" is therefore
  **superseded by R14-03**: `_live_ids_in_proc()` now delegates to
  the strict scan; there is no longer a separate best-effort scan
  for allocation to fall back on.
- **R14-02 availability cost: a bound lease whose caller is still
  alive never goes stale, even past expiry with no live holder.**
  Reclaim waits for the caller to die. In practice the caller
  releases the lease in its finally block; a caller that was killed
  is dead, so the caller-dead path applies. A caller process that
  lives on after orphaning a tree, without releasing, blocks that
  identity until it exits. (Worker A evidence §"Remaining
  limitations", stated as-is.)
- **R15-01 availability cost: liveness unknown means the lease stays
  LIVE.** When `/proc/<sandbox_pid>/stat` cannot be read, the lease
  is never reclaimed on this path — until the host restarts, /proc
  becomes readable again, or another fail-closed path handles the
  lease. A persistent `/proc/<pid>/stat` read failure locks that
  identity indefinitely. This is the deliberate fail-closed price of
  R15-01, consistent with the unknown-means-LIVE principle of
  R12/R13/R14. (Worker A evidence §8, stated as-is.)
- **R15 coverage gaps (Worker A evidence §8, stated as-is):**
  `/proc/<pid>/stat` content corruption (a non-OSError parse failure)
  also returns None and is therefore also treated as LIVE by this
  fix, but has no dedicated test; a lease whose `sandbox_pid` field
  is missing or not an int takes the pre-existing "no sandbox_pid"
  path and is unaffected by this branch.
- **Kill-asap 15-second bound is still a judgement value; OOM
  mechanism unproven** (R12 legacy, unchanged): the kill-asap
  loop is supporting evidence only; the deterministic proof is
  the pause-seam kill-point tests.
- **A single green run does not retire the R12 flake pattern.**
  R12's table shows the same tree passing the full suite sometimes
  and failing it other times under load; this round's two green
  runs (§5.1) are consistent with the flake being absent, not proof
  of it. The R12 failure modes (uid-skip `60001 != 60000`,
  residual-scan TOCTOU refusal on a vanishing run dir, victim
  dying early under memory pressure) remain known load-dependent
  behaviours of this VM; free memory during this task's runs was
  ~141–154 MB.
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
  `artifacts/R15/p1_r8_02_sandbox_pid_unknown_fix.md` §8, stated as-is,
  not softened):
  - The fix covers only the caller-dead, no-namespace old-format lease
    branch. The caller-alive branch is covered by R14-02 (a bound
    lease never reclaims while its caller lives); namespaced branches
    are covered by the `_sandbox_tree_alive` None → LIVE rule;
    `_pid_alive_strict()` returning False (provably dead) is
    unchanged, and test (5) proves normal reclaim is retained.
  - Tested on Python 3.12.3 on this VM only. The R13 limits still
    stand: Python 3.11 and Windows untested, no per-run cgroup
    pids.max, live3 still inconclusive. The wheel rebuild, manifest
    sync and release decision are R15-08, a different worker's job
    (this acceptance is Worker D's part of it).
- **Worker B residual limitations** (from
  `artifacts/R11/p1_r8_02_lease_fix.md`, stated as-is; R11 lease
  work, carried into R15):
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
    path keeps a version of it — now with the R14-06 strict holder
    check on its stale path.)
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
