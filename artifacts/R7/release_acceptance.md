# RelayPatch R7 — Release Acceptance (Worker D, 2026-11-29)

Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no live probe, no ChatGPT, no browser
task, no API keys read, no GitHub upload, `~/MEMORY.md` untouched.
Acceptance run: 2026-11-29 ~11:11 GMT. Verdict of this acceptance: **ALL RC CHECKS PASSED**
(12 offline steps; live probe exempted, not run — see step 13).

Context: R6 final review FAIL (new conversation, round 1). R7 rework closed
both blockers before this task: P1-R6-01 via path (a) PID namespace
(`verifiers.py` SHA `4643abb1…`, launcher as PID 1; full suite Ran 297 OK;
verifiers 20/20 — evidence `artifacts/R7/p1_r6_01_fix.md`); P2-R6-02 wording
sync + check 20 (`validate_report.py` SHA `e1874061…` — evidence
`artifacts/R7/p2_r6_02_fix.md`). live3 formal conclusion remains
**INCONCLUSIVE**, unchanged.

## 0. Method note: why the W14 script was not run verbatim

`artifacts/W14/accept_release_candidate.py` run as-is would violate the R7
iron rules: it rebuilds into `relaypatch/dist/` (overwriting the old wheel
file), copies the new wheel over
`artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` (same
filename as the old wheel), and `run_rc_negative_cases.py` overwrites
`artifacts/W14/release_candidate/negative_cases.json`. So the 12 offline
steps were run through adapted copies in `/tmp` (`/tmp/r7_accept.py`,
`/tmp/r7_negative_cases.py`) whose changes vs. the W14 originals are path
redirections (verified by `diff`): `RC_DIR` →
`artifacts/R7/release_candidate/`, venv → `/tmp/relaypatch-rc-venv-r7`,
workdir → `/tmp/rc-work-r7`, wheel build `-w` → `/tmp/r7-wheel-dist` (same
`python3 -m pip wheel . --no-deps --no-build-isolation` command),
negative-cases output → the R7 dir, `wheel.file` → the R7 candidate path,
`ROOT` set explicitly (the `/tmp` copies break the original `parents[2]`
calculation), and the experiment label → "R7 release-candidate
acceptance". All step logic, assertions, thresholds and the `openai==3.57.0`
SDK install are unchanged. The W14 originals were not edited.

Two further changes, required by this task (not path redirections): (i) the
no-live branch of step 13 now records the P1-R5-02 exemption instead of
"--live not passed" — `live: {"ran": false, "exempted": true, "reason":
"live probe exempted per P1-R5-02: adapter modules byte-identical to W14
probe-passed wheel; re-checked R7 vs R6 wheel; see
artifacts/R6/live_probe_exemption.md", "evidence":
"artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate":
0.0001198}`. The step was **not** run and is **not** recorded as PASS; it
is recorded as exempted, with evidence. (ii) The `package-check.json`
limitation about the live probe is written in the R7 wording (no live probe
ran in R7; exemption per P1-R5-02, re-checked R7 vs R6 wheel) instead of
the inherited "beyond the two-provider live probe" phrasing, which is false
for R7 — same correction R6 made for its round.

## 1. Freeze — current (post-fix) source tree

No git repository exists under the handoff root (`git status` → "not a git
repository"), so the freeze is a file list + SHA256, measured on disk before
the build and re-measured after it (identical):

| File | SHA256 | Size |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `4643abb10994a25a7fe1b3b5b09ca6942ba274d270fd0ec6db41b8d21eb585b2` | 62,877 B |
| `relaypatch/relaypatch/report.py` | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | 56,763 B |
| `artifacts/W13/report.json` | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | 36,310 B |
| `relaypatch/examples/report.html` | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | 29,271 B |
| `artifacts/W12/live3.md` | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | 36,528 B |
| `artifacts/W14/release_decision.md` | `7fdb8af7be6c1becaab4f433d17d38051eb90e0242edb18fd1c2c5fb0ee7e261` | 22,231 B |
| `MANIFEST.sha256` (root freeze snapshot) | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | — |

Notes on the freeze values:

- `live3.md` is `019b3ea6…` — the current hash, **not** the R5 value
  `563a37a6…`. It was measured on disk in this task, before and after the
  build (identical).
- `release_decision.md` is `7fdb8af7…` — the current disk hash (it changed
  since the `6bf7d390…` cited in the P2-R6-02 fix evidence, when the
  path-(a) placeholder was filled in and the wording patch applied; the
  value above is the measured one).
- Root `MANIFEST.sha256` was **not modified** (hash above, unchanged before
  and after this task).

Freeze checks performed on disk:

- `verifiers.py` contains the R7 P1-R6-01 mechanism: `-p -f` on both
  sandbox prefixes, the PID-1 supervisor launcher (`_LAUNCHER_SOURCE`,
  status file), `PID-namespace termination` wording, and **zero**
  whole-tree phrases (`whole process tree` / `whole-tree` /
  `kills the whole tree` / `kill the whole process tree` — 0 hits,
  case-insensitive); the R6 items are retained (degraded-tier refusal,
  `_file_cover_targets()` 20 targets incl. `/etc/sudoers`,
  `/etc/ssl/private`, `/etc/cron.d`, `_RLIMIT_CPU_SECONDS = 120`,
  `mount_cover`, `killpg`).
- `report.py` contains `CORRECTED_VERDICT_REASON` and wires it as
  `verdict.reason` in `build_report()`, plus `CORRECTED_STRICT_READING_NOTE`.
- `artifacts/W13/report.json`: `verdict.verdict == "INCONCLUSIVE"`,
  `verdict.reason` is the corrected fee composition (249 re-attempted jobs
  $0.0196632 + 51 single-call orphans $0.0029822, the two sum to $0.0226454);
  old phrase `first-attempt costs of re-attempted jobs 0.0226454` absent.
- `relaypatch/examples/report.html`: INCONCLUSIVE, corrected reason present,
  no `verdict PASS` string (0 occurrences), old reason phrase absent.
- Validators: `python3 artifacts/W13/validate_report.py` → **20/20 PASS**
  (incl. check 20 `w11_status_consistent_with_evidence` — "P1-R6-01 path
  (a) consistent; outcome: PID namespace kills all descendants on PID 1
  exit; verified normal + timeout").

## 2. Wheels — old (not candidates) vs. new (sole R7 candidate)

| Wheel | Location | SHA256 | Size |
|---|---|---|---|
| **Old — NOT A CANDIDATE** | `relaypatch/dist/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — NOT A CANDIDATE** (identical copy) | `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B |
| **Old — SUPERSEDED** | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7` | 124,292 B |
| **Old — SUPERSEDED** | `artifacts/R6/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `f6cb106ad092c75fb5f46455d73e5ff06e30353fd625fa2871c89a190fb376aa` | 125,927 B |
| **New — R7 sole release candidate** | `artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `2887c2531709b750370e068ee303e520922e23ba66a28683f515e2e721dad209` | 127,932 B |

Old-wheel disposition: **not deleted, not overwritten, not renamed, not
masked.** All four old copies remain byte-identical (same SHA256 before and
after this task). The R6 wheel is now labelled SUPERSEDED (its packaged
`verifiers.py` lacks the R7 PID-namespace mechanism and its packaged
`report.html` wording predates the P2-R6-02 sync); the W14 copies remain
the probe-passed wheels referenced by the P1-R5-02 exemption linkage. The
`artifacts/W14/release_candidate/` and `artifacts/R6/release_candidate/`
directories are untouched.

New wheel build: `cd relaypatch && python3 -m pip wheel . --no-deps
--no-build-isolation -w /tmp/r7-wheel-dist` (setuptools 68.1.2, wheel 0.42.0,
Python 3.12.3). **The candidate is the wheel the acceptance run actually
built and installed: `2887c253…`, 127,932 B.**

New-wheel contents verified by unpacking (`zipfile`, 41 entries):

- Packaged `report.html` is **byte-identical** to the frozen disk file
  (SHA256 `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609`):
  verdict INCONCLUSIVE, corrected fee-composition reason present, no `verdict
  PASS` string, old reason phrase absent.
- Packaged `verifiers.py` is byte-identical to the frozen disk file
  (SHA256 `4643abb1…`): `-p -f` on both prefixes, PID-1 launcher
  (`_LAUNCHER_SOURCE`), `PID-namespace termination`, zero whole-tree
  phrases, degraded refusal, 20-target `_file_cover_targets`,
  `mount_cover`, `_RLIMIT_CPU_SECONDS = 120`, `killpg` all present.
- Packaged `report.py` is byte-identical to the frozen disk file
  (SHA256 `9463bdd5…`) and contains `CORRECTED_VERDICT_REASON`.
- Packaged adapter modules are byte-identical to the **R6 wheel's**
  adapters (5/5: `__init__.py`, `base.py`, `capabilities.py`,
  `openai_compatible.py`, `probe.py`) — re-checked here against the R6
  wheel (and therefore transitively identical to the W14 probe-passed
  wheel), consistent with `artifacts/R6/live_probe_exemption.md` §2.
- Packaged data: 7 contracts + 3 examples (incl. `report.html`,
  `offline_demo.json`), as the acceptance step confirms from the installed wheel.
- No `report.json` is shipped in the wheel (same as W14/R5/R6; only
  `report.html` is packaged via `examples/*.html`).

New candidate manifest: `artifacts/R7/release_candidate/manifest.json`
(new wheel + old wheels + freeze hashes + acceptance pointer). The
`install_matrix.json` in the same directory is the acceptance run's own record.

## 3. W14 acceptance — 12 offline steps re-run from the installed wheel (+ step 13 exempted)

Clean venv: `/tmp/relaypatch-rc-venv-r7`, Python 3.12.3; wheel installed with
`pip install --no-index`; `openai==3.57.0` installed per the W14 script
(from the pip cache; no model call, no live call). Workdir `/tmp/rc-work-r7`
(outside the source tree, `PYTHONPATH` stripped). Command:
`python3 /tmp/r7_accept.py` (no `--live`), exit 0, `ALL RC CHECKS PASSED`.
Full step output is in `artifacts/R7/release_candidate/install_matrix.json`
(`all_passed: true`).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w /tmp/r7-wheel-dist` → `relaypatch-0.0.1-py3-none-any.whl`, 127,932 B, sha256 `2887c2531709b750…`; copied to `artifacts/R7/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv `/tmp/relaypatch-rc-venv-r7`, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R7 copy) rc=0 — **10/10** (see §3.1). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: schema version, live budget $0, max single $0, gpu 0, publish/send/telemetry false, decimal budgets — failed: [] (`config_check.json`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`). |
| 13 | `live_two_provider_end_to_end` | **EXEMPTED — NOT RUN** | No `--live` passed and no live call was made. Per P1-R5-02 (`artifacts/R6/live_probe_exemption.md`): adapter modules 5/5 byte-identical to the W14 wheel that passed the live probe ($0.0001198 list-price estimate, both providers passed) — re-checked here R7 vs R6 wheel, 5/5 identical (§2). `install_matrix.json` records `"live": {"ran": false, "exempted": true, "evidence": "artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate": 0.0001198}`. This is an exemption, **not** a passed live probe. No keys were read. |

**Acceptance conclusion, stated honestly: 12/12 offline steps passed; step
13 exempted (not run). This is NOT 13/13.**

### 3.1 Core negative cases — 10/10

From `artifacts/R7/release_candidate/negative_cases.json`
(`all_passed: true`): `validate_request_missing_model`,
`adapter_config_unknown_provider`, `map_error_401_authentication_no_retry`
(401 → `authentication_error`, no retry), `map_error_429_rate_limited_retry`
(429 → `rate_limited`, retry allowed), `stale_delta_rejected`,
`duplicate_offer_ack_idempotent` (state `OFFERED`), `complete_wrong_answer_fails_closed`
(`passed=False`), `stale_receiver_epoch_rejected`,
`unknown_revision_stays_unknown`, `invoke_native_unsupported`.

## 4. Secrets rescan — final release product

Method: unpacked the new wheel to `/tmp/r7-wheel-scan` and grepped **all**
extracted files plus the whole `artifacts/R7/release_candidate/`
directory (including the wheel binary, also scanned directly with
`grep -a`), with strict patterns:

- `sk-[A-Za-z0-9_-]{20,}` (real-key shape), `sk-proj-…`, `AKIA[0-9A-Z]{16}`,
  `ghp_[A-Za-z0-9]{20,}`, `github_pat_[A-Za-z0-9_]{20,}`,
  `-----BEGIN … PRIVATE KEY-----`, `xox[baprs]-…`, `sk-ant-…`,
  `AIza…` — **0 hits** (strict grep exit 1 on both the extracted tree,
  the R7 candidate directory, and the wheel binary).
- Bare `sk-` substring: 12 occurrences in the unpacked wheel, each
  verified not a credential (none in the R7 candidate-dir JSONs):
  - `sk-condition` — inside the English word `task-condition`: 4× in
    packaged `report.html`, 4× in packaged `report.py` (two of them in
    the frozen reason strings).
  - `sk-unit` — inside `task-unit` wording: 1× in packaged `report.html`,
    1× in packaged `report.py`.
  - `sk-budget` — inside `task-budget` wording: 1× in packaged
    `runtime.py`.
  - `sk-` alone (4 chars, inside `task-…` JSON strings): 2× in packaged
    `contracts/test_vectors.json`.
  - `sk-` + 17 chars (20 chars total, below real-key shape; strict
    pattern negative) — 1× in `adapters/probe.py:129`, the `bad_adapter`
    fixture for the offline auth-error probe (a deliberately bad key
    expected to yield `authentication_error`, never sent anywhere).
    The token value itself is not reproduced here. (Same fixture as R6;
    the packaged file is byte-identical to the disk file.)
- The `api_key=` occurrences in the wheel (`adapters/probe.py:103, 120,
  129`) are placeholders / the bad-key fixture above, not real keys; no
  other `api_key=` occurrence exists in the wheel.
- **Result: 0 real secret hits — PASS.** No live-probe evidence exists in
  the R7 candidate dir (no live run), so the W14 failure mode (provider
  error text with a masked test key in evidence files) cannot recur here.

## 5. Failures and fixes during this task

- **No acceptance step failed.** All 12 offline steps passed on the first
  adapted run; no product code was changed (nothing in the forbidden list
  was touched).
- **Harness note (not a product failure):** as in R5/R6, the `/tmp` copies
  needed `ROOT` set explicitly (the original `parents[2]` calculation
  breaks outside `artifacts/W14/`); this was applied before the first run,
  so no failed run occurred.
- **`package-check.json` limitation correction:** the acceptance script
  would have written the inherited limitation "…beyond the two-provider
  live probe", which is false for R7 — no live probe ran. Corrected to:
  "No live probe ran in R7 (offline acceptance only); the two-provider
  live probe is covered by exemption per P1-R5-02 — adapter modules
  byte-identical to the W14 probe-passed wheel ($0.0001198 list-price
  estimate), re-checked R7 vs R6 wheel; see
  artifacts/R6/live_probe_exemption.md. No cloud provider, model inference
  or GPU integration is included or tested." Hash, bytes, `wheel.file`
  (`artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl`) and
  the other limitations are exactly as the script wrote them.
- **First verification-script path error (mine, not a product failure):**
  the first wheel-content check used the wrong archive path for
  `report.html` (`relaypatch/examples/report.html` instead of the packaged
  data path `relaypatch-0.0.1.data/data/share/relaypatch/examples/report.html`)
  and errored with a KeyError; re-run with the correct paths confirmed all
  three packaged files byte-identical to disk. No conclusion was drawn
  from the failed run.

## 6. Regression check

Full suite after acceptance: `cd relaypatch && python3 -m unittest discover
-s tests` → **Ran 297 tests in 18.761s, OK (skipped=1)**. Matches the R7
baseline (297 = 284 R6 + 13 R7 additions); no regressions. Report validator
20/20 PASS (§1).

## 7. Files produced / changed by this task

- **New:** `artifacts/R7/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (127,932 B, sha256 `2887c2531709b750370e068ee303e520922e23ba66a28683f515e2e721dad209`),
  `artifacts/R7/release_candidate/{install_matrix.json, negative_cases.json,
  config_check.json, savings_sweep.json, manifest.json}`,
  `artifacts/R7/release_acceptance.md` (this file).
- **Updated:** `relaypatch/validation/package-check.json` (new wheel hash/size;
  `wheel.file` points at the R7 candidate path; one limitation corrected as in §5).
- **Untouched (verified by hash before and after):** root `MANIFEST.sha256`
  (`d0367615…`), all four old wheels (`a0c54013…` ×2, 103,662 B; `6e1f579a…`,
  124,292 B; `f6cb106a…`, 125,927 B), `artifacts/W14/release_candidate/` and
  `artifacts/R6/release_candidate/` in full,
  `artifacts/W12/results/live3_run.json` (`2c47f9b3…`),
  `artifacts/W12/make_live3_results.py` (`77f48658…`),
  `verifiers.py`, `report.py`, `report.json`, `report.html`, `live3.md`,
  `release_decision.md`, `validate_report.py`, `pyproject.toml`, tests,
  README, `review_package.md`, `progress.json`, `NEXT_ACTION.md`.

## 8. Remaining limitations (honest record)

- **Python 3.11 and Windows still untested** (carried from R6): acceptance
  ran on Linux x86_64 + Python 3.12.3 only; Python 3.11 and Windows are
  NOT_RUN, not guessed compatible.
- **live3 remains INCONCLUSIVE** (unchanged): cost completeness is a
  necessary condition for PASS and is not met (410 unknown-cost runs);
  this acceptance does not change that.
- **W11 overall still NOT CLOSED**: P1-R6-01 is closed via path (a) (PID
  namespace mechanism + regression tests), but whether W11's full
  execution-safety properties are closed is for the R7 final review to
  decide; `release_decision.md` still says NOT CLOSED.
- **P1-R6-01 remaining limitations** (Worker A evidence
  `artifacts/R7/p1_r6_01_fix.md` §Remaining limitations, 9 items, carried
  here in summary): /tmp outside the worktree still readable; named-path
  cover is not a full filesystem (20 targets); no seccomp, no cgroup
  (cgroup measured and not used: `memory.max` missing on this host,
  non-root creation EPERM); NPROC counts host-wide per-uid threads and the
  sandbox needs two forks of its own, so a host near its thread cap cannot
  start a run (setup refusal, not a silent unisolated run); timeout-path
  `stragglers_killed` is timing-dependent (only the no-residual assertion
  is meaningful); degraded hosts still refuse all verification;
  `/etc/crontab` cover still unexercised on this host; the PID-namespace
  guarantee is per run, not per host; the launcher adds one Python
  process per run.
- **P2-R6-02 remaining limitations** (Worker B evidence
  `artifacts/R7/p2_r6_02_fix.md` §9.6): check 20's (a) signal is
  wording-level (the mechanism itself is proven by Worker A's evidence
  and regression tests, not by check 20); `test_recovery.py:221` comment
  still contains a whole-tree phrase (Worker A's file, out of this task's
  scope); W11 overall still NOT CLOSED (see above).
- **Step 13 not run**: the two-provider live probe is covered only by the
  P1-R5-02 exemption (adapter byte-identity + W14 probe evidence,
  $0.0001198), not by a fresh probe. No keys were read in this task.
- Wheel builds are not guaranteed byte-identical across rebuilds; the
  candidate is the wheel actually installed and tested here (sha
  `2887c253…`), not any later rebuild hash.

## 9. Status

The R7 release candidate (`2887c253…`, 127,932 B) passed the full offline
W14 acceptance from a clean venv (12/12 offline steps + 10/10 negative
cases + 0-hit secrets scan), the 20/20 report validator, and the full
297-test suite with no regression. The live-probe step was **not** run
(offline scope; no authorization, no keys) — it is covered by the P1-R5-02
exemption (adapters 5/5 byte-identical to the R6 wheel, hence to the W14
probe-passed wheel, $0.0001198 list-price estimate), not by a fresh probe.
Whether this candidate may be published remains subject to the R7 final
review (`FINAL_VERDICT: PASS` required) — this acceptance alone is not a
publication decision.
