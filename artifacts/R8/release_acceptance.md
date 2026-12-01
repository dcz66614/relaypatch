# RelayPatch R8 — Release Acceptance (Worker D, 2026-11-29)

Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no live probe, no ChatGPT, no browser
task, no API keys read, no GitHub upload, `~/MEMORY.md` untouched.
Acceptance run: 2026-11-29 ~12:33 UTC. Verdict of this acceptance: **ALL RC CHECKS PASSED**
(12 offline steps; live probe exempted, not run — see step 13).

Context: R7 final review FAIL (new conversation, round 1). R8 rework closed
the blocker before this task: P1-R7-01 via downgrade + in-sandbox NPROC
(`verifiers.py` SHA `b860cdb7…`, 83,864 B; command runs as inner uid 1000,
`_DOWNGRADE_UID: Any = 1000`, `_BOOTSTRAP_SOURCE` two-line map; full suite
Ran 298 OK; `ExecutionSafetyTests` 19/19 — evidence
`artifacts/R8/p1_r7_01_fix.md`). The R8 doc cleanup (Worker B,
`artifacts/R8/doc_cleanup_r8.md`) updated check-18 detail in
`validate_report.py` (`3dd5bd6e…`) and confirmed the `test_recovery.py:221`
whole-tree wording closed by Worker A. live3 formal conclusion remains
**INCONCLUSIVE**, unchanged.

## 0. Method note: why the W14 script was not run verbatim

`artifacts/W14/accept_release_candidate.py` run as-is would violate the R8
iron rules: it rebuilds into `relaypatch/dist/` (overwriting the old wheel
file), copies the new wheel over
`artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` (same
filename as the old wheel), and `run_rc_negative_cases.py` overwrites
`artifacts/W14/release_candidate/negative_cases.json`. So the 12 offline
steps were run through adapted copies in `/tmp` (`/tmp/r8_accept.py`,
`/tmp/r8_negative_cases.py`, adapted from the R7 copies `/tmp/r7_accept.py`,
`/tmp/r7_negative_cases.py`) whose changes vs. the W14 originals are path
redirections (verified by `diff`): `RC_DIR` →
`artifacts/R8/release_candidate/`, venv → `/tmp/relaypatch-rc-venv-r8`,
workdir → `/tmp/rc-work-r8`, wheel build `-w` → `/tmp/r8-wheel-dist` (same
`python3 -m pip wheel . --no-deps --no-build-isolation` command),
negative-cases output → the R8 dir, `wheel.file` → the R8 candidate path,
`ROOT` set explicitly (the `/tmp` copies break the original `parents[2]`
calculation), and the experiment label → "R8 release-candidate
acceptance". All step logic, assertions, thresholds and the `openai==3.57.0`
SDK install are unchanged. The W14 originals were not edited (hashes
re-checked after the run: `accept_release_candidate.py` `1babf077a…`,
`run_rc_negative_cases.py` `58eeb7f0…`).

Two further changes, required by this task (not path redirections): (i) the
no-live branch of step 13 now records the P1-R5-02 exemption instead of
"--live not passed" — `live: {"ran": false, "exempted": true, "reason":
"live probe exempted per P1-R5-02: adapter modules byte-identical to W14
probe-passed wheel; re-checked R8 vs R7 wheel; see
artifacts/R6/live_probe_exemption.md", "evidence":
"artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate":
0.0001198}`. The step was **not** run and is **not** recorded as PASS; it
is recorded as exempted, with evidence. (ii) The `package-check.json`
limitation about the live probe is written in the R8 wording (no live probe
ran in R8; exemption per P1-R5-02, re-checked R8 vs R7 wheel) instead of
the inherited "beyond the two-provider live probe" phrasing, which is false
for R8 — same correction R6/R7 made for their rounds.

One harness fix during adaptation (mine, not a product failure): the first
`sed` pass produced "re-checked R8 vs R8 wheel" (the "R7 vs R6" → "R8 vs
R7" replacement was then hit again by the global R7→R8 replacement); it was
corrected to "R8 vs R7" before the run, and the final `diff` vs. W14 was
re-checked to contain only the path redirections, the exemption wording,
and the experiment label.

## 1. Freeze — current (post-fix) source tree

No git repository exists under the handoff root (`git status` → "not a git
repository"), so the freeze is a file list + SHA256, measured on disk before
the build and re-measured after it (identical). Every value below was
recomputed from disk in this task, not copied from the task brief:

| File | SHA256 | Size |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `b860cdb7496823aac16b976776dc4151ed83ba59e87d64141112fd56f2452fb8` | 83,864 B |
| `relaypatch/tests/test_recovery.py` | `11e387c3d9e15850529bccd9005e9ea60b12bf18a12cb3bd38ce465992bc852b` | 75,117 B |
| `relaypatch/relaypatch/report.py` | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | 56,763 B |
| `artifacts/W13/report.json` | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | 36,310 B |
| `relaypatch/examples/report.html` | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | 29,271 B |
| `artifacts/W12/live3.md` | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | 36,528 B |
| `artifacts/W13/validate_report.py` | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` | 25,615 B |
| `artifacts/W13/report_validation.json` | `3e61b3cc2d015d7677ee31745bfd51ea8dc8846bf43a59bcee9dd3fc82e5e7fe` | 3,141 B |
| `artifacts/W14/release_decision.md` | `5cfd5898d46ef1633c8c38b77582d13aa409d4f98ede9525fc068be1f6ecf70d` | 27,571 B |
| `artifacts/R1/review_package.md` | `28ceb170b718fbae7bde908f76624d56df86c39bd8d4b791c4ba31c52149df8c` | 74,787 B |
| `MANIFEST.sha256` (root freeze snapshot) | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | 9,604 B |

Notes on the freeze values:

- `live3.md` is `019b3ea6…` — the current hash, **not** the R5 value
  `563a37a6…`. It was measured on disk in this task, before and after the
  build (identical).
- `review_package.md` is `28ceb170…` — the current disk hash (the R7
  section is included; unchanged by this task).
- `release_decision.md` is `5cfd5898…` — the current disk hash (R8 section
  added by Worker A; unchanged by this task).
- Root `MANIFEST.sha256` was **not modified** (hash above, unchanged before
  and after this task).

Freeze checks performed on disk:

- `verifiers.py` contains the R8 P1-R7-01 downgrade mechanism:
  `_DOWNGRADE_UID: Any = 1000` (line 728), `_BOOTSTRAP_SOURCE` (two-line
  uid/gid map, `RELAYPATCH_DOWNGRADE_UID`), in-launcher NPROC after the
  downgrade (`RELAYPATCH_RLIMIT_NPROC`), and **zero** whole-tree phrases
  (`whole-tree` / `whole tree` / `whole_tree` — 0 hits, case-insensitive,
  in both `verifiers.py` and `test_recovery.py`); the R7 items are
  retained (PID-1 supervisor launcher, degraded-tier refusal,
  `_file_cover_targets()` 20 targets, `_RLIMIT_CPU_SECONDS = 120`,
  `mount_cover`, `killpg`).
- `report.py` contains `CORRECTED_VERDICT_REASON` (3 occurrences) and
  wires it as `verdict.reason` in `build_report()`, plus
  `CORRECTED_STRICT_READING_NOTE`.
- `artifacts/W13/report.json`: `verdict.verdict == "INCONCLUSIVE"`,
  `verdict.reason` is the corrected fee composition (249 re-attempted jobs
  $0.0196632 + 51 single-call orphans $0.0029822, the two sum to $0.0226454);
  old phrase `first-attempt costs of re-attempted jobs 0.0226454` absent.
- `relaypatch/examples/report.html`: INCONCLUSIVE (5 occurrences), corrected
  reason present, no `verdict PASS` string (0 occurrences), old reason
  phrase absent.
- Validators: `python3 artifacts/W13/validate_report.py` → **20/20 PASS**
  (20 `^PASS` lines, `ALL CHECKS PASSED`; incl. check 18
  `negative_examples_and_w11_status` with the R8 PID-namespace cleanup
  detail, and check 20 `w11_status_consistent_with_evidence` — "P1-R6-01
  path (a) consistent; outcome: PID namespace kills all descendants on
  PID 1 exit; verified normal + timeout").

## 2. Wheels — old (not candidates) vs. new (sole R8 candidate)

| Wheel | Location | SHA256 | Size |
|---|---|---|---|
| **Old — NOT A CANDIDATE** | `relaypatch/dist/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — NOT A CANDIDATE** (identical copy) | `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — SUPERSEDED** | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7` | 124,292 B |
| **Old — SUPERSEDED** | `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `f6cb106ad092c75fb5f46455d73e5ff06e30353fd625fa2871c89a190fb376aa` | 125,927 B |
| **Old — SUPERSEDED** | `artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `2887c2531709b750370e068ee303e520922e23ba66a28683f515e2e721dad209` | 127,932 B |
| **New — R8 sole release candidate** | `artifacts/R8/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e865d4de275e6dc33e122cb5f82b2ebe275a81482bcda099a191c5439039b97` | 133,312 B |

Old-wheel disposition: **not deleted, not overwritten, not renamed, not
masked.** All five old copies remain byte-identical (same SHA256 before and
after this task). The R7 wheel is now labelled SUPERSEDED (its packaged
`verifiers.py` lacks the R8 downgrade mechanism); the W14 copies remain
the probe-passed wheels referenced by the P1-R5-02 exemption linkage. The
`artifacts/W14/release_candidate/`, `artifacts/R5/release_candidate/`,
`artifacts/R6/release_candidate/` and `artifacts/R7/release_candidate/`
directories are untouched.

New wheel build: `cd relaypatch && python3 -m pip wheel . --no-deps
--no-build-isolation -w /tmp/r8-wheel-dist` (setuptools 68.1.2, wheel 0.42.0,
Python 3.12.3). **The candidate is the wheel the acceptance run actually
built and installed: `6e865d4d…`, 133,312 B.**

New-wheel contents verified by unpacking (`zipfile`, 41 entries):

- Packaged `report.html` is **byte-identical** to the frozen disk file
  (SHA256 `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609`):
  verdict INCONCLUSIVE, corrected fee-composition reason present, no `verdict
  PASS` string, old reason phrase absent.
- Packaged `verifiers.py` is byte-identical to the frozen disk file
  (SHA256 `b860cdb7…`, 83,864 B): `_DOWNGRADE_UID: Any = 1000`,
  `_BOOTSTRAP_SOURCE`, `RELAYPATCH_DOWNGRADE_UID` / `RELAYPATCH_RLIMIT_NPROC`,
  PID-1 launcher, zero whole-tree phrases, degraded refusal, 20-target
  `_file_cover_targets`, `mount_cover`, `_RLIMIT_CPU_SECONDS = 120`,
  `killpg` all present.
- Packaged `report.py` is byte-identical to the frozen disk file
  (SHA256 `9463bdd5…`) and contains `CORRECTED_VERDICT_REASON`.
- Packaged adapter modules are byte-identical to the **R7 wheel's**
  adapters (5/5: `__init__.py`, `base.py`, `capabilities.py`,
  `openai_compatible.py`, `probe.py`) — re-checked here against the R7
  wheel (and therefore transitively identical to the R6 wheel and to the
  W14 probe-passed wheel), consistent with
  `artifacts/R6/live_probe_exemption.md` §2. See §3.2 for the per-file
  table.
- Full-wheel comparison R8 vs R7 (41 entries each, same name set): only
  **2 entries differ** — `relaypatch/verification/verifiers.py` (the R8
  downgrade fix) and `relaypatch-0.0.1.dist-info/RECORD` (mechanical:
  RECORD lists the changed file's hash). All other 39 entries, including
  `report.py`, `report.html`, and all 5 adapters, are byte-identical.
- Packaged data: 7 contracts + 3 examples (incl. `report.html`,
  `offline_demo.json`), as the acceptance step confirms from the installed wheel.
- No `report.json` is shipped in the wheel (same as W14/R5/R6/R7; only
  `report.html` is packaged via `examples/*.html`).

New candidate manifest: `artifacts/R8/release_candidate/manifest.json`
(new wheel + old wheels + freeze hashes + acceptance pointer). The
`install_matrix.json` in the same directory is the acceptance run's own record.

## 3. W14 acceptance — 12 offline steps re-run from the installed wheel (+ step 13 exempted)

Clean venv: `/tmp/relaypatch-rc-venv-r8`, Python 3.12.3; wheel installed with
`pip install --no-index`; `openai==3.57.0` installed per the W14 script
(from the pip cache; no model call, no live call). Workdir `/tmp/rc-work-r8`
(outside the source tree, `PYTHONPATH` stripped). Command:
`python3 /tmp/r8_accept.py` (no `--live`), exit 0, `ALL RC CHECKS PASSED`.
Full step output is in `artifacts/R8/release_candidate/install_matrix.json`
(`all_passed: true`).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w /tmp/r8-wheel-dist` → `relaypatch-0.0.1-py3-none-any.whl`, 133,312 B, sha256 `6e865d4de275e6dc…`; copied to `artifacts/R8/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv `/tmp/relaypatch-rc-venv-r8`, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R8 copy) rc=0 — **10/10** (see §3.1). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: schema version, live budget $0, max single $0, gpu 0, publish/send/telemetry false, decimal budgets — failed: [] (`config_check.json`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`). |
| 13 | `live_two_provider_end_to_end` | **EXEMPTED — NOT RUN** | No `--live` passed and no live call was made. Per P1-R5-02 (`artifacts/R6/live_probe_exemption.md`): adapter modules 5/5 byte-identical to the W14 wheel that passed the live probe ($0.0001198 list-price estimate, both providers passed) — re-checked here R8 vs R7 wheel, 5/5 identical (§3.2). `install_matrix.json` records `"live": {"ran": false, "exempted": true, "evidence": "artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate": 0.0001198}`. This is an exemption, **not** a passed live probe. No keys were read. |

**Acceptance conclusion, stated honestly: 12/12 offline steps passed; step
13 exempted (not run). This is NOT 13/13.**

### 3.1 Core negative cases — 10/10

From `artifacts/R8/release_candidate/negative_cases.json`
(`all_passed: true`): `validate_request_missing_model`,
`adapter_config_unknown_provider`, `map_error_401_authentication_no_retry`
(401 → `authentication_error`, no retry), `map_error_429_rate_limited_retry`
(429 → `rate_limited`, retry allowed), `stale_delta_rejected`,
`duplicate_offer_ack_idempotent` (state `OFFERED`), `complete_wrong_answer_fails_closed`
(`passed=False`), `stale_receiver_epoch_rejected`,
`unknown_revision_stays_unknown`, `invoke_native_unsupported`.

### 3.2 Adapter comparison — R8 wheel vs R7 wheel (5/5 identical)

Unpacked both wheels read-only (`/tmp/r8-wheel-scan`, `/tmp/r7-wheel-scan`)
and compared per-file SHA256. The R7 wheel's adapters were themselves
verified 5/5 identical to the R6 wheel in R7, and the R6 wheel's adapters
5/5 identical to the W14 probe-passed wheel in
`artifacts/R6/live_probe_exemption.md` §2, so the exemption chain is
transitive: R8 adapters = R7 adapters = R6 adapters = W14 adapters.

| File (`relaypatch/adapters/…`) | Size (R8 / R7) | SHA256 — R8 wheel | SHA256 — R7 wheel | Identical |
|---|---|---|---|---|
| `__init__.py` | 450 B / 450 B | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | YES |
| `base.py` | 7,868 B / 7,868 B | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | YES |
| `capabilities.py` | 4,922 B / 4,922 B | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | YES |
| `openai_compatible.py` | 7,596 B / 7,596 B | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | YES |
| `probe.py` | 9,561 B / 9,561 B | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | YES |

**Result: 5/5 adapter files byte-identical (same SHA256 and same size).
Zero differing adapter files. The P1-R5-02 exemption chain still holds for
the R8 wheel.**

## 4. Secrets rescan — final release product

Method: unpacked the new wheel to `/tmp/r8-wheel-scan` and grepped **all**
extracted files plus the whole `artifacts/R8/release_candidate/`
directory (including the wheel binary, also scanned directly with
`grep -a`), with strict patterns:

- `sk-[A-Za-z0-9_-]{20,}` (real-key shape), `sk-proj-…`, `AKIA[0-9A-Z]{16}`,
  `ghp_[A-Za-z0-9]{20,}`, `github_pat_[A-Za-z0-9_]{20,}`,
  `-----BEGIN … PRIVATE KEY-----`, `xox[baprs]-…`, `sk-ant-…`,
  `AIza…` — **0 hits** (strict grep exit 1 on all three surfaces: the
  extracted tree, the R8 candidate directory, and the wheel binary).
- Bare `sk-` substring: 12 occurrences in the unpacked wheel, each
  verified not a credential (none in the R8 candidate-dir JSONs):
  - `sk-condition` — inside the English word `task-condition`: 3× in
    packaged `report.html`, 3× in packaged `report.py` (two of them in
    the frozen reason strings). (R7's report grouped this as 4× in each
    of `report.html` and `report.py`; both packaged files are
    byte-identical between R7 and R8 — `report.html` SHA256 `1fd5393f…`,
    `report.py` SHA256 `9463bdd5…` in both — so the occurrences are the
    same and the difference is only R7's grouping/counting, not the
    files. Total bare `sk-` occurrences are 12 in both rounds.)
  - `sk-unit` — inside `task-unit` wording: 1× in packaged `report.html`,
    1× in packaged `report.py`.
  - `sk-budget` — inside `task-budget` wording: 1× in packaged
    `runtime.py`.
  - `sk-a…` (short, inside `task-…` JSON strings): 2× in packaged
    `contracts/test_vectors.json`.
  - `sk-` + 17 chars (20 chars total, below real-key shape; strict
    pattern negative) — 1× in `adapters/probe.py:129`, the `bad_adapter`
    fixture for the offline auth-error probe (a deliberately bad key
    expected to yield `authentication_error`, never sent anywhere).
    The token value itself is not reproduced here. (Same fixture as
    R6/R7; the packaged file is byte-identical to the disk file and to
    the W14 probe-passed wheel's `probe.py`.)
- The `api_key=` occurrences in the wheel (`adapters/probe.py:103, 120,
  129`) are placeholders / the bad-key fixture above, not real keys; no
  other `api_key=` occurrence exists in the wheel.
- **Result: 0 real secret hits — PASS.** No live-probe evidence exists in
  the R8 candidate dir (no live run), so the W14 failure mode (provider
  error text with a masked test key in evidence files) cannot recur here.

## 5. Failures and fixes during this task

- **No acceptance step failed.** All 12 offline steps passed on the first
  adapted run; no product code was changed (nothing in the forbidden list
  was touched).
- **Harness note (not a product failure):** as in R5/R6/R7, the `/tmp`
  copies needed `ROOT` set explicitly (the original `parents[2]`
  calculation breaks outside `artifacts/W14/`); this was applied before
  the first run, so no failed run occurred. The "R8 vs R8" wording slip
  from the `sed` adaptation (§0) was caught by diff and fixed before the
  run.
- **`package-check.json` limitation correction:** the acceptance script
  wrote the R8 limitation wording (no live probe ran in R8; exemption per
  P1-R5-02, re-checked R8 vs R7 wheel) instead of the inherited "beyond
  the two-provider live probe" phrasing, which is false for R8 — same
  correction R6/R7 made for their rounds. Hash, bytes, `wheel.file`
  (`artifacts/R8/release_candidate/relaypatch-0.0.1-py3-none-any.whl`) and
  the other limitations are exactly as the script wrote them.
- **First verification-script path note (mine, not a product failure):**
  the first `_DOWNGRADE_UID` grep used the pattern `_DOWNGRADE_UID = `
  and returned nothing; the actual declaration is
  `_DOWNGRADE_UID: Any = 1000` (line 728). Re-run with the correct
  pattern confirmed the mechanism marker. No conclusion was drawn from
  the failed grep.

## 6. Regression check

Full suite after acceptance: `cd relaypatch && python3 -m unittest discover
-s tests` → **Ran 298 tests in 20.363s, OK (skipped=1)**. Matches the R8
baseline (298 = 297 R7 + 1 R8 regression test); no regressions.
`ExecutionSafetyTests` 19/19 OK. Report validator 20/20 PASS (§1). The two
`{"status": "ERROR", ...}` JSON lines printed after the suite are from CLI
demo fixtures, not test failures (the suite reports OK).

## 7. Files produced / changed by this task

- **New:** `artifacts/R8/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (133,312 B, sha256 `6e865d4de275e6dc33e122cb5f82b2ebe275a81482bcda099a191c5439039b97`),
  `artifacts/R8/release_candidate/{install_matrix.json, negative_cases.json,
  config_check.json, savings_sweep.json, manifest.json}`,
  `artifacts/R8/release_acceptance.md` (this file).
- **Updated:** `relaypatch/validation/package-check.json` (new wheel hash/size;
  `wheel.file` points at the R8 candidate path; limitation reworded to R8 as in §5).
- **Untouched (verified by hash before and after):** root `MANIFEST.sha256`
  (`d0367615…`), all five old wheels (`a0c54013…` ×2, 103,662 B; `6e1f579a…`,
  124,292 B; `f6cb106a…`, 125,927 B; `2887c253…`, 127,932 B),
  `artifacts/W14/release_candidate/`, `artifacts/R5/release_candidate/`,
  `artifacts/R6/release_candidate/` and `artifacts/R7/release_candidate/`
  in full, `artifacts/W12/results/live3_run.json` (`2c47f9b3…`),
  `artifacts/W12/make_live3_results.py` (`77f48658…`),
  `verifiers.py`, `test_recovery.py`, `report.py`, `report.json`,
  `report.html`, `live3.md`, `release_decision.md`, `validate_report.py`,
  `report_validation.json`, `review_package.md`, `progress.json`
  (`3334f3d9…`), `NEXT_ACTION.md` (`bfad4da5…`), and the W14 acceptance
  scripts (`accept_release_candidate.py` `1babf077a…`,
  `run_rc_negative_cases.py` `58eeb7f0…`).

## 8. Remaining limitations (honest record)

- **Python 3.11 and Windows still untested** (carried from R6/R7):
  acceptance ran on Linux x86_64 + Python 3.12.3 only; Python 3.11 and
  Windows are NOT_RUN, not guessed compatible.
- **live3 remains INCONCLUSIVE** (unchanged): cost completeness is a
  necessary condition for PASS and is not met (410 unknown-cost runs);
  this acceptance does not change that.
- **W11 overall still NOT CLOSED**: P1-R7-01 is closed via the downgrade
  mechanism + regression test, but whether W11's full execution-safety
  properties are closed is for the R8 final review to decide;
  `release_decision.md` still says NOT CLOSED.
- **P1-R7-01 remaining limitations** (Worker A evidence
  `artifacts/R8/p1_r7_01_fix.md` §12, carried here in summary): verified
  on this VM's kuid-131072 host and by construction for GPT's kuid-0 host,
  not by a literal true-root run here; the command runs as a non-root uid
  and can only read world-readable files outside the worktree; worktree
  ownership is changed during the run (chown to the downgrade uid, restored
  best-effort afterwards); no per-run cgroup `pids.max` (unavailable on
  this host); nested network namespaces are no longer creatable by the
  command; /tmp outside the worktree is still visible if world-readable;
  PID-namespace guarantee is per run, not per host; the degraded tier still
  has no limits and is refused before execution.
- **Step 13 not run**: the two-provider live probe is covered only by the
  P1-R5-02 exemption (adapter byte-identity + W14 probe evidence,
  $0.0001198), not by a fresh probe. No keys were read in this task.
- Wheel builds are not guaranteed byte-identical across rebuilds; the
  candidate is the wheel actually installed and tested here (sha
  `6e865d4d…`), not any later rebuild hash.

## 9. Status

The R8 release candidate (`6e865d4d…`, 133,312 B) passed the full offline
W14 acceptance from a clean venv (12/12 offline steps + 10/10 negative
cases + 0-hit secrets scan), the 20/20 report validator, and the full
298-test suite with no regression. The live-probe step was **not** run
(offline scope; no authorization, no keys) — it is covered by the P1-R5-02
exemption (adapters 5/5 byte-identical to the R7 wheel, hence to the W14
probe-passed wheel, $0.0001198 list-price estimate), not by a fresh probe.
Whether this candidate may be published remains subject to the R8 final
review (`FINAL_VERDICT: PASS` required) — this acceptance alone is not a
publication decision.
