# RelayPatch R14 — Release Acceptance (Worker D, 2026-11-30)

Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no live probe, no ChatGPT, no browser
task, no API keys read, no GitHub upload, `~/MEMORY.md` untouched,
`tasks/progress.json` and `tasks/NEXT_ACTION.md` untouched,
`artifacts/R1/review_package.md` untouched (Worker E's),
`artifacts/W14/release_decision.md` untouched (Worker B already synced it
to the R13 verdict, SHA `0bcefb44…`),
`artifacts/R13` untouched, root `MANIFEST.sha256` untouched.
Acceptance run: 2026-11-30 ~17:43–18:00 UTC (full suite ~205.7 s,
standalone ~208.1 s, validator 20/20, W14 acceptance run 1 ~17:51–17:52
with one step failing on an adaptation bug of this task — recorded
honestly in §0, fixed, and re-run clean as run 2 ~17:52, finalisation
afterwards).

## Status (read first): W14 OFFLINE ACCEPTANCE PASSED 12/12, AND the full suite is green in Worker D's own runs

The R14 wheel passed the 12 offline W14 acceptance steps from a clean
venv (run 2, exit 0, `ALL RC CHECKS PASSED`, `all_passed: true` in
`install_matrix.json`), with core negative cases 10/10, the adapter
5/5 comparison, the unpack byte-identity checks, and the secrets
rescan with 0 true hits — all performed by Worker D in this task.
**The post-build full suite is also green in Worker D's hands (see
§5): `Ran 385 tests in 205.730s — OK (skipped=2)`, and the standalone
ExecutionSafetyTests run is green too: `Ran 106 tests in 208.057s —
OK (skipped=1)`.** Both counts match Worker A's claims for the full
suite exactly (385); the standalone count differs from Worker A's
stated "102 ok" by 4 — see §5.1, where the discrepancy is recorded
and resolved in favour of the loader-verified 106 (58 + 25 + 10 +
13), not hidden. Worker D re-ran both independently rather than
copying Worker A's numbers. Whether this candidate may be published
remains subject to the R14 final review (`FINAL_VERDICT: PASS`
required) — this acceptance alone is not a publication decision.

Context: R13 final review FAIL (`FINAL_VERDICT: FAIL`,
`artifacts/R13/gpt_r13_verdict.md`, 12,339 B, SHA-256
`7ae437a6…`). R13-01 partial, R13-02 accepted, R13-03 partial,
R13-04/05 incomplete coverage, R13-06 accepted; IPC and residual scan
carried CLOSED; the only open blocker was P1-R8-02, still OPEN on
the allocation path: GPT reproduced two fail-opens in the R13 wheel
with the real `_acquire_one_id()` (§一.2–.4 of the verdict). Worker A
fixed them in R14 (evidence
`artifacts/R14/p1_r8_02_allocation_failclosed_fix.md`, 19,471 B,
SHA-256 `a55f7d66…`): R14-01 old-format lease with `sandbox_pid`
counts as bound; R14-02 caller-alive + expired old lease considers
the legacy tree and the real holder; R14-03 `_uid_in_use()` /
`_gid_in_use()` allocation checks fail closed; R14-04 single-PID
status EACCES/EPERM/EIO refuses that identity in the real acquire;
R14-05 unlistable /proc refuses the whole allocation; R14-06 every
stale reclaim path gets a strict holder check; R14-07 end-to-end
regressions for caller-alive, expired R11 leases and live orphans.
`verifiers.py` SHA `e5bb00f4…`, 220,097 B;
`test_recovery.py` (Worker A) SHA `8869fab0…`, 378,794 B.
Worker A reports: full suite Ran 385 OK (skipped=2),
ExecutionSafetyTests "102 ok" (see §5.1 note), validator 20/20,
prefix transcript 13 new tests 11 FAIL / 2 pass, postfix transcript
13/13 OK, both GPT repros reversed, four mutation runs each failing
exactly the tests its reverted fix covers.
live3 formal conclusion remains **INCONCLUSIVE**, unchanged.

## 0. Method note: why the W14 script was not run verbatim — and the run-1 failure, recorded, not erased

`artifacts/W14/accept_release_candidate.py` run as-is would violate
the R14 iron rules: it rebuilds into `relaypatch/dist/` (overwriting
the old wheel file), copies the new wheel over
`artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
(same filename as the old wheel), and `run_rc_negative_cases.py`
overwrites `artifacts/W14/release_candidate/negative_cases.json`. So
the 12 offline steps were run through adapted copies in `/tmp`
(`/tmp/r14_accept.py`, `/tmp/r14_negative_cases.py`, adapted from the
W14 originals) whose changes vs. the W14 originals are path
redirections (verified by `diff -u`, only the hunks below):
`RC_DIR` → `artifacts/R14/release_candidate/`, venv →
`/tmp/relaypatch-rc-venv-r14`, workdir → `/tmp/rc-work-r14`, wheel
build `-w` → `/tmp/r14-wheel-dist` (same
`python3 -m pip wheel . --no-deps --no-build-isolation` command; the
new wheel is globbed from the build dir while `old_wheel_info` is
still captured from `relaypatch/dist/` before the build, and the
recorded `wheel.file` is the R14 candidate path), negative-cases
script → `/tmp/r14_negative_cases.py` with its output → the R14 dir,
`ROOT` set explicitly (the `/tmp` copies break the original
`parents[2]` calculation), and the experiment label → "R14
release-candidate acceptance". All step logic, assertions,
thresholds and the `openai==3.57.0` SDK install are unchanged. The
W14 originals were not edited (hashes re-checked after the run:
`accept_release_candidate.py` `1babf077a…`,
`run_rc_negative_cases.py` `58eeb7f0…`,
`run_rc_live_probe.py` `734e8794…` — identical to the pre-task
values and to R13's record).

One further change, required by this task (not a path redirection):
the no-live branch of step 13 now records the P1-R5-02 exemption
instead of "--live not passed" — `live: {"ran": false, "exempted":
true, "reason": "live probe exempted per P1-R5-02: adapter modules
byte-identical to W14 probe-passed wheel; re-checked R14 vs R13
wheel; see artifacts/R6/live_probe_exemption.md", "evidence":
"artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate":
0.0001198}`. The "re-checked R14 vs R13 wheel" phrase in that
record is **true when written**: the adapter re-check (§3.2) was
performed by Worker D in this same task before this file was
finalised. The step was **not** run and is **not** recorded as PASS;
it is recorded as exempted, with evidence.

One environment note (not a product failure): the `openai==3.57.0`
SDK install in step 3 returned rc=0; no model call and no live call
was made.

The `package-check.json` limitation about the live probe is written
in the R14 wording (no live probe ran in R14; exemption per
P1-R5-02, with the adapter re-check explicitly marked DONE in this
task) instead of the inherited "beyond the two-provider live probe"
phrasing, which is false for R14 — same correction R6/R7/R8/R9/R10/
R11/R12/R13 made for their rounds. The limitation was edited after
the acceptance script ran (the script itself writes the generic
wording); the wheel hash/size in that file are the script's own
values, untouched by the edit.

### Run 1 failed — an adaptation bug in this task, fixed and re-run (not a product failure)

Acceptance run 1 (2026-11-30 ~17:51–17:52 UTC) ended 11/12:
`core_negative_cases` FAIL rc=1, and no `negative_cases.json` was
written. The cause was Worker D's own adaptation bug, not the
product: the `/tmp` copy of `run_rc_negative_cases.py` still
executed `ROOT = Path(__file__).resolve().parents[2]`, which raises
`IndexError` for a file directly under `/tmp` (only two parents) —
the `OUT` line had been redirected but the `ROOT` line had not.
The script died before any case ran, so no case result was lost or
hidden; the wheel run 1 built (`f95c708a…` first 16 hex chars,
170,146 B — full hash not retained, the run-1 `install_matrix.json`
was overwritten by run 2) was never a candidate. Worker D fixed
the one line in the `/tmp` copy (`ROOT` set explicitly, same as the
accept script), re-verified the diff (still only path redirections),
and re-ran the whole acceptance script as run 2. Run 2 passed
12/12 (see §3). The run-1 wheel hash prefix is recorded in
`manifest.json` as `sha256_prefix` with the retention note, not as
a full hash — no hash value was invented. The R13 lesson applies
in reverse here: a failed run is recorded with its cause, not
discarded silently.

Process note: during this task no exec result carried an
execution-risk check notice that blocked anything; every command
returned exit 0 with real output except the run-1 negative-cases
step above, whose cause is documented in this section.

## 1. Freeze — current (R14 final) source tree

No git repository exists under the handoff root (`git status` → "not
a git repository"), so the freeze is a file list + SHA256, measured
on disk in this task (all values below were recomputed from disk,
not copied from the task brief):

| File | SHA256 | Size |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `e5bb00f4bcd34f70a055a8bd06302a44037067953cde6c0ae17ad45b0c0ed618` | 220,097 B |
| `relaypatch/tests/test_recovery.py` | `8869fab060f6e5430d3a62aba31dcda67ff00e70772de8e582ca084cc3159149` | 378,794 B |
| `relaypatch/relaypatch/report.py` | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | 56,763 B |
| `artifacts/W13/report.json` | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | 36,310 B |
| `relaypatch/examples/report.html` | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | 29,271 B |
| `artifacts/W12/live3.md` | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | 36,528 B |
| `artifacts/W13/validate_report.py` | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` | 25,615 B |
| `artifacts/W13/report_validation.json` | `3e61b3cc2d015d7677ee31745bfd51ea8dc8846bf43a59bcee9dd3fc82e5e7fe` | 3,141 B |
| `artifacts/W14/release_decision.md` | `0bcefb44d14fd45b9939477d9c5da337c99eaafc7abe9d589ee406d13d5dacad` | 51,238 B |
| `artifacts/R1/review_package.md` | `ea20cf0d47af96e1725ba01a9fb0a40ab8c9477a26a3022da229fddd7945a0cc` | 190,679 B |
| `MANIFEST.sha256` (root freeze snapshot) | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | 9,604 B |

Notes on the freeze values:

- `live3.md` is `019b3ea6…` — the current hash, **not** the R5 value
  `563a37a6…`. It was measured on disk in this task.
- `review_package.md` is `ea20cf0d…` (190,679 B) — the current disk
  hash, **not** the R13 expired value `4fd76bad…` (167,492 B). The
  R13 verdict §五 non-blocking item 1 flagged exactly this staleness
  in the R13 manifest. Worker E has not yet appended the R14
  section; `manifest.json` therefore records `ea20cf0d…` as the
  **pending** value with an explicit note ("pending Worker E 的 R14
  一节追加，验收 worker 将在同步完成后直接改写为最终值"), per
  this round's authorisation. This file does not write the expired
  value anywhere.
- `release_decision.md` is `0bcefb44…` — the current disk hash
  (Worker B's R14-08(b) sync, including the R13 verdict FAIL record
  at the top; unchanged by this task).
- `verifiers.py` is `e5bb00f4…` and `test_recovery.py` is
  `8869fab0…` — the R14 final hashes from Worker A's evidence file,
  re-verified by Worker D on disk before and after the build
  (identical both times).
- Root `MANIFEST.sha256` was **not modified** (hash above, unchanged
  before and after this task).

Freeze checks performed on disk:

- `verifiers.py` contains the R14 mechanisms: `_live_ids_in_proc`
  now delegates to `_live_ids_in_proc_strict` (single scan, single
  contract; `def _live_ids_in_proc` at :2623), `_uid_in_use` /
  `_gid_in_use` returning `bool | None`, `_id_usable` treating
  `None` as unusable, `_lease_identity_holder_dead` and the
  `has_sandbox_pid` split in `_lease_is_stale` (:3462); plus the
  carried R13 mechanisms: `_nspid_depth()`, `_proc_ns_member()`,
  the strict scan's fail-closed except block; plus the carried R12
  mechanisms: `PR_SET_NO_NEW_PRIVS` (9 occurrences in the packaged
  wheel, §3.3), both unshare candidates with `"-i"`,
  `PR_SET_PDEATHSIG` (11 occurrences in the packaged wheel),
  `_SANDBOX_LEASE_RENEW_INTERVAL_SECONDS = 60`,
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

## 2. Wheels — old (not candidates) vs. new (R14 candidate)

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
| **New — R14 candidate** | `artifacts/R14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6aa1d0128cb99dca179f350385bf1c6f7accbc1eac85212047ea9d093e0ebb72` | 170,146 B |

Old-wheel disposition: **not deleted, not overwritten, not renamed,
not masked.** All eleven old copies remain byte-identical (same SHA256
before and after this task; the post-finalisation re-listing matches
the pre-build measurement). The R13 wheel is now labelled SUPERSEDED
(its packaged `verifiers.py` still uses the best-effort allocation
scan and the caller-alive branch that treats an R11 lease with
`sandbox_pid` as never bound — the two GPT-reproduced fail-opens);
the W14 copies remain the probe-passed wheels referenced by the
P1-R5-02 exemption linkage. The `artifacts/W14/release_candidate/`,
`artifacts/R5/` … `artifacts/R13/release_candidate/` directories are
untouched. (The R12 pre-fix-up build `ebf9c958…`, 165,971 B, no
longer exists as a file — it was overwritten by R12's own
fix-up-round-2 rebuild; its hash/size are carried in `manifest.json`
from R12's record. The R14 run-1 build is recorded the same way in
`manifest.json` as a `sha256_prefix` only — see §0.)

New wheel build: `cd relaypatch && python3 -m pip wheel . --no-deps
--no-build-isolation -w /tmp/r14-wheel-dist` (setuptools 68.1.2, wheel
0.42.0, Python 3.12.3), built 2026-11-30 ~17:52 UTC (run 2).
**The candidate is the wheel the acceptance run actually built and
installed: `6aa1d012…`, 170,146 B, 41 entries** (entry count
confirmed by unpack re-check in this task, §3.3). No rebuild was
performed after the acceptance run: the tree did not change between
the build and finalisation (freeze hashes re-verified after
finalisation, identical). Note on build reproducibility (carried from
R12/R13): wheel builds from the same tree are not byte-identical
across builds — run 1 and run 2 of this task produced the same size
(170,146 B) with different hashes (`f95c708a…` prefix vs.
`6aa1d012…`), so the candidate is defined by this hash, not by
"rebuild and compare".

New candidate manifest: `artifacts/R14/release_candidate/manifest.json`
(new wheel + old wheels + freeze hashes + acceptance pointer; SHA256
`0d3485804885e28c907921c6e9ad5ac5c830afdea4fb140b7a2fa8adc6eaed43`,
6,282 B).

## 3. W14 acceptance — 12 offline steps re-run from the installed wheel (+ step 13 exempted, re-check DONE)

Clean venv: `/tmp/relaypatch-rc-venv-r14`, Python 3.12.3; wheel installed with
`pip install --no-index`; `openai==3.57.0` installed per the W14 script
(rc=0; no model call, no live call was made). Workdir `/tmp/rc-work-r14`
(outside the source tree, `PYTHONPATH` stripped). Command:
`python3 /tmp/r14_accept.py` (no `--live`), run 2 exit 0,
`ALL RC CHECKS PASSED`. Full step output is in
`artifacts/R14/release_candidate/install_matrix.json`
(`all_passed: true`; SHA256
`3dbb8d1ceb4d84379175cab9baee22b0677284445b8e041acceaa56a049ee10f`,
2,718 B).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w /tmp/r14-wheel-dist` → `relaypatch-0.0.1-py3-none-any.whl`, 170,146 B, sha256 `6aa1d0128cb99dca`; copied to `artifacts/R14/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv `/tmp/relaypatch-rc-venv-r14`, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R14 copy) rc=0 — **10/10** (see §3.1). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: schema version, live budget $0, max single $0, gpu 0, publish/send/telemetry false, decimal budgets — failed: [] (`config_check.json`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`). |
| 13 | `live_two_provider_end_to_end` | **EXEMPTED — NOT RUN (re-check DONE)** | No `--live` passed and no live call was made. Per P1-R5-02 (`artifacts/R6/live_probe_exemption.md`) the step is recorded as exempted in `install_matrix.json` with evidence and `probe_cost_usd_list_estimate` 0.0001198. The adapter 5/5 re-check that supports the exemption for the R14 wheel **was performed in this task (§3.2)**. This is an exemption record, **not** a passed live probe. No keys were read. |

**Acceptance conclusion: 12/12 offline steps passed (run 2); step 13 exempted
(not run) with its supporting adapter re-check DONE. This is NOT 13/13,
and it is not a publication decision.** Run 1's 11/12 (one step
failing on this task's own adaptation bug) is recorded in §0, not
erased; the 12/12 claim rests on run 2 only. The post-build full
suite is reported separately in §5, where it is green in Worker D's
runs this round — that does not change the 12/12 step results above,
and the 12/12 does not by itself claim a green suite; §5 is the
suite claim.

### 3.1 Core negative cases — 10/10

From `artifacts/R14/release_candidate/negative_cases.json`
(`all_passed: true`, SHA256
`e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1` —
byte-identical to the R11/R12/R13 file, same cases and same results):
`validate_request_missing_model`,
`adapter_config_unknown_provider`, `map_error_401_authentication_no_retry`
(401 → `authentication_error`, no retry), `map_error_429_rate_limited_retry`
(429 → `rate_limited`, retry allowed), `stale_delta_rejected`,
`duplicate_offer_ack_idempotent` (state `OFFERED`), `complete_wrong_answer_fails_closed`
(`passed=False`), `stale_receiver_epoch_rejected`,
`unknown_revision_stays_unknown`, `invoke_native_unsupported`.

### 3.2 Adapter re-check (R14 vs R13) — DONE, 5/5 identical

Unpacked the R14 wheel read-only and the R13 wheel read-only in a
single exec session (both wheels unpacked fresh, then compared —
the R12 incident note applies: `/tmp` is not shared across exec
sessions on this VM, so a cross-session comparison would compare
missing directories; this check was done in one session):

| File (`relaypatch/adapters/…`) | SHA256 — R14 wheel | SHA256 — R13 wheel | Identical |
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
task), so the R14 adapters are byte-identical to the W14
probe-passed wheel directly as well as to R13. The P1-R5-02
exemption chain remains valid. `manifest.json`
(`live_probe.adapter_recheck`) and `package-check.json` (limitation
wording) record this measured result. No adapter file changed since
R11 (R12, R13 and R14 changed only `verifiers.py` in shipped code).

### 3.3 Unpack check — DONE, all byte-identical

Unpacked the R14 wheel read-only (41 entries, confirmed): packaged
`report.html` SHA256 `1fd5393f…` = disk, INCONCLUSIVE (5
occurrences), no `verdict PASS` (0 occurrences); packaged
`verifiers.py` SHA256 `e5bb00f4…` = disk (the R14 final hash),
contains `PR_SET_NO_NEW_PRIVS` (9×), both unshare candidates with
`"-i"`, `PR_SET_PDEATHSIG` (11×), `_live_ids_in_proc` delegating to
the strict scan, `RELAYPATCH_CALLER_PID` 0 hits,
`whole-tree` / `whole_tree` / `完整终止` 0 hits and `whole tree` 3
hits (see §1 — the three are R12-03 design comments);
`test_recovery.py` is **not** shipped in the wheel (as in all prior
rounds); packaged `report.py` SHA256 `9463bdd5…` = disk, contains
`CORRECTED_VERDICT_REASON` (3×) and `CORRECTED_STRICT_READING_NOTE`
(3×). Full-wheel R14-vs-R13 entry diff: only
`relaypatch-0.0.1.dist-info/RECORD` and
`relaypatch/verification/verifiers.py` differ; 39 entries identical,
no entries added or removed — exactly as expected, since R14 changed
only `verifiers.py` in shipped code.

### 3.4 Secrets rescan — DONE, 0 true hits

Strict patterns on the unpacked wheel **and** on the R14 candidate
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
`56ace795…` matches disk, R13 and the W14 probe-passed value, so
the line is identical by hash transitivity; the token value itself
is not quoted here). Same 12-count composition as R9/R10/R11/R12/
R13. No live-probe evidence exists in the R14 candidate dir (no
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
R14 changes nothing about /tmp, /dev/shm, or /var/tmp handling; the
R11 canonical stands unchanged, including the dated notes that the
IPC sentence now reads "fixed by Worker A, pending R14 final review
裁定" (was "pending the R13 final review" in R13) and the tempdir
lease-directory row is superseded by the lease directory move to
`~/.local/share/relaypatch/sandbox-leases-<uid>`. This unification
changes wording only; it does not close P1-R8-02, does not change the
R13 `FINAL_VERDICT: FAIL`, and does not change GitHub public upload
NOT APPROVED.

## 5. Regression check — full suite and standalone, both green in Worker D's runs

### 5.1 Worker D's runs on the R14 final tree

| # | When / by whom | Command | Result |
|---|---|---|---|
| 1 | Worker A, final | full suite | **Ran 385 in 207.561s, OK (skipped=2)** — transcript `artifacts/R14/r14_postfix_transcript.txt` |
| 2 | Worker A, final | 13 new tests | **Ran 13 in 3.952s, OK** — same transcript |
| 3 | Worker A, pre-fix | 13 new tests | **Ran 13, FAILED (failures=11)** — transcript `artifacts/R14/r14_prefix_transcript.txt` |
| 4 | **D, full suite (this task)** | `cd relaypatch && python3 -m unittest discover -s tests` | **Ran 385 in 205.730s, OK (skipped=2)**, 0 `FAIL:` lines, 0 `ERROR:` lines. Exit 0. |
| 5 | **D, standalone (this task)** | `cd relaypatch && PYTHONPATH=tests python3 -m unittest test_recovery.ExecutionSafetyTests` | **Ran 106 in 208.057s, OK (skipped=1)**, 0 `FAIL:` lines. Exit 0. |

**Reading the table:** Worker D's full-suite count matches Worker A's
exactly (385). The standalone count does **not** match Worker A's
stated "102 ok" — Worker D measured **106**, and the 106 is
loader-verified three ways in this task: (a) the standalone run
itself (`Ran 106 … OK (skipped=1)`); (b) `unittest.TestLoader`
count on `ExecutionSafetyTests` = 106; (c) a regex count of `def
test_*` in the class body = 106 unique methods, split 58 other +
25 `test_r12_*` + 10 `test_r13_*` + 13 `test_r14_*` — i.e. R13's
93 + 13 new = 106, exactly as the full-suite arithmetic requires
(372 + 13 = 385). Worker A's "102" therefore looks like a miscount
in the postfix transcript's summary line, not four missing tests:
no test is absent from the class, and the full-suite total
independently confirms all 13 new tests ran. This acceptance claim
rests on Worker D's own runs (rows 4–5), and the discrepancy is
recorded here rather than smoothed over. The R14 final review
should weigh Worker A's summary against the loader count, not
against a missing-test hypothesis for which there is no evidence.

The two `{"status": "ERROR", ...}` JSON lines printed after the full
suite (`demo-full requires a new database path`,
`verification database does not exist`) are test-printed known
non-failure output — they also appear in R12's and R13's green runs
and do not affect the OK conclusion. The ResourceWarning lines for
unclosed files (3 in the full suite, same as Worker A's postfix
note) are pre-existing and do not fail any test. No run was omitted:
Worker D ran the full suite once and the standalone once, and both
passed on the first attempt. No leftover state after the runs: no
`/tmp/relaypatch-sandbox-*` directories, 0 processes with uid 60000,
lease data home contains only the 0-byte `.lock` file.

### 5.2 Retained regressions — all present, all passing inside the green runs

ExecutionSafetyTests, counted by loader on the final tree: **106
total** (58 baseline incl. the R12 fix-up-round-2 residual-scan
regression + 25 R12 + 10 R13 + 13 R14), of which **13 are
`test_r14_*`** and **10 are `test_r13_*`** (grep counts on
`test_recovery.py` agree: 13 / 10 / 25).
The 13 new R14 tests are listed in Worker A's evidence §"New tests
(R14-07)" (all `test_r14_*`, R14-01–R14-07); their pre/post
transcripts are in `artifacts/R14/` (§6).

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
  redone in R14).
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
  R14. See §6 item 5 and Worker A's evidence §"One R12 test
  changed, and why".
- R13 10 (§R13-01–R13-05 in Worker A's R13 evidence file).
- R14 13 (§R14-01–R14-07 in Worker A's R14 evidence file).

### 5.3 Validator (final tree, this task)

`python3 artifacts/W13/validate_report.py` → **20 PASS, 0 FAIL,
`ALL CHECKS PASSED`** (20/20, counted from `^PASS`/`^FAIL` lines).

## 6. Verdict §四 acceptance — 6 items, each against Worker A's evidence

From `artifacts/R13/gpt_r13_verdict.md` §四 (the R14 rework
requirements), with Worker A's evidence cited per item (Worker D
re-verified the transcripts' hashes and the fix file's hash on disk;
the test outcomes below are Worker A's, stated as such — Worker D's
own re-runs in §5.1 confirm the post-fix state at suite level, not
each item in isolation):

1. R11 格式租约，caller 存活，bootstrap 已死，租约过期，UID holder
   存活：不能回收。——满足（Worker A 证据）。
   `test_r14_r11_lease_caller_alive_expired_live_holder_not_stale`
   修前失败、修后通过；另有
   `test_r14_r11_lease_caller_alive_expired_no_holder_stays_live`
   （R14-02 的 sharp end：无 holder 也 stays live，因为无 namespace
   的树永远无法被证明死亡）修前失败、修后通过（证据 §"New tests"、
   §"R14-01 and R14-02"；并见 §8 的可用性代价）。
2. R11 格式租约，caller 死亡，bootstrap 已死，UID holder 存活：
   不能回收。——满足（Worker A 证据）。
   `test_r14_r11_lease_caller_dead_expired_live_holder_not_stale`
   是 pin：修前已通过、修后仍通过（R13 的 strict holder check 已
   挡住它）；修复不得破坏它（证据 §"New tests" 表格）。
3. 新身份尚无租约，但已有 UID 60000 holder，其 status 读取
   EACCES：不能分配 UID 60000。——满足（Worker A 证据）。
   3 个 UID 测试（EACCES / EPERM / EIO）修前失败、修后通过；
   真实 `_acquire_one_id()` 抛 `RelayError`，不发任何身份
   （证据 §"New tests"、§"R14-04"）。
4. GID 60000 同样测试。——满足（Worker A 证据）。
   3 个 GID 测试（EACCES / EPERM / EIO）修前失败、修后通过
   （证据 §"New tests"、§"R14-04")。
5. /proc 列表读取失败：必须拒绝不安全的分配。——满足（Worker A
   证据）。`test_r14_acquire_proc_listdir_failure_refuses_allocation`
   修前失败、修后通过；`_acquire_one_id()` 抛 `RelayError`。
   同一合同改动了 R12 旧测试
   `test_r12_expired_lease_not_reused_when_proc_scan_fails` 的期望
   （断言 `RelayError` 而非不同身份）——这是 R14-05 的直接要求，
   不是削弱（见 §5.2 与 Worker A 证据 §"One R12 test changed"）。
6. 所有上述场景均须验证真实 `_acquire_one_id()`，不能仅测试
   `_uid_in_use()` 或 `_lease_is_stale()`。——满足（Worker A
   证据）。13 项新测试全部驱动真实 `_acquire_one_id()` 并断言
   `RelayError` / 不发 60000 租约；直接租约与扫描判定只作为修前
   区分器并列（证据 §"New tests" 设计说明）。
7. 修复前必须复现、修复后必须反转（§四总要求）。——满足（Worker A
   证据）。修前笔录 `artifacts/R14/r14_prefix_transcript.txt`
   （13,683 B，SHA256
   `3c68f9a8f7752e9529bb0c4e87e48c26bacb7b8be9d94c43bfb3c67e603add3d`）：
   两处 GPT 复现均在 R13 产品上重跑成功
   （`IDENTITY_REUSED_WHILE_LIVE_UID_HOLDER_EXISTS=True`，
   `lease_stale=True`），13 项新测试 11 FAIL / 2 pass（2 个 pin）；
   修后笔录 `artifacts/R14/r14_postfix_transcript.txt`（4,800 B，
   SHA256
   `1c30091a7ce813bba4350706160250bf1faa3f524fb2edc56249a54518601c08`）：
   两处复现均反转（`IDENTITY_REUSED…=False`，
   `second_acquire_result=RelayError`；`lease_stale=False`），13/13
   OK。两份笔录的哈希由 Worker D 在磁盘上重核，与任务简报一致。
   另有四份变异检查（Worker A 证据 §"Mutation tests"）：变异 A
   1 失败、变异 B 7 失败（含更新后的 R12 proc-fail 测试）、变异 C
   1 失败、变异 D 1 失败——每处修复各自独立承载、互不掩盖。
8. 保留 R13 已通过的全部测试，不削弱原有断言（§四总要求）。
   ——满足，全量套件 385 通过（R13 的 372 + 新增 13），standalone
   ExecutionSafetyTests 106 通过（R13 的 93 + 新增 13），0 个
   `FAIL:` 行 — Worker A 的数字，Worker D 在 §5.1 中独立重跑核对
   一致（全量 385 一致；standalone 见 §5.1 的 102-vs-106 注记）。
   唯一改动的旧断言是 §5.2 所述的 R12 proc-fail 测试，其改动由
   R14-05 本身强制，且安全性质以更强形式保留。

## 7. Files produced / changed by this task

- **New:** `artifacts/R14/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (170,146 B, sha256 `6aa1d0128cb99dca179f350385bf1c6f7accbc1eac85212047ea9d093e0ebb72`,
  41 entries),
  `artifacts/R14/release_candidate/{install_matrix.json, negative_cases.json,
  config_check.json, savings_sweep.json, manifest.json}`,
  `artifacts/R14/release_acceptance.md` (this file).
- **Updated:** `relaypatch/validation/package-check.json` (new wheel hash/size;
  `wheel.file` points at the R14 candidate path; limitation reworded to R14 as in §0,
  with the adapter re-check marked DONE; SHA256
  `ac018a55e0452c3e609a0fb3e5321603a48ee184e8963d24d26c4e2051d4cd10`,
  1,492 B).
- **Untouched (verified by hash before and after):** root `MANIFEST.sha256`
  (`d0367615…`), all eleven old wheels (`a0c54013…` ×2, 103,662 B; `6e1f579a…`,
  124,292 B; `f6cb106a…`, 125,927 B; `2887c253…`, 127,932 B; `6e865d4d…`,
  133,312 B; `d33cf1b0…`, 139,415 B; `51d5f394…`, 148,517 B; `ab753a97…`,
  160,100 B; `e582eb23…`, 167,140 B; `0cd64558…`, 168,941 B),
  `artifacts/W14/release_candidate/`, `artifacts/R5/release_candidate/`,
  `artifacts/R6/release_candidate/`, `artifacts/R7/release_candidate/`,
  `artifacts/R8/release_candidate/`, `artifacts/R9/release_candidate/`,
  `artifacts/R10/release_candidate/`, `artifacts/R11/release_candidate/`,
  `artifacts/R12/release_candidate/` and `artifacts/R13/release_candidate/`
  in full,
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
  (`/tmp/r14_accept.py` and `/tmp/r14_negative_cases.py` are this
  task's adapted copies in `/tmp`; the run-1 copy's `ROOT` bug and
  its fix are recorded in §0. The run-1 wheel was overwritten in
  place by the run-2 rebuild; its hash prefix is recorded in
  `manifest.json`, not as a full hash.)

## 8. Remaining limitations (honest record)

- **Wheel build hash is not unique.** Rebuilding the same tree does
  not guarantee byte-identical output (R12's lesson, carried, and
  re-demonstrated this round: run 1 and run 2 built the same tree
  to the same size with different hashes): the candidate is defined
  by the hash of the wheel actually built and installed in this task
  (`6aa1d012…`), not by any rebuild. A future rebuild from the same
  tree would produce a different hash and would need its own
  acceptance run.
- **Python 3.11 and Windows still untested** (carried from
  R6/R7/R8/R9/R10/R11/R12/R13): acceptance ran on Linux x86_64 + Python
  3.12.3 only; Python 3.11 and Windows are NOT_RUN, not guessed
  compatible.
- **live3 remains INCONCLUSIVE** (unchanged): cost completeness is a
  necessary condition for PASS and is not met (410 unknown-cost runs);
  this acceptance does not change that.
- **W11 overall still NOT CLOSED**: whether W11's full execution-safety
  properties are closed is for the R14 final review to decide;
  `release_decision.md` still says NOT CLOSED (R11 section, dated
  2026-11-29; the R13 sync is a doc-sync section only, and the R14
  sync the same). This acceptance does not close it.
- **Step 13 not run**: the two-provider live probe is covered only by
  the P1-R5-02 exemption record, whose R14 adapter re-check is DONE
  (§3.2). No keys were read in this task. The exemption covers the
  adapter modules only; the R14 verifier code itself was not the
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
  ~123–195 MB.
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
  `artifacts/R14/p1_r8_02_allocation_failclosed_fix.md` §"Remaining
  limitations", stated as-is, not softened):
  - The strict scan has one tolerated exception, unchanged from
    R12/R13: an entry that is provably gone (ENOENT and the path
    absent right now) is skipped. A process that exits between the
    listing and the read holds nothing.
  - `_uid_in_use` and `_gid_in_use` returning `None` is a new
    contract for their callers. Product callers were all checked.
    Any future caller must treat `None` as "may be in use", never
    as free.
  - The R14-06 holder checks add one strict /proc scan to two stale
    paths. The cost is the same order as the scans
    `_lease_is_stale` already does.
  - Tested on Python 3.12.3 on this VM only. The R13 limits still
    stand: Python 3.11 and Windows untested, no per-run cgroup
    pids.max, live3 still inconclusive. The wheel rebuild, manifest
    sync and release decision are R14-08, a different worker's job.
- **Worker B residual limitations** (from
  `artifacts/R11/p1_r8_02_lease_fix.md`, stated as-is; R11 lease
  work, carried into R14):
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
