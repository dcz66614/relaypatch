# RelayPatch R11 — Release Acceptance (Worker D, 2026-11-29)

Work directory: `~/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff/`.
All work offline, zero model calls, no live probe, no ChatGPT, no browser
task, no API keys read, no GitHub upload, `~/MEMORY.md` untouched,
`tasks/progress.json` and `tasks/NEXT_ACTION.md` untouched,
`artifacts/R1/review_package.md` untouched (Worker E's),
`artifacts/W14/release_decision.md` untouched (Worker C's, already final).
Acceptance run: 2026-11-29 ~19:05–19:18 UTC.

## Status (read first): COMPLETE — 12/12 offline steps passed; step 13 exempted with adapter re-check DONE; unpack, secrets and post-build suite all done in this task

The new R11 wheel was built and passed the 12 offline W14 acceptance
steps from a clean venv (exit 0, `ALL RC CHECKS PASSED` from the adapted
script, `all_passed: true` in `install_matrix.json`), with core negative
cases 10/10. Unlike R10, **nothing was left pending in this task**: the
adapter 5/5 comparison R11 vs R10 (§3.2), the unpack check (§3.3), the
secrets rescan (§3.4) and the post-build full-suite re-run (§5) were all
performed by Worker D in this task — no coordinator completion section
is needed. Whether this candidate may be published remains subject to
the R11 final review (`FINAL_VERDICT: PASS` required) — this acceptance
alone is not a publication decision.

Context: R10 final review FAIL (`FINAL_VERDICT: FAIL`,
`artifacts/R10/gpt_r10_verdict.md`). R11 rework (before this task):
Worker A — IPC namespace isolation (`-i` on both unshare candidates,
`/dev/mqueue` remount; evidence `artifacts/R11/p1_r8_02_ipc_fix.md`)
and residual-scan strict fail-closed (evidence
`artifacts/R11/p1_r8_02_scan_failclosed_fix.md`); Worker B — lease
lifecycle binding (`PR_SET_PDEATHSIG` at three points, 60-second
renewal daemon, stale-rule rewrite, lease directory moved to
`~/.local/share/relaypatch/`; evidence
`artifacts/R11/p1_r8_02_lease_fix.md`); Worker C — /tmp wording
unification (canonical `artifacts/R11/tmpfs_wording_canonical.md`).
`verifiers.py` SHA `2757cb41…`, 3,979 lines, 183,123 B;
`test_recovery.py` SHA `9c72f8fa…`, 4,589 lines, 221,352 B. Pre-build
full suite Ran 336 OK (skipped=2); ExecutionSafetyTests Ran 57 OK
(skipped=1); report validator 20/20. live3 formal conclusion remains
**INCONCLUSIVE**, unchanged.

## 0. Method note: why the W14 script was not run verbatim

`artifacts/W14/accept_release_candidate.py` run as-is would violate the
R11 iron rules: it rebuilds into `relaypatch/dist/` (overwriting the old
wheel file), copies the new wheel over
`artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` (same
filename as the old wheel), and `run_rc_negative_cases.py` overwrites
`artifacts/W14/release_candidate/negative_cases.json`. So the 12 offline
steps were run through adapted copies in `/tmp` (`/tmp/r11_accept.py`,
`/tmp/r11_negative_cases.py`, adapted from the W14 originals — the `/tmp`
R10 copies no longer exist, so the adaptation was redone from the W14
originals) whose changes vs. the W14 originals are path redirections
(verified by `diff -u`, only the hunks below):
`RC_DIR` → `artifacts/R11/release_candidate/`, venv →
`/tmp/relaypatch-rc-venv-r11`, workdir → `/tmp/rc-work-r11`, wheel build
`-w` → `/tmp/r11-wheel-dist` (same
`python3 -m pip wheel . --no-deps --no-build-isolation` command; the new
wheel is globbed from the build dir while `old_wheel_info` is still
captured from `relaypatch/dist/` before the build), negative-cases
script → `/tmp/r11_negative_cases.py` with its output → the R11 dir,
`wheel.file` → the R11 candidate path, `ROOT` set explicitly (the `/tmp`
copies break the original `parents[2]` calculation), and the experiment
label → "R11 release-candidate acceptance". All step logic, assertions,
thresholds and the `openai==3.57.0` SDK install are unchanged. The W14
originals were not edited (hashes re-checked after the run:
`accept_release_candidate.py` `1babf077a…`,
`run_rc_negative_cases.py` `58eeb7f0…`,
`run_rc_live_probe.py` `734e8794…`).

One further change, required by this task (not a path redirection): the
no-live branch of step 13 now records the P1-R5-02 exemption instead of
"--live not passed" — `live: {"ran": false, "exempted": true, "reason":
"live probe exempted per P1-R5-02: adapter modules byte-identical to W14
probe-passed wheel; re-checked R11 vs R10 wheel; see
artifacts/R6/live_probe_exemption.md", "evidence":
"artifacts/R6/live_probe_exemption.md", "probe_cost_usd_list_estimate":
0.0001198}`. Unlike R10, the "re-checked R11 vs R10 wheel" phrase in
that record is **true when written**: the adapter re-check (§3.2) was
performed by Worker D in this same task before this file was finalised.
The step was **not** run and is **not** recorded as PASS; it is recorded
as exempted, with evidence.

One environment note (not a product failure): the `openai==3.57.0` SDK
install in step 3 returned rc=0; no model call and no live call was made.

The `package-check.json` limitation about the live probe is written in
the R11 wording (no live probe ran in R11; exemption per P1-R5-02, with
the adapter re-check explicitly marked DONE in this task) instead of the
inherited "beyond the two-provider live probe" phrasing, which is false
for R11 — same correction R6/R7/R8/R9/R10 made for their rounds. The
limitation was edited after the acceptance script ran (the script
itself writes the generic wording); the wheel hash/size in that file
are the script's own values, untouched by the edit.

## 1. Freeze — current (post-fix) source tree

No git repository exists under the handoff root (`git status` → "not a git
repository"), so the freeze is a file list + SHA256, measured on disk
before the build (all values below were recomputed from disk in this
task, not copied from the task brief; a post-build re-measurement
returned the same values):

| File | SHA256 | Size |
|---|---|---|
| `relaypatch/relaypatch/verification/verifiers.py` | `2757cb4191e9888c7eb3f42b83ed28315044d7d9f259b374644506457a14f3bf` | 183,123 B |
| `relaypatch/tests/test_recovery.py` | `9c72f8fabbf69afc64baa60a9c150c40da819fc93dc37082b693893c1b4b199b` | 221,352 B |
| `relaypatch/relaypatch/report.py` | `9463bdd51c952f7595a69d0f03b7be42a206341ae83813df8cad407778f49d2a` | 56,763 B |
| `artifacts/W13/report.json` | `8a8114d3f687e4ffb9932d56a6eb9fbc58149182f00ac82056a03fd4bf46250c` | 36,310 B |
| `relaypatch/examples/report.html` | `1fd5393f5eb18335999a35084d66da2146b59d112b8ec1339c08f11876fcd609` | 29,271 B |
| `artifacts/W12/live3.md` | `019b3ea6b3e3ce93fa38981c050eeb40200baa98b156a5d1771195dd079912ee` | 36,528 B |
| `artifacts/W13/validate_report.py` | `3dd5bd6e780de63d244a57e934287ff58d412ce01f9b0fc0f01e3aa08363a360` | 25,615 B |
| `artifacts/W13/report_validation.json` | `3e61b3cc2d015d7677ee31745bfd51ea8dc8846bf43a59bcee9dd3fc82e5e7fe` | 3,141 B |
| `artifacts/W14/release_decision.md` | `0b66813925f11e31d3e186d70cbbe91f94358418c39886655bf5a91ae10ef222` | 43,488 B |
| `artifacts/R1/review_package.md` | `c8eed7638107387cace3360185457dba70bab17d6706f19d46c5c3108d8e1586` | 123,114 B |
| `MANIFEST.sha256` (root freeze snapshot) | `d03676156393ae2829108402209f328672046ca079a685bd9b3da087c6a58645` | 9,604 B |

Notes on the freeze values:

- `live3.md` is `019b3ea6…` — the current hash, **not** the R5 value
  `563a37a6…`. It was measured on disk in this task, before and after
  the build (identical).
- `review_package.md` is `c8eed763…` — the current disk hash (the R10
  section is included; the R11 section is Worker E's, not this task's;
  unchanged by this task).
- `release_decision.md` is `0b668139…` — the current disk hash (the R11
  /tmp- wording section by Worker C is included; unchanged by this
  task).
- Root `MANIFEST.sha256` was **not modified** (hash above, unchanged
  before and after this task).
- `verifiers.py` / `test_recovery.py` match the coordinator-verified
  R11 baseline exactly (hashes, line counts 3,979 / 4,589, sizes
  183,123 B / 221,352 B).

Freeze checks performed on disk (pre-build):

- `verifiers.py` contains the R11 mechanisms: `PR_SET_NO_NEW_PRIVS` (9
  occurrences in the packaged wheel, §3.3), both unshare candidates
  with `"-i"` (`_SANDBOX_PREFIX_CANDIDATES`, packaged wheel :774–775),
  `PR_SET_PDEATHSIG` (12 occurrences in the packaged wheel),
  `_SANDBOX_LEASE_RENEW_INTERVAL_SECONDS = 60`,
  `_lease_data_home()` / `sandbox-leases-<uid>`; and **zero** whole-tree
  phrases (`whole-tree` / `whole tree` / `whole_tree` / `完整终止` — 0
  hits, case-insensitive, in both `verifiers.py` and `test_recovery.py`).
- `report.py` contains `CORRECTED_VERDICT_REASON` (3 occurrences) and
  `CORRECTED_STRICT_READING_NOTE` (3 occurrences).
- `artifacts/W13/report.json`: `verdict.verdict == "INCONCLUSIVE"`,
  `verdict.reason` is the corrected fee composition (249 re-attempted jobs
  $0.0196632 + 51 single-call orphans $0.0029822, the two sum to $0.0226454);
  old phrase `first-attempt costs of re-attempted jobs 0.0226454` absent.
- `relaypatch/examples/report.html`: INCONCLUSIVE (5 occurrences), no
  `verdict PASS` string (0 occurrences).
- Validators: `python3 artifacts/W13/validate_report.py` → **20/20 PASS**
  (20 `^PASS` lines, 0 `^FAIL` lines, `ALL CHECKS PASSED`), run before
  and after the build.

## 2. Wheels — old (not candidates) vs. new (R11 candidate)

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
| **New — R11 candidate** | `artifacts/R11/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `ab753a971ea52e88645e4379ee5df90de24e3f5ca1ffa50ceae5338f48351a59` | 160,100 B |

Old-wheel disposition: **not deleted, not overwritten, not renamed, not
masked.** All eight old copies remain byte-identical (same SHA256 before
and after this task; the post-build re-listing matches the pre-build
measurement). The R10 wheel is now labelled SUPERSEDED (its packaged
`verifiers.py` lacks the R11 IPC / lease / scan mechanisms); the W14
copies remain the probe-passed wheels referenced by the P1-R5-02
exemption linkage. The `artifacts/W14/release_candidate/`,
`artifacts/R5/` … `artifacts/R10/release_candidate/` directories are
untouched.

New wheel build: `cd relaypatch && python3 -m pip wheel . --no-deps
--no-build-isolation -w /tmp/r11-wheel-dist` (setuptools 68.1.2, wheel
0.42.0, Python 3.12.3). **The candidate is the wheel the acceptance run
actually built and installed: `ab753a97…`, 160,100 B, 41 entries**
(entry count confirmed by unpack re-check in this task, §3.3).

New candidate manifest: `artifacts/R11/release_candidate/manifest.json`
(new wheel + old wheels + freeze hashes + acceptance pointer; SHA256
`9d6346a3c61568af658b9b838ca67a8943c3f4db6b5145ed5dbfd4ff4b31ced9`,
4,595 B).

## 3. W14 acceptance — 12 offline steps re-run from the installed wheel (+ step 13 exempted, re-check DONE)

Clean venv: `/tmp/relaypatch-rc-venv-r11`, Python 3.12.3; wheel installed with
`pip install --no-index`; `openai==3.57.0` installed per the W14 script
(rc=0; no model call, no live call). Workdir `/tmp/rc-work-r11`
(outside the source tree, `PYTHONPATH` stripped). Command:
`python3 /tmp/r11_accept.py` (no `--live`), exit 0, `ALL RC CHECKS PASSED`.
Full step output is in `artifacts/R11/release_candidate/install_matrix.json`
(`all_passed: true`; SHA256
`8eaaea5e7ea84bf5033fa4df53db3365fd67e91c8aeecd631da2b2f9e022ad48`,
2,718 B).

| # | Step (script name) | Result | Command / output summary |
|---|---|---|---|
| 1 | `pyproject_ships_report_html` | PASS | `pyproject.toml` contains `"examples/*.html"` in data-files. |
| 2 | `rebuild_wheel` | PASS | `python3 -m pip wheel . --no-deps --no-build-isolation -w /tmp/r11-wheel-dist` → `relaypatch-0.0.1-py3-none-any.whl`, 160,100 B, sha256 `ab753a971ea52e88…`; copied to `artifacts/R11/release_candidate/`. |
| 3 | `clean_venv_install` | PASS | Fresh venv `/tmp/relaypatch-rc-venv-r11`, Python 3.12.3; wheel install rc=0, openai SDK 3.57.0 install rc=0 (`pip show` confirms relaypatch 0.0.1 + openai 3.57.0 in the venv). |
| 4 | `console_entrypoint_help` | PASS | `relaypatch --help` from the installed wheel, rc=0. |
| 5 | `installed_demo` | PASS | `relaypatch demo` rc=0, `model_calls_performed=0`, `task_contract_passed=true`. |
| 6 | `installed_demo_full` | PASS | `relaypatch demo-full` rc=0, `status=OFFLINE_VERIFIED`, `model_calls_performed=0`. |
| 7 | `installed_verify` | PASS | `relaypatch verify` rc=0. |
| 8 | `readme_api_hook_runs` | PASS | Python API example extracted verbatim from `README.md` "Small Python API" section, run under the venv python, rc=0. |
| 9 | `packaged_data_ships_contracts_and_report` | PASS | `packaged_data()` from the installed wheel: 7 contracts, 3 examples, incl. `capability.json`, `report.html`, `offline_demo.json`. |
| 10 | `core_negative_cases` | PASS | `run_rc_negative_cases.py` (R11 copy) rc=0 — **10/10** (see §3.1). |
| 11 | `example_config_validates` | PASS | `tasks/config.example.json`: schema version, live budget $0, max single $0, gpu 0, publish/send/telemetry false, decimal budgets — failed: [] (`config_check.json`). |
| 12 | `no_savings_claims` | PASS | Savings sweep: 0 unexpected hits; 9 reviewed honest lines (`savings_sweep.json`). |
| 13 | `live_two_provider_end_to_end` | **EXEMPTED — NOT RUN (re-check DONE)** | No `--live` passed and no live call was made. Per P1-R5-02 (`artifacts/R6/live_probe_exemption.md`) the step is recorded as exempted in `install_matrix.json` with evidence and `probe_cost_usd_list_estimate` 0.0001198. The adapter 5/5 re-check that supports the exemption for the R11 wheel **was performed in this task (§3.2)**. This is an exemption record, **not** a passed live probe. No keys were read. |

**Acceptance conclusion: 12/12 offline steps passed; step 13 exempted
(not run) with its supporting adapter re-check DONE. This is NOT 13/13,
and it is not a publication decision.**

### 3.1 Core negative cases — 10/10

From `artifacts/R11/release_candidate/negative_cases.json`
(`all_passed: true`, SHA256
`e16172717a9e8d39687ff44e7860776409329e614df8cd38320cbe1af5da2fa1`,
read back by plain viewing):
`validate_request_missing_model`,
`adapter_config_unknown_provider`, `map_error_401_authentication_no_retry`
(401 → `authentication_error`, no retry), `map_error_429_rate_limited_retry`
(429 → `rate_limited`, retry allowed), `stale_delta_rejected`,
`duplicate_offer_ack_idempotent` (state `OFFERED`), `complete_wrong_answer_fails_closed`
(`passed=False`), `stale_receiver_epoch_rejected`,
`unknown_revision_stays_unknown`, `invoke_native_unsupported`.

### 3.2 Adapter re-check (R11 vs R10) — DONE, 5/5 identical

Unpacked the R11 wheel read-only to `/tmp/r11-wheel-scan` and the R10
wheel to `/tmp/r10-wheel-scan`; per-file SHA256 compared:

| File (`relaypatch/adapters/…`) | SHA256 — R11 wheel | SHA256 — R10 wheel | Identical |
|---|---|---|---|
| `__init__.py` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | YES |
| `base.py` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | YES |
| `capabilities.py` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | YES |
| `openai_compatible.py` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | YES |
| `probe.py` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | YES |

**Result: 5/5 adapter files byte-identical (same SHA256).** The five
hashes are also exactly the W14 probe-passed values in
`artifacts/R6/live_probe_exemption.md` §2, so the R11 adapters are
byte-identical to the W14 probe-passed wheel directly as well as to R10.
The P1-R5-02 exemption chain remains valid. `manifest.json`
(`live_probe.adapter_recheck`) and `package-check.json` (limitation
wording) record this measured result.

### 3.3 Unpack check — DONE, all byte-identical

Unpacked the R11 wheel read-only to `/tmp/r11-wheel-scan` (41 entries,
confirmed — the entry list is §2's list): packaged `report.html`
SHA256 `1fd5393f…` = disk, INCONCLUSIVE (5 occurrences), no `verdict
PASS` (0 occurrences); packaged `verifiers.py` SHA256 `2757cb41…` =
disk, contains `PR_SET_NO_NEW_PRIVS` (9×), both unshare candidates with
`"-i"` (:774–775), `PR_SET_PDEATHSIG` (12×), whole-tree 0 hits;
packaged `report.py` SHA256 `9463bdd5…` = disk, contains
`CORRECTED_VERDICT_REASON` (3×) and `CORRECTED_STRICT_READING_NOTE`
(3×). Full-wheel R11-vs-R9 entry diff is not the comparison here;
R11-vs-R10 entry diff: only `relaypatch-0.0.1.dist-info/RECORD` and
`relaypatch/verification/verifiers.py` differ; 39 entries identical, no
entries added or removed — exactly as expected, since R11 changed only
`verifiers.py` in shipped code (`test_recovery.py` is not shipped in
the wheel).

### 3.4 Secrets rescan — DONE, 0 true hits

Strict patterns on the unpacked wheel **and** on the R11 candidate
directory (`sk-[A-Za-z0-9_-]{20,}`, `sk-proj-`, `AKIA[0-9A-Z]{16}`,
`ghp_`, `github_pat_`, `BEGIN … PRIVATE KEY`, `xox[baprs]-`,
`sk-ant-`, `AIza`): **0 hits** in both places. Bare `sk-`
occurrences in the unpacked wheel: **12 total, all non-credentials** —
6× `sk-condition` (in `task-condition` identifiers: `report.py` ×3,
`report.html` ×3), 2× `sk-unit` (in `task-unit`: `report.py` ×1,
`report.html` ×1), 2× `sk-a` identifiers
(`contracts/test_vectors.json` ×2), 1× `sk-budget` (in `task-budget`,
`runtime.py` ×1), 1× the `bad_adapter` fixture token in
`adapters/probe.py:129` (20 chars total, 17 after the `sk-` prefix —
below the strict-shape threshold, a test fixture passed as `api_key=`
to `OpenAICompatibleAdapter` in the authentication-error probe step,
never sent anywhere; no live call was made). Same 12-count composition
as R9/R10. No live-probe evidence exists in the R11 candidate dir (no
live run), so the W14 failure mode (provider error text with a masked
test key in evidence files) cannot recur here.

## 4. /tmp wording — unified per the R11 canonical (Worker C)

Per `artifacts/R11/tmpfs_wording_canonical.md` §1 (standard paragraph,
quoted for the /tmp half; the IPC sentence is updated per the dated
note below, as Worker C's own addendum to the IPC evidence file
directs):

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

Two dated updates to the canonical §2(c) table, which was written at
R10 state and is now superseded in part by the R11 fixes (the canonical
file itself is not rewritten here; these are R11 dated notes):

- **IPC sentence in canonical §1**: its "生产启动参数仍为
  `(\"unshare\", \"-m\", \"-n\", \"-p\", \"-f\")`，无 `\"-i\"`，其跨运行隔离
  仍 OPEN，待 R11 Worker A 的 IPC 修复裁定" describes the R10
  production shape. Worker A has now changed both candidates to include
  `"-i"` (packaged wheel :774–775) and added the `/dev/mqueue` remount,
  verified by the §4.1/§4.3 production-path transcripts and the 5 IPC
  regressions (§5). It now reads "fixed by Worker A, pending R11 final
  review裁定" — not OPEN.
- **Canonical §2(c) row "租约目录在 tempdir 下，激进 /tmp 清理可删
  live 租约 — 仍成立"**: superseded by Worker B — the default lease
  directory is now `<XDG_DATA_HOME or ~/.local/share>/relaypatch/
  sandbox-leases-<uid>` (0700, caller-owned, not a tmp-cleaning
  target). The old tempdir lease directories are **not migrated and not
  deleted** (B's stated limitation, §7).
- **Canonical §2(c) row "IPC 跨运行隔离；租约生命周期（无
  `PR_SET_PDEATHSIG`、TTL 3600 s 无续租）；ACL / 目录遍历 / 元数据读取
  失败未严格 fail-closed — 仍 OPEN"**: superseded by Workers A and B
  (see §7 for the residual limitations); whether they close P1-R8-02 is
  for the R11 final review to decide. This unification changes wording
  only; it does not close P1-R8-02, does not change the R10
  `FINAL_VERDICT: FAIL`, and does not change GitHub public upload NOT
  APPROVED.

## 5. Regression check

Full suite **before** the build (baseline, verified in this task):
`cd relaypatch && python3 -m unittest discover -s tests` →
**Ran 336 tests in 92.286s, OK (skipped=2)**. Matches the R11 baseline
(336 = 315 after R9 + 12 new R11 IPC/scan regressions + 9 new R11 lease
regressions). The two `{"status": "ERROR", ...}` JSON lines printed
after the suite are from CLI demo fixtures, not test failures (the suite
reports OK).

Full suite **after** the build (post-build re-run, in this task):
**Ran 336 tests in 95.898s, OK (skipped=2)** — identical count and
result. Report validator re-run after the build: **20 PASS, 0 FAIL,
`ALL CHECKS PASSED`**.

ExecutionSafetyTests, run separately before and after the build:
pre-build **Ran 57 tests in 83.010s, OK (skipped=1)**; post-build
**Ran 57 tests in 86.382s, OK (skipped=1)**.

R11 new regressions, run targeted in this task: IPC/scan 12 →
**Ran 12 tests in 4.867s, OK**; lease 9 →
**Ran 9 tests in 50.447s, OK**.

Retained regressions — all present in `test_recovery.py` and all
passing inside the full suite (Ran 336 OK):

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
- R11 IPC 12 (5 IPC/mqueue + 7 scan fail-closed) and lease 9 — all 21
  test names verified present by grep and run targeted above
  (IPC: `test_ipc_namespace_isolates_posix_mq_and_sysv`,
  `test_ipc_namespaces_differ_for_concurrent_runs`,
  `test_ipc_leak_reproduces_without_ipc_namespace`,
  `test_mqueue_mount_matches_run_ipc_namespace`,
  `test_mqueue_mount_leaks_host_queues_when_remount_disabled`;
  scan: `test_residual_scan_fails_closed_on_acl_reader_error`,
  `test_residual_scan_fails_closed_on_listxattr_error`,
  `test_residual_scan_fails_closed_on_getxattr_error`,
  `test_residual_scan_fails_closed_on_unreadable_directory`,
  `test_residual_scan_fails_closed_on_lstat_error`,
  `test_residual_scan_still_skips_nonexistent_root`,
  `test_run_refuses_when_acl_read_fails`;
  lease: `test_caller_death_kills_sandbox_tree_and_frees_lease`,
  `test_caller_death_without_pdeathsig_leaves_orphan`,
  `test_lease_dir_default_is_outside_tempdir`,
  `test_lease_renewal_keeps_identity_live`,
  `test_lease_expired_while_run_alive_stays_protected`,
  `test_lease_renewal_disabled_allows_takeover`,
  `test_lease_renewal_blocks_takeover_past_original_expiry`,
  `test_lease_dir_deleted_mid_run_is_rebuilt`,
  `test_lease_renewal_refuses_to_clobber_live_foreign_lease`).

No subset-only run was used for the acceptance claim: the full suite
(336) was run twice, end to end.

## 6. Files produced / changed by this task

- **New:** `artifacts/R11/release_candidate/relaypatch-0.0.1-py3-none-any.whl`
  (160,100 B, sha256 `ab753a971ea52e88645e4379ee5df90de24e3f5ca1ffa50ceae5338f48351a59`,
  41 entries),
  `artifacts/R11/release_candidate/{install_matrix.json, negative_cases.json,
  config_check.json, savings_sweep.json, manifest.json}`,
  `artifacts/R11/release_acceptance.md` (this file).
- **Updated:** `relaypatch/validation/package-check.json` (new wheel hash/size;
  `wheel.file` points at the R11 candidate path; limitation reworded to R11 as in §0,
  with the adapter re-check marked DONE; SHA256
  `006e233d8962348d106fbe6d250465d9ce96743a8abd8e8744aa98cd1d44e61d`,
  1,499 B).
- **Untouched (verified by hash before and after):** root `MANIFEST.sha256`
  (`d0367615…`), all eight old wheels (`a0c54013…` ×2, 103,662 B; `6e1f579a…`,
  124,292 B; `f6cb106a…`, 125,927 B; `2887c253…`, 127,932 B; `6e865d4d…`,
  133,312 B; `d33cf1b0…`, 139,415 B; `51d5f394…`, 148,517 B),
  `artifacts/W14/release_candidate/`, `artifacts/R5/release_candidate/`,
  `artifacts/R6/release_candidate/`, `artifacts/R7/release_candidate/`,
  `artifacts/R8/release_candidate/`, `artifacts/R9/release_candidate/` and
  `artifacts/R10/release_candidate/` in full, `artifacts/W12/results/live3_run.json`
  (`2c47f9b3…`), `artifacts/W12/make_live3_results.py` (`77f48658…`),
  `verifiers.py`, `test_recovery.py`, `report.py`, `report.json`,
  `report.html`, `live3.md`, `release_decision.md`, `validate_report.py`,
  `report_validation.json`, `review_package.md`, `tasks/progress.json`,
  `tasks/NEXT_ACTION.md`, and the W14 acceptance scripts
  (`accept_release_candidate.py` `1babf077a…`,
  `run_rc_negative_cases.py` `58eeb7f0…`, `run_rc_live_probe.py`
  `734e8794…`). No source or test file was modified by this task — any
  source problem found during acceptance would have been recorded for
  the coordinator, not fixed here; none was found.

## 7. Remaining limitations (honest record)

- **Python 3.11 and Windows still untested** (carried from R6/R7/R8/R9/R10):
  acceptance ran on Linux x86_64 + Python 3.12.3 only; Python 3.11 and
  Windows are NOT_RUN, not guessed compatible.
- **live3 remains INCONCLUSIVE** (unchanged): cost completeness is a
  necessary condition for PASS and is not met (410 unknown-cost runs);
  this acceptance does not change that.
- **W11 overall still NOT CLOSED**: whether W11's full execution-safety
  properties are closed is for the R11 final review to decide;
  `release_decision.md` still says NOT CLOSED (R10 section, dated
  2026-11-29; R11 section is a /tmp-wording note only).
- **Step 13 not run**: the two-provider live probe is covered only by
  the P1-R5-02 exemption record, whose R11 adapter re-check is DONE
  (§3.2). No keys were read in this task.
- **No per-run cgroup `pids.max`** (R10 legacy limitation, unchanged):
  the per-run cgroup could not be established on this host, so process
  limits rest on the downgraded-uid NPROC mechanism.
- **Worker B residual limitations** (from
  `artifacts/R11/p1_r8_02_lease_fix.md`, stated as-is):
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
    mitigates while the caller lives.
  - **Pipe check fail-open fallback**: if the launcher cannot get the
    parent-death pipe fd (EBADF) or bootstrap failed to create the pipe
    (no env var), the check falls back to a vacuous getppid comparison
    and the run proceeds with PDEATHSIG protection only (same as the old
    code). The fd passing was verified reachable on the real chain.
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
    `_popen_sandbox` calls.
- **Worker A residual limitations** (from
  `artifacts/R11/p1_r8_02_ipc_fix.md`, stated as-is):
  - **IPC measured on kuid-131072, not literal true root** (same
    constructive-argument caveat as B).
  - **System V coverage scope**: the regressions prove isolation for
    POSIX message queues and System V message queues / semaphores /
    shared memory; no claim is made about other isolation properties
    inside nested IPC namespaces.
  - **`/dev/mqueue` remount failure refuses the run** (fail-closed, same
    pattern as the /tmp and /dev/shm mount failures).
  - **Host-namespace legacy IPC objects**: R10-era runs (shared host IPC
    namespace) may have left POSIX queues / System V objects owned by
    sandbox identities (60000–61183) in the host namespace; fixed runs
    cannot touch them, but host `ipcs` / `/dev/mqueue` still show them —
    host manual cleanup (`ipcrm` / `mq_unlink`) or reboot; not run
    allocation logic.
  - Scan fail-closed notes (from
    `artifacts/R11/p1_r8_02_scan_failclosed_fix.md`): a benign TOCTOU
    race (file deleted between `os.walk` listing and `lstat`) is refused
    with no automatic retry — the deliberate cost of fail-closed;
    `_live_ids_in_proc` remains best-effort (unreadable `/proc` entries
    skipped) by design, since a process exiting mid-scan is a routine
    race, not unprovable filesystem state.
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
  `ab753a97…`), not any later rebuild hash.

## 8. Status

The R11 release candidate (`ab753a97…`, 160,100 B, 41 entries) was built
and passed the full offline W14 acceptance from a clean venv (12/12
offline steps + 10/10 negative cases), the 20/20 report validator, the
pre- and post-build 336-test suites with no regression, the 57-test
ExecutionSafetyTests (pre- and post-build), the targeted R11 12 + 9
regressions, the unpack byte-identity checks, the adapter 5/5
comparison, and the secrets rescan with 0 true hits. The live-probe
step was **not** run (offline scope; no authorization, no keys) — it is
recorded as exempted per P1-R5-02, with the R11 adapter re-check DONE
in this task. This is a **complete acceptance**: no resume steps are
outstanding from Worker D. Whether the candidate may be published
remains subject to the R11 final review (`FINAL_VERDICT: PASS`
required) — this acceptance alone is not a publication decision.
