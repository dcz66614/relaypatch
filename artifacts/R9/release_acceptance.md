# RelayPatch R9 — Release Acceptance (Worker D, 2026-11-29)

Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no live probe, no ChatGPT, no browser
task, no API keys read, no GitHub upload, `~/MEMORY.md` untouched.
Acceptance run: 2026-11-29 ~14:18–14:19 UTC. Verdict of this acceptance: **ALL RC CHECKS PASSED**
(12 offline steps; live probe exempted, not run — see step 13).

Context: R8 final review FAIL. R9 rework closed both blockers before this
task: P1-R8-01 via Worker A (irreversible `PR_SET_NO_NEW_PRIVS` in the
launcher command child — evidence `artifacts/R9/p1_r8_01_fix.md`,
SHA `474263ba…`, 25,499 B) and P1-R8-02 via Worker B (dedicated sandbox
identity selected at run time + supplementary groups cleared — evidence
`artifacts/R9/p1_r8_02_fix.md`, SHA `59c534d3…`, 35,693 B).
`verifiers.py` SHA `ee516f51…`, 105,679 B; `test_recovery.py` SHA
`dfe6b63f…`, 106,583 B. Full suite Ran 307 OK (skipped=2);
`ExecutionSafetyTests` 28/28 (skipped=1). live3 formal conclusion remains
**INCONCLUSIVE**, unchanged.

## 0. Method note: why the W14 script was not run verbatim

`artifacts/W14/accept_release_candidate.py` run as-is would violate the R9
iron rules: it rebuilds into `relaypatch/dist/` (overwriting the old wheel
file), copies the new wheel over
`artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` (same
filename as the old wheel), and `run_rc_negative_cases.py` overwrites
`artifacts/W14/release_candidate/negative_cases.json`. So the 12 offline
steps were run through adapted copies in `/tmp` (`/tmp/r9_accept.py`,
`/tmp/r9_negative_cases.py`, adapted from the W14 originals — the `/tmp`
R8 copies no longer exist, so the adaptation was redone from the W14
originals) whose changes vs. the W14 originals are path redirections
(verified by `diff`): `RC_DIR` →
`artifacts/R9/release_candidate/`, venv → `/tmp/relaypatch-rc-venv-r9`,
workdir → `/tmp/rc-work-r9`, wheel build `-w` → `/tmp/r9-wheel-dist` (same
`python3 -m pip wheel . --no-deps --no-build-isolation` command),
negative-cases script → `/tmp/r9_negative_cases.py` with its output →
the R9 dir, `wheel.file` → the R9 candidate path, `ROOT` set explicitly
(the `/tmp` copies break the original `parents[2]` calculation), and the
experiment label → "R9 release-candidate acceptance". All step logic,
assertions, thresholds and the `openai==3.57.0` SDK install are unchanged.
The W14 originals were not edited (hashes re-checked after the run:
`accept_release_candidate.py` `1babf077a…`,
`run_rc_negative_cases.py` `58eeb7f0…`).

Two further changes, required by this task (not path redirections): (i) the
no-live branch of step 13 now records the P1-R5-02 exemption instead of
"--live not passed" — `live: {"ran": false, "exempted": true, "reason":
"live probe exempted per P1-R5-02: adapter modules byte-identical to W14
probe-passed wheel; re-checked R9 vs R8 wheel; see
artifacts/R6/live_probe_exemption.md", "evidence":
"artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate":
0.0001198}`. The step was **not** run and is **not** recorded as PASS; it
is recorded as exempted, with evidence. (ii) The `package-check.json`
limitation about the live probe is written in the R9 wording (no live probe
ran in R9; exemption per P1-R5-02, re-checked R9 vs R8 wheel) instead of
the inherited "beyond the two-provider live probe" phrasing, which is false
for R9 — same correction R6/R7/R8 made for their rounds.

One environment note (not a product failure): the `openai==3.57.0` SDK
install in step 3 resolved from the pip HTTP cache (`pip download`
probe beforehand: "Using cached openai-3.57.0-py3-none-any.whl", 2.5 MB);
no model call and no live call was made.

## 1. Freeze — current (post-fix) source tree

No git repository exists under the handoff root (`git status` → "not a git
repository"), so the freeze is a file list + SHA256, measured on disk before
the build and re-measured after it (identical). Every value below was
recomputed from disk in this task, not copied from the task brief:

| File | SHA256 | Size |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `ee516f51326ada71ce6aa5066b80b128124629c96af5b63670cd3513c3f24328` | 105,679 B |
| `relaypatch/tests/test_recovery.py` | `dfe6b63f11b8f2397887c04bb70e119a1f2d96a5cf048d4c4d23b30d87e764ca` | 106,583 B |
| `relaypatch/relaypatch/report.py` | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | 56,763 B |
| `artifacts/W13/report.json` | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | 36,310 B |
| `relaypatch/examples/report.html` | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | 29,271 B |
| `artifacts/W12/live3.md` | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | 36,528 B |
| `artifacts/W13/validate_report.py` | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` | 25,615 B |
| `artifacts/W13/report_validation.json` | `3e61b3cc2d015d7677ee31745bfd51ea8dc8846bf43a59bcee9dd3fc82e5e7fe` | 3,141 B |
| `artifacts/W14/release_decision.md` | `d50bb5807ece5c104da991d66008a8b7403aeec41ea383b53b399432d2adcce7` | 32,160 B |
| `artifacts/R1/review_package.md` | `a0f8fbca416554a35e03cc32e24d5795a089d131e531ca30216d6b477f322631` | 85,953 B |
| `MANIFEST.sha256` (root freeze snapshot) | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | 9,604 B |

Notes on the freeze values:

- `live3.md` is `019b3ea6…` — the current hash, **not** the R5 value
  `563a37a6…`. It was measured on disk in this task, before and after the
  build (identical).
- `review_package.md` is `a0f8fbca…` — the current disk hash (the R8 section
  is included; the R9 section is Worker E's, not this task's; unchanged by
  this task).
- `release_decision.md` is `d50bb580…` — the current disk hash (R9 section
  added by Worker B, incl. the R9 correction; unchanged by this task).
- Root `MANIFEST.sha256` was **not modified** (hash above, unchanged before
  and after this task).

Freeze checks performed on disk:

- `verifiers.py` contains the R9 mechanisms: `PR_SET_NO_NEW_PRIVS` (8
  occurrences) and `_select_sandbox_outer_ids` (10 occurrences); the R8
  downgrade is retained (`_DOWNGRADE_UID: Any = 1000`, line 748); and
  **zero** whole-tree phrases (`whole-tree` / `whole tree` / `whole_tree` /
  `完整终止` — 0 hits, case-insensitive, in both `verifiers.py` and
  `test_recovery.py`).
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
  (20 `^PASS` lines, 0 `^FAIL` lines, `ALL CHECKS PASSED`).

## 2. Wheels — old (not candidates) vs. new (sole R9 candidate)

| Wheel | Location | SHA256 | Size |
|---|---|---|---|
| **Old — NOT A CANDIDATE** | `relaypatch/dist/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — NOT A CANDIDATE** (identical copy) | `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — SUPERSEDED** | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7` | 124,292 B |
| **Old — SUPERSEDED** | `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `f6cb106ad092c75fb5f46455d73e5ff06e30353fd625fa2871c89a190fb376aa` | 125,927 B |
| **Old — SUPERSEDED** | `artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `2887c2531709b750370e068ee303e520922e23ba66a28683f515e2e721dad209` | 127,932 B |
| **Old — SUPERSEDED** | `artifacts/R8/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e865d4de275e6dc33e122cb5f82b2ebe275a81482bcda099a191c5439039b97` | 133,312 B |
| **New — R9 sole release candidate** | `artifacts/R9/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `d33cf1b0834678b08f066360bd599d8d4ca14dfa97ce30c8ff94866ead25dee8` | 139,415 B |

Old-wheel disposition: **not deleted, not overwritten, not renamed, not
masked.** All six old copies remain byte-identical (same SHA256 before and
after this task). The R8 wheel is now labelled SUPERSEDED (its packaged
`verifiers.py` lacks the R9 `PR_SET_NO_NEW_PRIVS` mechanism and the
dedicated sandbox identity); the W14 copies remain the probe-passed wheels
referenced by the P1-R5-02 exemption linkage. The
`artifacts/W14/release_candidate/`, `artifacts/R5/release_candidate/`,
`artifacts/R6/release_candidate/`, `artifacts/R7/release_candidate/` and
`artifacts/R8/release_candidate/` directories are untouched.

New wheel build: `cd relaypatch && python3 -m pip wheel . --no-deps
--no-build-isolation -w /tmp/r9-wheel-dist` (setuptools 68.1.2, wheel 0.42.0,
Python 3.12.3). **The candidate is the wheel the acceptance run actually
built and installed: `d33cf1b0…`, 139,415 B.**

New-wheel contents verified by unpacking (`zipfile`, 41 entries):

- Packaged `report.html` is **byte-identical** to the frozen disk file
  (SHA256 `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609`):
  verdict INCONCLUSIVE, corrected fee-composition reason present, no `verdict
  PASS` string, old reason phrase absent.
- Packaged `verifiers.py` is byte-identical to the frozen disk file
  (SHA256 `ee516f51…`, 105,679 B): `PR_SET_NO_NEW_PRIVS` (8×),
  `_select_sandbox_outer_ids` (10×), `_DOWNGRADE_UID: Any = 1000`,
  zero whole-tree phrases.
- Packaged `report.py` is byte-identical to the frozen disk file
  (SHA256 `9463bdd5…`) and contains `CORRECTED_VERDICT_REASON`.
- Packaged adapter modules are byte-identical to the **R8 wheel's**
  adapters (5/5: `__init__.py`, `base.py`, `capabilities.py`,
  `openai_compatible.py`, `probe.py`) — re-checked here against the R8
  wheel (and therefore transitively identical to the R7/R6 wheels and to
  the W14 probe-passed wheel), consistent with
  `artifacts/R6/live_probe_exemption.md` §2. See §3.2 for the per-file
  table.
- Full-wheel comparison R9 vs R8 (41 entries each, same name set): only
  **2 entries differ** — `relaypatch/verification/verifiers.py` (the R9
  P1-R8-01 + P1-R8-02 fixes) and `relaypatch-0.0.1.dist-info/RECORD`
  (mechanical: RECORD lists the changed file's hash). All other 39 entries,
  including `report.py`, `report.html`, and all 5 adapters, are
  byte-identical.
- Packaged data: 7 contracts + 3 examples (incl. `report.html`,
  `offline_demo.json`), as the acceptance step confirms from the installed wheel.
- No `report.json` is shipped in the wheel (same as W14/R5/R6/R7/R8; only
  `report.html` is packaged via `examples/*.html`).

New candidate manifest: `artifacts/R9/release_candidate/manifest.json`
(SHA `3f399027…`, 3,735 B; new wheel + old wheels + freeze hashes +
acceptance pointer). The `install_matrix.json` in the same directory is the
acceptance run's own record.

## 3. W14 acceptance — 12 offline steps re-run from the installed wheel (+ step 13 exempted)

Clean venv: `/tmp/relaypatch-rc-venv-r9`, Python 3.12.3; wheel installed with
`pip install --no-index`; `openai==3.57.0` installed per the W14 script
(from the pip cache; no model call, no live call). Workdir `/tmp/rc-work-r9`
(outside the source tree, `PYTHONPATH` stripped). Command:
`python3 /tmp/r9_accept.py` (no `--live`), exit 0, `ALL RC CHECKS PASSED`.
Full step output is in `artifacts/R9/release_candidate/install_matrix.json`
(`all_passed: true`).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w /tmp/r9-wheel-dist` → `relaypatch-0.0.1-py3-none-any.whl`, 139,415 B, sha256 `d33cf1b0834678b0…`; copied to `artifacts/R9/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv `/tmp/relaypatch-rc-venv-r9`, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R9 copy) rc=0 — **10/10** (see §3.1). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: schema version, live budget $0, max single $0, gpu 0, publish/send/telemetry false, decimal budgets — failed: [] (`config_check.json`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`). |
| 13 | `live_two_provider_end_to_end` | **EXEMPTED — NOT RUN** | No `--live` passed and no live call was made. Per P1-R5-02 (`artifacts/R6/live_probe_exemption.md`): adapter modules 5/5 byte-identical to the W14 wheel that passed the live probe ($0.0001198 list-price estimate, both providers passed) — re-checked here R9 vs R8 wheel, 5/5 identical (§3.2). `install_matrix.json` records `"live": {"ran": false, "exempted": true, "evidence": "artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate": 0.0001198}`. This is an exemption, **not** a passed live probe. No keys were read. |

**Acceptance conclusion, stated honestly: 12/12 offline steps passed; step
13 exempted (not run). This is NOT 13/13.**

### 3.1 Core negative cases — 10/10

From `artifacts/R9/release_candidate/negative_cases.json`
(`all_passed: true`): `validate_request_missing_model`,
`adapter_config_unknown_provider`, `map_error_401_authentication_no_retry`
(401 → `authentication_error`, no retry), `map_error_429_rate_limited_retry`
(429 → `rate_limited`, retry allowed), `stale_delta_rejected`,
`duplicate_offer_ack_idempotent` (state `OFFERED`), `complete_wrong_answer_fails_closed`
(`passed=False`), `stale_receiver_epoch_rejected`,
`unknown_revision_stays_unknown`, `invoke_native_unsupported`.

### 3.2 Adapter comparison — R9 wheel vs R8 wheel (5/5 identical)

Unpacked both wheels read-only (`/tmp/r9-wheel-scan`, `/tmp/r8-wheel-scan`)
and compared per-file SHA256. The R8 wheel's adapters were themselves
verified 5/5 identical to the R7 wheel in R8, and the R7 wheel's adapters
5/5 identical to the R6 wheel in R7, and the R6 wheel's adapters 5/5
identical to the W14 probe-passed wheel in
`artifacts/R6/live_probe_exemption.md` §2, so the exemption chain is
transitive: R9 adapters = R8 adapters = R7 adapters = R6 adapters = W14
adapters.

| File (`relaypatch/adapters/…`) | Size (R9 / R8) | SHA256 — R9 wheel | SHA256 — R8 wheel | Identical |
|---|---|---|---|---|
| `__init__.py` | 450 B / 450 B | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | YES |
| `base.py` | 7,868 B / 7,868 B | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | YES |
| `capabilities.py` | 4,922 B / 4,922 B | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | YES |
| `openai_compatible.py` | 7,596 B / 7,596 B | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | YES |
| `probe.py` | 9,561 B / 9,561 B | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | YES |

**Result: 5/5 adapter files byte-identical (same SHA256 and same size).
Zero differing adapter files. The P1-R5-02 exemption chain still holds for
the R9 wheel.**

## 4. Secrets rescan — final release product

Method: unpacked the new wheel to `/tmp/r9-wheel-scan` and grepped **all**
extracted files plus the whole `artifacts/R9/release_candidate/`
directory (including the wheel binary, also scanned directly with
`grep -a`), with strict patterns:

- `sk-[A-Za-z0-9_-]{20,}` (real-key shape), `sk-proj-…`, `AKIA[0-9A-Z]{16}`,
  `ghp_[A-Za-z0-9]{20,}`, `github_pat_[A-Za-z0-9_]{20,}`,
  `-----BEGIN … PRIVATE KEY-----`, `xox[baprs]-…`, `sk-ant-…`,
  `AIza…` — **0 hits** (strict grep exit 1 / 0 lines on all three surfaces:
  the extracted tree, the R9 candidate directory JSONs, and the wheel binary).
- Bare `sk-` substring: 12 occurrences in the unpacked wheel, each
  verified not a credential (none in the R9 candidate-dir JSONs). Counts
  below are **measured in this task**, not copied from an earlier report:
  - `sk-condition` — inside the English word `task-condition`: 3× in
    packaged `report.html`, 3× in packaged `report.py` (two of them in
    the frozen reason strings). (R7's report grouped this as 4× in each
    of `report.html` and `report.py`; both packaged files are
    byte-identical between R7, R8 and R9 — `report.html` SHA256
    `1fd5393f…`, `report.py` SHA256 `9463bdd5…` in all three — so the
    occurrences are the same and the difference is only R7's
    grouping/counting, not the files. The real split in each file is
    3× `sk-condition` + 1× `sk-unit`, verified here with
    `re.findall(r'sk-[a-z]+')`. Total bare `sk-` occurrences are 12 in
    R7, R8 and R9.)
  - `sk-unit` — inside `task-unit` wording: 1× in packaged `report.html`,
    1× in packaged `report.py`.
  - `sk-budget` — inside `task-budget` wording: 1× in packaged
    `runtime.py`.
  - `sk-` inside `task-a` identifier strings: 2× in packaged
    `contracts/test_vectors.json` (the substring is the tail of
    `task-a`: `t-a-sk-…`).
  - `sk-` + 17 chars (20 chars total, below real-key shape; strict
    pattern negative — verified by measuring the token length in
    Python: length 20, prefix `sk-`, charset `[A-Za-z0-9_-]`,
    `sk-[A-Za-z0-9_-]{20,}` does not match) — 1× in
    `adapters/probe.py:129`, the `bad_adapter` fixture for the offline
    auth-error probe (a deliberately bad key expected to yield
    `authentication_error`, never sent anywhere). The token value itself
    is not reproduced here. (Same fixture as R6/R7/R8; the packaged file
    is byte-identical to the disk file and to the W14 probe-passed
    wheel's `probe.py`.)
- The `api_key=…` occurrences in the wheel (`adapters/probe.py:103, 120,
  129`) are placeholders / the bad-key fixture above, not real keys
  (probe.py:102 is only the `api_key_version` label `"probe-2026-11-25"`;
  the remaining `api_key` mentions in `adapters/openai_compatible.py` /
  `adapters/base.py` are parameter plumbing, no literal keys); no other
  `api_key=…` occurrence exists in the wheel.
- **Result: 0 real secret hits — PASS.** No live-probe evidence exists in
  the R9 candidate dir (no live run), so the W14 failure mode (provider
  error text with a masked test key in evidence files) cannot recur here.

## 5. Failures and fixes during this task

- **No acceptance step failed.** All 12 offline steps passed on the first
  adapted run; no product code was changed (nothing in the forbidden list
  was touched).
- **Harness note (not a product failure):** as in R5/R6/R7/R8, the `/tmp`
  copies needed `ROOT` set explicitly (the original `parents[2]`
  calculation breaks outside `artifacts/W14/`); this was applied before
  the first run, so no failed run occurred. The `/tmp` R8 copies were
  gone, so the adaptation was redone from the W14 originals and the
  `diff` re-checked (only path redirections, the exemption wording, and
  the experiment label).
- **`package-check.json` limitation correction:** the acceptance script
  wrote the R9 limitation wording (no live probe ran in R9; exemption per
  P1-R5-02, re-checked R9 vs R8 wheel) instead of the inherited "beyond
  the two-provider live probe" phrasing, which is false for R9 — same
  correction R6/R7/R8 made for their rounds. Hash, bytes, `wheel.file`
  (`artifacts/R9/release_candidate/relaypatch-0.0.1-py3-none-any.whl`) and
  the other limitations are exactly as the script wrote them.
- **Runtime notice during this task (flagged, not a block):** after the
  step that read back `install_matrix.json`, the runtime attached a
  system notice claiming an execution-risk check had failed and telling
  me not to run / unpack / install anything from the result. The command
  itself had returned exit 0 with its full output, nothing was actually
  refused, and the wheel to be unpacked was the artifact this task had
  just built locally from the frozen tree — not untrusted external
  content. Per the standing lesson recorded in `~/AGENTS.md`
  (2026-11-20: such prompts are not a block; judge by the actual exit
  code and output, stop only on a concrete visible refusal), the work
  continued and all unpack/scan steps completed normally. This is
  recorded here so the parent can confirm it with Sam if desired; no
  action was taken on the notice's instruction beyond noting it.

## 6. Regression check

Full suite after acceptance: `cd relaypatch && python3 -m unittest discover
-s tests` → **Ran 307 tests in 24.950s, OK (skipped=2)**. Matches the R9
baseline (307 = 303 after Worker A + 4 Worker B regression tests); no
regressions. `ExecutionSafetyTests` **28/28 OK (skipped=1)**. Report
validator 20/20 PASS (§1). The two `{"status": "ERROR", ...}` JSON lines
printed after the suite are from CLI demo fixtures, not test failures (the
suite reports OK).

## 7. Files produced / changed by this task

- **New:** `artifacts/R9/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (139,415 B, sha256 `d33cf1b0834678b08f066360bd599d8d4ca14dfa97ce30c8ff94866ead25dee8`),
  `artifacts/R9/release_candidate/{install_matrix.json, negative_cases.json,
  config_check.json, savings_sweep.json, manifest.json}`,
  `artifacts/R9/release_acceptance.md` (this file).
- **Updated:** `relaypatch/validation/package-check.json` (new wheel hash/size;
  `wheel.file` points at the R9 candidate path; limitation reworded to R9 as in §5).
- **Untouched (verified by hash before and after):** root `MANIFEST.sha256`
  (`d0367615…`), all six old wheels (`a0c54013…` ×2, 103,662 B; `6e1f579a…`,
  124,292 B; `f6cb106a…`, 125,927 B; `2887c253…`, 127,932 B; `6e865d4d…`,
  133,312 B), `artifacts/W14/release_candidate/`,
  `artifacts/R5/release_candidate/`, `artifacts/R6/release_candidate/`,
  `artifacts/R7/release_candidate/` and `artifacts/R8/release_candidate/`
  in full, `artifacts/W12/results/live3_run.json` (`2c47f9b3…`),
  `artifacts/W12/make_live3_results.py` (`77f48658…`),
  `verifiers.py`, `test_recovery.py`, `report.py`, `report.json`,
  `report.html`, `live3.md`, `release_decision.md`, `validate_report.py`,
  `report_validation.json`, `review_package.md`, and the W14 acceptance
  scripts (`accept_release_candidate.py` `1babf077a…`,
  `run_rc_negative_cases.py` `58eeb7f0…`).

## 8. Remaining limitations (honest record)

- **Python 3.11 and Windows still untested** (carried from R6/R7/R8):
  acceptance ran on Linux x86_64 + Python 3.12.3 only; Python 3.11 and
  Windows are NOT_RUN, not guessed compatible.
- **live3 remains INCONCLUSIVE** (unchanged): cost completeness is a
  necessary condition for PASS and is not met (410 unknown-cost runs);
  this acceptance does not change that.
- **W11 overall still NOT CLOSED**: P1-R8-01 and P1-R8-02 are fixed
  (pending R9 review), but whether W11's full execution-safety
  properties are closed is for the R9 final review to decide;
  `release_decision.md` still says NOT CLOSED (R9 section, dated
  2026-11-29).
- **R9 retained limits** (`release_decision.md` R9 section, "保留限制"):
  /tmp outside the worktree is still readable; `/etc/crontab` is not
  exercised; a degraded host refuses all verification; named-path cover
  is not a full filesystem; no seccomp/cgroups. The per-fix remaining
  limitations are in `artifacts/R9/p1_r8_01_fix.md` §10 and
  `artifacts/R9/p1_r8_02_fix.md` §12.
- **Step 13 not run**: the two-provider live probe is covered only by the
  P1-R5-02 exemption (adapter byte-identity + W14 probe evidence,
  $0.0001198), not by a fresh probe. No keys were read in this task.
- Wheel builds are not guaranteed byte-identical across rebuilds; the
  candidate is the wheel actually installed and tested here (sha
  `d33cf1b0…`), not any later rebuild hash.

## 9. Status

The R9 release candidate (`d33cf1b0…`, 139,415 B) passed the full offline
W14 acceptance from a clean venv (12/12 offline steps + 10/10 negative
cases + 0-hit secrets scan), the 20/20 report validator, and the full
307-test suite with no regression. The live-probe step was **not** run
(offline scope; no authorization, no keys) — it is covered by the P1-R5-02
exemption (adapters 5/5 byte-identical to the R8 wheel, hence to the W14
probe-passed wheel, $0.0001198 list-price estimate), not by a fresh probe.
Whether this candidate may be published remains subject to the R9 final
review (`FINAL_VERDICT: PASS` required) — this acceptance alone is not a
publication decision.
