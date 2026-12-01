# RelayPatch R6 — Release Acceptance (WE, 2026-11-29)

Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no live probe, no 244,980-run experiment re-run.
Acceptance run: 2026-11-29 ~09:16 GMT. Verdict of this acceptance: **ALL RC CHECKS PASSED**
(12 offline steps; live probe exempted, not run — see step 13).

## 0. Method note: why the W14 script was not run verbatim

`artifacts/W14/accept_release_candidate.py` run as-is would violate the R6 iron rules:
it rebuilds into `relaypatch/dist/` (overwriting the old wheel file), copies the new
wheel over `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
(same filename as the old wheel), and `run_rc_negative_cases.py` overwrites
`artifacts/W14/release_candidate/negative_cases.json`. So the 13 steps were run
through adapted copies in `/tmp` (`/tmp/r6_accept.py`, `/tmp/r6_negative_cases.py`)
whose changes vs. the W14 originals are path redirections (verified by
`diff`): `RC_DIR` → `artifacts/R6/release_candidate/`, venv → `/tmp/relaypatch-rc-venv-r6`,
workdir → `/tmp/rc-work-r6`, wheel build `-w` → `/tmp/r6-wheel-dist` (same
`python3 -m pip wheel . --no-deps --no-build-isolation` command), negative-cases
output → the R6 dir, `wheel.file` → the R6 candidate path, `ROOT` set explicitly
(the `/tmp` copies break the original `parents[2]` calculation), and the
experiment label → "R6 release-candidate acceptance". All step logic, assertions,
thresholds and the `openai==3.57.0` SDK install are unchanged. The W14 originals
were not edited.

One further change, required by this task (not a path redirection): the no-live
branch of step 13 now records the P1-R5-02 exemption instead of "--live not
passed" — `live: {"ran": false, "exempted": true, "reason": "live probe exempted
per P1-R5-02: adapter modules 5/5 byte-identical to W14 probe-passed wheel; see
artifacts/R6/live_probe_exemption.md", "evidence": "artifacts/R6/live_probe_exemption.md",
"probe_cost_usd_list_estimate": 0.0001198}`. The step was **not** run and is **not**
recorded as PASS; it is recorded as exempted, with evidence.

## 1. Freeze — current (post-fix) source tree

No git repository exists under the handoff root (`git status` → "not a git
repository"), so the freeze is a file list + SHA256, measured on disk before
the build and re-measured after it (identical):

| File | SHA256 | Size |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `25e0e21c9756537faf991fa4bddcc20f6ead37c0f380b32d1af18aa30287a8aa` | 56,251 B |
| `relaypatch/relaypatch/report.py` | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | 56,763 B |
| `artifacts/W13/report.json` | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | 36,310 B |
| `relaypatch/examples/report.html` | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | 29,271 B |
| `artifacts/W12/live3.md` | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | — |
| `artifacts/W14/release_decision.md` | `237a13247087fdf65c36150c0ed508cb7c25cac1f3237d01eab9afb4b0b823e9` | — |
| `MANIFEST.sha256` (root freeze snapshot) | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | — |

Freeze checks performed on disk:

- `verifiers.py` contains the R6 W11 items: degraded-tier refusal
  (`isolation_violation: filesystem.mode == none (degraded …)` in
  `_run_restricted`), `_file_cover_targets()` extended to 20 targets
  (incl. `/etc/sudoers`, `/etc/ssl/private`, `/etc/cron.d`), plus the R5
  markers (`_RLIMIT_CPU_SECONDS = 120`, `mount_cover`, `killpg`,
  `_PROCESS_TREE_KILL = True`).
- `report.py` contains `CORRECTED_VERDICT_REASON` and wires it as
  `verdict.reason` in `build_report()`, plus `CORRECTED_STRICT_READING_NOTE`.
- `artifacts/W13/report.json`: `verdict.verdict == "INCONCLUSIVE"`,
  `verdict.reason` is the corrected fee composition (249 re-attempted jobs
  $0.0196632 + 51 single-call orphans $0.0029822, the two sum to $0.0226454);
  old phrase `first-attempt costs of re-attempted jobs 0.0226454` absent.
- `relaypatch/examples/report.html`: INCONCLUSIVE, corrected reason present,
  no `verdict PASS` string.
- Root `MANIFEST.sha256` was **not modified** (hash above, unchanged before
  and after this task).
- Validators: `python3 artifacts/W13/validate_report.py` → **19/19 PASS**
  (incl. check 19 `verdict_reason_fee_composition_correct`).

## 2. Wheels — old (not candidates) vs. new (sole R6 candidate)

| Wheel | Location | SHA256 | Size |
|---|---|---|---|
| **Old — NOT A CANDIDATE** | `relaypatch/dist/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — NOT A CANDIDATE** (identical copy) | `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — SUPERSEDED** | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7` | 124,292 B |
| **New — R6 sole release candidate** | `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `f6cb106ad092c75fb5f46455d73e5ff06e30353fd625fa2871c89a190fb376aa` | 125,927 B |

Old-wheel disposition: **not deleted, not overwritten, not renamed, not
masked.** All three old copies remain byte-identical (same SHA256 before and
after this task). The R5 wheel is labelled SUPERSEDED (its packaged
`verifiers.py` lacks the R6 degraded refusal and its packaged `report.html`
carries the old reason wording); the W14 copies remain the probe-passed
wheels referenced by the P1-R5-02 exemption linkage. The
`artifacts/W14/release_candidate/` directory is untouched (all files still
dated 2026-11-28 20:45–20:47, old wheel hash unchanged) and
`artifacts/R5/release_candidate/` is untouched.

New wheel build: `cd relaypatch && python3 -m pip wheel . --no-deps
--no-build-isolation -w /tmp/r6-wheel-dist` (setuptools 68.1.2, wheel 0.42.0,
Python 3.12.3). **The candidate is the wheel the acceptance run actually
built and installed: `f6cb106a…`, 125,927 B.**

New-wheel contents verified by unpacking (`zipfile`, 41 entries):

- Packaged `report.html` is **byte-identical** to the frozen disk file
  (SHA256 `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609`):
  verdict INCONCLUSIVE, corrected fee-composition reason present, no `verdict
  PASS` string, old reason phrase absent.
- Packaged `verifiers.py` is byte-identical to the frozen disk file
  (SHA256 `25e0e21c…`): degraded refusal
  (`isolation_violation: filesystem.mode == none (degraded …)`),
  `_file_cover_targets`, `/etc/sudoers`, `/etc/ssl/private`, `/etc/cron.d`,
  `mount_cover`, `_RLIMIT_CPU_SECONDS = 120`, `killpg` all present.
- Packaged `report.py` is byte-identical to the frozen disk file
  (SHA256 `9463bdd5…`) and contains `CORRECTED_VERDICT_REASON`.
- Packaged adapter modules are byte-identical to the W14 wheel's adapters
  (5/5: `__init__.py`, `base.py`, `capabilities.py`, `openai_compatible.py`,
  `probe.py`) — re-checked here against the W14 wheel, consistent with
  `artifacts/R6/live_probe_exemption.md` §2.
- Packaged data: 7 contracts + 3 examples (incl. `report.html`,
  `offline_demo.json`), as the acceptance step confirms from the installed wheel.
- No `report.json` is shipped in the wheel (same as W14/R5; only `report.html`
  is packaged via `examples/*.html`).

New candidate manifest: `artifacts/R6/release_candidate/manifest.json`
(new wheel + old wheels + freeze hashes + acceptance pointer). The
`install_matrix.json` in the same directory is the acceptance run's own record.

## 3. W14 acceptance — 13 steps, re-run from the installed wheel

Clean venv: `/tmp/relaypatch-rc-venv-r6`, Python 3.12.3; wheel installed with
`pip install --no-index`; `openai==3.57.0` installed per the W14 script
(from the pip cache; no model call, no live call). Workdir `/tmp/rc-work-r6`
(outside the source tree, `PYTHONPATH` stripped). Command:
`python3 /tmp/r6_accept.py` (no `--live`), exit 0, `ALL RC CHECKS PASSED`.
Full step output is in `artifacts/R6/release_candidate/install_matrix.json`
(`all_passed: true`).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w /tmp/r6-wheel-dist` → `relaypatch-0.0.1-py3-none-any.whl`, 125,927 B, sha256 `f6cb106ad092c75f…`; copied to `artifacts/R6/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv `/tmp/relaypatch-rc-venv-r6`, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R6 copy) rc=0 — **10/10** (see §3.1). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: schema version, live budget $0, max single $0, gpu 0, publish/send/telemetry false, decimal budgets — failed: [] (`config_check.json`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`). |
| 13 | `live_two_provider_end_to_end` | **EXEMPTED — NOT RUN** | No `--live` passed and no live call was made. Per P1-R5-02 (`artifacts/R6/live_probe_exemption.md`): adapter modules 5/5 byte-identical to the W14 wheel that passed the live probe ($0.0001198 list-price estimate, both providers passed). `install_matrix.json` records `"live": {"ran": false, "exempted": true, "evidence": "artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate": 0.0001198}`. This is an exemption, **not** a passed live probe. No keys were read. |

### 3.1 Core negative cases — 10/10

From `artifacts/R6/release_candidate/negative_cases.json`
(`all_passed: true`): `validate_request_missing_model`,
`adapter_config_unknown_provider`, `map_error_401_authentication_no_retry`
(401 → `authentication_error`, no retry), `map_error_429_rate_limited_retry`
(429 → `rate_limited`, retry allowed), `stale_delta_rejected`,
`duplicate_offer_ack_idempotent` (state `OFFERED`), `complete_wrong_answer_fails_closed`
(`passed=False`), `stale_receiver_epoch_rejected`,
`unknown_revision_stays_unknown`, `invoke_native_unsupported`.

## 4. Secrets rescan — final release product

Method: unpacked the new wheel to `/tmp/r6-wheel-scan` and grepped **all**
extracted files plus the whole `artifacts/R6/release_candidate/`
directory (including the wheel binary, also scanned directly with
`grep -a`), with strict patterns:

- `sk-[A-Za-z0-9_-]{20,}` (real-key shape), `sk-proj-…`, `AKIA[0-9A-Z]{16}`,
  `ghp_[A-Za-z0-9]{20,}`, `github_pat_[A-Za-z0-9_]{20,}`,
  `-----BEGIN … PRIVATE KEY-----`, `xox[baprs]-…`, `sk-ant-…`,
  `AIza…` — **0 hits** (strict grep exit 1 on both the extracted tree and
  the wheel binary).
- Bare `sk-` substring: 10 occurrences, each verified not a credential:
  - `sk-condition` — inside the English word `task-condition`: 3× in
    packaged `report.html`, 3× in packaged `report.py` (one of them in a
    comment quoting the frozen reason).
  - `sk-unit` — inside `task-unit` / cost-unit wording: 1× in packaged
    `report.html`, 1× in packaged `report.py`.
  - `sk-budget` — inside `task-budget` wording: 1× in packaged `runtime.py`.
  - `sk-` + 17 chars (20 chars total, below real-key shape; strict
    pattern negative) — 1× in `adapters/probe.py:129`, the `bad_adapter`
    fixture for the offline auth-error probe (a deliberately bad key
    expected to yield `authentication_error`, never sent anywhere).
    The token value itself is not reproduced here.
- The `api_key=` occurrences in the wheel (`adapters/probe.py:103, 120, 129`)
  are placeholders / the bad-key fixture above, not real keys; no other
  `api_key=` occurrence exists in the wheel.
- **Result: 0 real secret hits — PASS.** No live-probe evidence exists in the
  R6 candidate dir (no live run), so the W14 failure mode (provider error text
  with a masked test key in evidence files) cannot recur here.

## 5. Failures and fixes during this task

- **No acceptance step failed.** All 12 offline steps passed on the first
  adapted run; no product code was changed (nothing in the forbidden list was
  touched).
- **Harness note (not a product failure):** as in R5, the `/tmp` copies needed
  `ROOT` set explicitly (the original `parents[2]` calculation breaks outside
  `artifacts/W14/`); this was applied before the first run, so no failed run
  occurred.
- **`package-check.json` limitation correction:** the acceptance script wrote
  the inherited limitation "…beyond the two-provider live probe", which is
  false for R6 — no live probe ran. Corrected to: "No live probe ran in R6
  (offline acceptance only); the two-provider live probe is covered by
  exemption per P1-R5-02 — adapter modules 5/5 byte-identical to the W14
  probe-passed wheel ($0.0001198 list-price estimate); see
  artifacts/R6/live_probe_exemption.md. No cloud provider, model inference or
  GPU integration is included or tested." Hash, bytes, `wheel.file`
  (`artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl`) and the
  other limitations are exactly as the script wrote them.
- **Execution-risk notice:** one `exec` result during this task carried an
  execution-risk check notice, but the command itself exited 0 with complete
  output and no operation was actually refused — the known spurious pattern
  recorded in `AGENTS.md` (2026-11-20 lesson: judge by the actual exit code
  and output, do not stop on the notice text). Work continued on that basis;
  no step was skipped or repeated because of it.

## 6. Regression check

Full suite after acceptance: `cd relaypatch && python3 -m unittest discover
-s tests` → **Ran 284 tests in 15.808s, OK (skipped=1)** (run twice, same
result). Matches the R6 baseline (284 = 278 after the P2-R5-01 fix + 6 new
W11 degraded/cover tests); no regressions. Report validator 19/19 PASS (§1).

## 7. Files produced / changed by this task

- **New:** `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (125,927 B, sha256 `f6cb106ad092c75fb5f46455d73e5ff06e30353fd625fa2871c89a190fb376aa`),
  `artifacts/R6/release_candidate/{install_matrix.json, negative_cases.json,
  config_check.json, savings_sweep.json, manifest.json}`,
  `artifacts/R6/release_acceptance.md` (this file).
- **Updated:** `relaypatch/validation/package-check.json` (new wheel hash/size;
  `wheel.file` points at the R6 candidate path; one limitation corrected as in §5).
- **Untouched (verified by hash before and after):** root `MANIFEST.sha256`
  (`d0367615…`), all three old wheels (`a0c54013…` ×2, 103,662 B; `6e1f579a…`,
  124,292 B), `artifacts/W14/release_candidate/` in full,
  `artifacts/W12/results/live3_run.json` (`2c47f9b3…`),
  `artifacts/W12/make_live3_results.py` (`77f48658…`),
  `verifiers.py`, `report.py`, `report.json`, `report.html`, `live3.md`,
  `release_decision.md`, `pyproject.toml`, tests, README, `review_package.md`,
  `progress.json`, `NEXT_ACTION.md`.

## 8. Status

The R6 release candidate (`f6cb106a…`, 125,927 B) passed the full offline
W14 acceptance from a clean venv (12/12 offline steps + 10/10 negative cases
+ 0-hit secrets scan), the 19/19 report validator, and the full 284-test suite
with no regression. The live-probe step was **not** run (offline scope; no
authorization, no keys) — it is covered by the P1-R5-02 exemption
(adapter byte-identity + W14 probe evidence, $0.0001198), not by a fresh probe.
Whether this candidate may be published remains subject to the R6 final
review (`FINAL_VERDICT: PASS` required) — this acceptance alone is not a
publication decision.
