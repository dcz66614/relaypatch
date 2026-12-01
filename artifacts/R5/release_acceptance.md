# RelayPatch R5 — Release Acceptance (WE, 2026-11-29)

Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no live probe, no 244,980-run experiment re-run.
Acceptance run: 2026-11-29 ~06:29 GMT. Verdict of this acceptance: **ALL RC CHECKS PASSED**
(12 offline steps; live probe not run — see step 13).

## 0. Method note: why the W14 script was not run verbatim

`artifacts/W14/accept_release_candidate.py` run as-is would violate the R5 iron rule:
it rebuilds into `relaypatch/dist/` (overwriting the old wheel file), copies the new
wheel over `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
(same filename as the old wheel), and `run_rc_negative_cases.py` overwrites
`artifacts/W14/release_candidate/negative_cases.json`. So the 13 steps were run
through adapted copies in `/tmp` (`/tmp/r5_accept.py`, `/tmp/r5_negative_cases.py`)
whose **only** changes vs. the W14 originals are path redirections (verified by
`diff`): `RC_DIR` → `artifacts/R5/release_candidate/`, venv → `/tmp/relaypatch-rc-venv-r5`,
workdir → `/tmp/rc-work-r5`, wheel build `-w` → `/tmp/r5-wheel-dist` (same
`python3 -m pip wheel . --no-deps --no-build-isolation` command), negative-cases
output → the R5 dir, and `ROOT` set explicitly (the `/tmp` copies break the
original `parents[2]` calculation). All step logic, assertions, thresholds and
the `openai==3.57.0` SDK install are unchanged. The W14 originals were not edited.

## 1. Freeze — current (post-fix) source tree

No git repository exists under the handoff root (`git status` → "not a git
repository"), so the freeze is a file list + SHA256, measured on disk before
the build:

| File | SHA256 | Size |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `77535d501931530b287c82542548d91748d9a678085fef0907d026cdcc491a48` | 53,517 B |
| `relaypatch/relaypatch/report.py` | `ef7624f40e943460682d14d44afb33915f68518e5ecc8e576a987552b266b5e4` | 54,039 B |
| `artifacts/W13/report.json` | `6b81a94a5c0110b5cc5b17a01ad9850f23da149b38d0f0829a57f454a0b1d18f` | 36,226 B |
| `relaypatch/examples/report.html` | `95897106b79b0d31148b0610d28b9ca6cad9c867b7ea7deba32c004e59bb896b` | 29,187 B |
| `artifacts/W12/live3.md` | `563a37a63e3ab14d672751f229d5c6e6f96ea61e63167a19252b0cff9db90da3` | — |
| `artifacts/W14/release_decision.md` | `237a13247087fdf65c36150c0ed508cb7c25cac1f3237d01eab9afb4b0b823e9` | — |
| `MANIFEST.sha256` (root freeze snapshot) | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | — |

Freeze checks performed on disk:

- `verifiers.py` contains the W11 items: `_RLIMIT_CPU_SECONDS = 120`,
  `_RLIMIT_AS_BYTES = 2 * 1024 ** 3` (2 GiB), `_RLIMIT_NPROC = 256`,
  `_RLIMIT_NOFILE = 256`, `_PROCESS_TREE_KILL = True`, `mount_cover` /
  `killpg` / `setsid` markers present (16 grep hits for the marker set).
- `report.py` contains `CORRECTED_STRICT_READING_NOTE` and wires it as
  `strict_reading_note`.
- `artifacts/W13/report.json`: `verdict.verdict == "INCONCLUSIVE"`,
  `strict_reading_verdict == "INCONCLUSIVE"`, `strict_reading_note` is the
  corrected wording (S0 counts harness-error runs in the denominator as
  failures; S2a is the from-denominator-excluded sensitivity recomputation).
- `relaypatch/examples/report.html`: INCONCLUSIVE, corrected harness-error
  wording present, no `verdict PASS` string.
- Root `MANIFEST.sha256` was **not modified** (hash above, unchanged before
  and after this task).

## 2. Wheels — old (not a candidate) vs. new (sole R5 candidate)

| Wheel | Location | SHA256 | Size |
|---|---|---|---|
| **Old — NOT A CANDIDATE** | `relaypatch/dist/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — NOT A CANDIDATE** (identical copy) | `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **New — R5 sole release candidate** | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7` | 124,292 B |

Old-wheel disposition: **not deleted, not overwritten, not renamed, not
masked.** Both old copies remain byte-identical (same SHA256 before and
after this task) and remain labelled NOT A CANDIDATE — the packaged
`report.html` inside them still states the wrong PASS verdict. The
`artifacts/W14/release_candidate/` directory is untouched (all files still
dated 2026-11-28 20:46–20:47, old wheel hash unchanged).

New wheel build: `cd relaypatch && python3 -m pip wheel . --no-deps
--no-build-isolation -w /tmp/r5-wheel-dist` (setuptools 68.1.2, wheel 0.42.0,
Python 3.12.3). Note on rebuild hashes: the acceptance run rebuilt the wheel
from the same tree and got a different hash than a standalone pre-run build
(`ca757465d4939a22…`, also 124,292 B) — same size, different hash, as the R1
note in `release_decision.md` predicts. **The candidate is the wheel the
acceptance run actually built and installed: `6e1f579a…`, 124,292 B.** The
earlier `ca757465…` build was never installed and is not a candidate.

New-wheel contents verified by unpacking (`zipfile`, 41 entries):

- Packaged `report.html` is **byte-identical** to the frozen disk file
  (SHA256 `95897106b79b0d31148b0610d28b9ca6cad9c867b7ea7deba32c004e59bb896b`):
  verdict INCONCLUSIVE, corrected strict-reading note present, no `verdict
  PASS` string.
- Packaged `verifiers.py` contains the W11 markers (`mount_cover`,
  `_RLIMIT_CPU_SECONDS = 120`, `killpg`, `_PROCESS_TREE_KILL = True`).
- Packaged data: 7 contracts + 3 examples (incl. `report.html`,
  `offline_demo.json`), as the acceptance step confirms from the installed wheel.
- No `report.json` is shipped in the wheel (same as W14; only `report.html`
  is packaged via `examples/*.html`).

New candidate manifest: `artifacts/R5/release_candidate/manifest.json`
(new wheel + old wheel + freeze hashes + acceptance pointer). The
`install_matrix.json` in the same directory is the acceptance run's own record.

## 3. W14 acceptance — 13 steps, re-run from the installed wheel

Clean venv: `/tmp/relaypatch-rc-venv-r5`, Python 3.12.3; wheel installed with
`pip install --no-index`; `openai==3.57.0` installed per the W14 script
(from the pip cache; no model call, no live call). Workdir `/tmp/rc-work-r5`
(outside the source tree, `PYTHONPATH` stripped). Command:
`python3 /tmp/r5_accept.py` (no `--live`), exit 0, `ALL RC CHECKS PASSED`.
Full step output is in `artifacts/R5/release_candidate/install_matrix.json`
(`all_passed: true`).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w /tmp/r5-wheel-dist` → `relaypatch-0.0.1-py3-none-any.whl`, 124,292 B, sha256 `6e1f579a63f7d2fb…`; copied to `artifacts/R5/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv `/tmp/relaypatch-rc-venv-r5`, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R5 copy) rc=0 — **10/10** (see §3.1). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: schema version, live budget $0, max single $0, gpu 0, publish/send/telemetry false, decimal budgets — failed: [] (`config_check.json`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`). |
| 13 | `live_two_provider_end_to_end` | **NOT RUN** | No `--live` passed (task scope: offline only, zero model calls). `install_matrix.json` records `"live": {"ran": false, "reason": "--live not passed"}`. No live-probe evidence file exists in the R5 candidate dir. No keys were read. |

### 3.1 Core negative cases — 10/10 (corrected R5 count)

From `artifacts/R5/release_candidate/negative_cases.json`
(`all_passed: true`): `validate_request_missing_model`,
`adapter_config_unknown_provider`, `map_error_401_authentication_no_retry`
(401 → `authentication_error`, no retry), `map_error_429_rate_limited_retry`
(429 → `rate_limited`, retry allowed), `stale_delta_rejected`,
`duplicate_offer_ack_idempotent` (state `OFFERED`), `complete_wrong_answer_fails_closed`
(`passed=False`), `stale_receiver_epoch_rejected`,
`unknown_revision_stays_unknown`, `invoke_native_unsupported`. The 401/429
pair counts as two cases (R5 correction of the old 9/9 miscount).

## 4. Secrets rescan — final release product

Method: unpacked the new wheel to `/tmp/r5-wheel-scan` and grepped **all**
extracted files (text + binary) plus the whole `artifacts/R5/release_candidate/`
directory (including the wheel binary) with strict patterns:

- `sk-[A-Za-z0-9_-]{20,}` (real-key shape), `sk-proj-…`, `AKIA[0-9A-Z]{16}`,
  `ghp_[A-Za-z0-9]{20,}`, `github_pat_[A-Za-z0-9_]{20,}`,
  `-----BEGIN … PRIVATE KEY-----`, `xox[baprs]-…`, `sk-ant-…`,
  `AIza…` — **0 hits**.
- Bare `sk-` substring: only the English fragment `sk-condition` inside the
  word `task-condition` (5 occurrences in `report.html` / `report.py` text)
  and `task-a` / `task-budget` fragments — **no credential**. Verified by
  extracting the exact matches: the only `sk-[A-Za-z0-9]{8,}` match in the
  whole wheel is `sk-condition` (5×).
- The one `api_key=` occurrence in the wheel (`adapters/probe.py`) is the
  placeholder string `"<redacted>"`, not a key.
- **Result: 0 real secret hits — PASS.** No live-probe evidence exists in the
  R5 candidate dir (no live run), so the W14 failure mode (provider error text
  with a masked test key in evidence files) cannot recur here.

## 5. Failures and fixes during this task

- **No acceptance step failed.** All 12 offline steps passed on the first
  adapted run; no product code was changed (nothing in the forbidden list was
  touched).
- **Harness adaptation (not a product failure):** the first adapted-script run
  failed immediately with `IndexError` at `ROOT = …parents[2]` because the
  copy lives in `/tmp`, not `artifacts/W14/`. Fixed by setting `ROOT`
  explicitly to the handoff root in both `/tmp` copies; the re-run passed
  fully. The W14 originals were never edited.
- **Path correction (task text vs. disk):** the task named
  `artifacts/W14/validation/package-check.json`, but that path does not exist;
  the actual RC manifest is `relaypatch/validation/package-check.json`
  (the file the W14 script writes). It was refreshed by the acceptance run
  with the new wheel hash/size and then corrected in two fields: `wheel.file`
  (the script wrote `dist/relaypatch-0.0.1-py3-none-any.whl`, but `dist/`
  still holds the **old** wheel — corrected to
  `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl`) and
  the second limitation (the script's inherited "beyond the two-provider live
  probe" wording is false for R5 — no live probe ran; corrected to state
  offline acceptance only). Hash, bytes, checks and the other limitations are
  exactly as the script wrote them. `install_matrix.json` was left verbatim
  as script evidence (its `wheel.file` still carries the script's `dist/…`
  label; the actual build dir was `/tmp/r5-wheel-dist` and the candidate
  copy is in `artifacts/R5/release_candidate/`).

## 6. Regression check

Full suite after acceptance: `cd relaypatch && python3 -m unittest discover
-s tests` → **Ran 276 tests in 13.579s, OK (skipped=1)** (run twice, same
result). Matches the R5 baseline (276 = 265 pre-W11 + 11 new W11 tests);
no regressions.

## 7. Files produced / changed by this task

- **New:** `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (124,292 B, sha256 `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7`),
  `artifacts/R5/release_candidate/{install_matrix.json, negative_cases.json,
  config_check.json, savings_sweep.json, manifest.json}`,
  `artifacts/R5/release_acceptance.md` (this file).
- **Updated:** `relaypatch/validation/package-check.json` (new wheel hash/size;
  `wheel.file` + one limitation corrected as in §5).
- **Untouched (verified by hash):** root `MANIFEST.sha256`
  (`d0367615…`), both old wheels (`a0c54013…`, 103,662 B),
  `artifacts/W14/release_candidate/` in full, `verifiers.py`, `report.py`,
  `report.json`, `report.html`, `live3.md`, `release_decision.md`,
  `pyproject.toml`, tests, README, `review_package.md`, `progress.json`,
  `NEXT_ACTION.md`.

## 8. Status

The R5 release candidate (`6e1f579a…`, 124,292 B) passed the full offline
W14 acceptance from a clean venv (12/12 offline steps + 10/10 negative cases
+ 0-hit secrets scan) and the full 276-test suite shows no regression. The
live-probe step was **not** run (offline scope; no authorization, no keys).
Whether this candidate may be published remains subject to the R5 final
review (`FINAL_VERDICT: PASS` required; the R4 verdict was FAIL) — this
acceptance alone is not a publication decision.
