# RelayPatch R6 — Live Probe Exemption Evidence (P1-R5-02)

Worker C, R6 rework. Scope: byte-for-byte exemption evidence chain for the new
(R5) wheel's adapter modules against the W14 wheel that passed the live probe.
All work offline, zero model calls, no live calls, no keys read, no browser
task, no ChatGPT. Both wheels and all evidence files read-only; nothing
modified. All numbers measured on disk by this worker on 2026-11-29.

GPT R5 requirement (artifacts/R2/gpt_r5_verdict.md §4): to exempt the new
wheel's live probe, "需要证明其适配器模块与此前已通过 live probe 的版本逐字
节一致，并提供能关联到此前实际探针的证据" (prove the adapter modules are
byte-identical to the version that previously passed the live probe, and
provide evidence linkable to the actual earlier probe).

## 1. Wheel identity — SHA256 and size verified on disk

| Wheel | Location | SHA256 (measured) | Size (measured) | Expected | Match |
|---|---|---|---|---|---|
| W14 (probe-passed) | `artifacts/W14/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825` | 103,662 B | `a0c54013…`, 103,662 B | YES |
| R5 (new candidate) | `artifacts/R5/release_candidate/relaypatch-0.0.1-py3-none-any.whl` | `6e1f579a63f7d2fbdb743b595b051e6e966b9c6b2f3e2e12200a36049923d1a7` | 124,292 B | `6e1f579a…`, 124,292 B | YES |

Method: `sha256sum` + `stat` on the wheel files themselves. Both match the
values stated in the task and in `artifacts/R5/release_acceptance.md` §2.
Both wheels unpack to 41 entries each (`zipfile`, read-only extraction to
`/tmp/w14_wheel` and `/tmp/r5_wheel`; the wheels on disk were not modified).

## 2. Adapter modules — per-file SHA256 comparison (byte-for-byte)

Scope: every file under `relaypatch/adapters/` inside each wheel (5 files in
each; no other files exist under that path in either wheel, no `__pycache__`).

| File (`relaypatch/adapters/…`) | Size (W14 / R5) | SHA256 — W14 wheel | SHA256 — R5 wheel | Identical |
|---|---|---|---|---|
| `__init__.py` | 450 B / 450 B | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | `b5049fcd11b0da154cd4482170d2486e512b36f2db73c4dce8d83f2235ce53c7` | YES |
| `base.py` | 7,868 B / 7,868 B | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | `107445f4d8de5394de5a82644f5dfc9632df2ae3e391f41415aafa46ebf1f643` | YES |
| `capabilities.py` | 4,922 B / 4,922 B | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | `46aa7d38fe8e4e45af1b36f38d178efcca0fcca5a7f6e26f8ac7882c0542e3bd` | YES |
| `openai_compatible.py` | 7,596 B / 7,596 B | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | `adc9545e64013f7c56fb84a461bda83ee402f4fbe6f25e4648e2c9ef7956ddf7` | YES |
| `probe.py` | 9,561 B / 9,561 B | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | `56ace795bed9351bd3e0e57da3f478a5173ff74afe107cbe4208102e8b7226c0` | YES |

**Result: 5/5 adapter files byte-identical (same SHA256 and same size).
Zero differing adapter files.**

## 3. Full-wheel comparison — other differences (expected, outside exemption scope)

41 entries in each wheel; 37 identical, 4 differ:

| Entry | W14 SHA256 | R5 SHA256 | Why it differs (expected) |
|---|---|---|---|
| `relaypatch-0.0.1.data/data/share/relaypatch/examples/report.html` | `43490c18b2c26486196077dbe56524d8413bbac1a1a68001feec63dda4fa5a8c` | `95897106b79b0d31148b0610d28b9ca6cad9c867b7ea7deba32c004e59bb896b` | R5 corrected report (INCONCLUSIVE verdict, corrected strict-reading note); the W14 packaged report still stated the wrong PASS verdict. R5 hash matches the frozen disk report in `artifacts/R5/release_acceptance.md` §1. |
| `relaypatch/report.py` | `c9ca8698bc02bb737880b53664fd137f7b8fafd1ad2781dfda7f9aa0acff929e` | `ef7624f40e943460682d14d44afb33915f68518e5ecc8e576a987552b266b5e4` | R5 report-builder fixes (P2-R4-01 targeted fixes). R5 hash matches the frozen source hash in `artifacts/R5/release_acceptance.md` §1. |
| `relaypatch/verification/verifiers.py` | `82c3e7439564a6c967becd26807b178db81488cd05584160e77fb8beaf5daa7f` | `77535d501931530b287c82542548d91748d9a678085fef0907d026cdcc491a48` | R5 W11 isolation work (RLIMITs, mount cover, killpg). R5 hash matches the frozen source hash in `artifacts/R5/release_acceptance.md` §1. |
| `relaypatch-0.0.1.dist-info/RECORD` | `6fe8ed580ede8259fd338bb273eaab24c0cc87836e87a6f121f3296b21661641` | `eebf4027d8ec98e1138e197b275d7f5e7fbeb49f4bbb6609cbf29eacf77a5c09` | Mechanical: RECORD lists the hashes of the other changed files; it must differ when they do. |

No other entry differs. The exemption covers **only the adapter modules**
(§2); the four differences above are outside it and are expected consequences
of the R5 changes, not evidence against the exemption.

## 4. W14 live probe evidence — a real two-provider end-to-end probe

Source: `artifacts/W14/release_candidate/live_probe_evidence.json`
(SHA256 `cb32ed5fa68329f11a81053d96bc114d12cf1949412dc54b82c4e3b824004ee4`,
1,541 B), read on disk.

| Field | Value |
|---|---|
| Experiment | `W14 release-candidate live probe` |
| Providers | `openai gpt-6-luna (direct)`; `deepseek deepseek-flash (official API)` |
| Budget cap | $0.01 |
| Total priced (list-price estimate) | **$0.0001198** (= $0.0000274 OpenAI + $0.0000924 DeepSeek; sum re-checked) |
| Invoice USD | `unknown` (list-price estimate only — not an invoice) |
| OpenAI result | configured `gpt-6-luna`, returned `gpt-6-luna`, provider request id `chatcmpl-EpJcCIy11ABgupM345xKJa7joJeOT`; answer `{"limit_cents": 30000, "status": "approved"}`; `verifier_passed: true`, `ticket_passed: true`; usage 74 in / 40 out / 0 cached / 16 reasoning tokens; $0.0000274; latency 1.687 s; auth-error probe `passed: true`, code `authentication_error` |
| DeepSeek result | configured `deepseek-flash`, returned `deepseek-flash`, provider request id `0a00ad59-3de0-499c-baf9-83fd6e8b830e`; answer `{"limit_cents": 30000, "status": "approved"}`; `verifier_passed: true`, `ticket_passed: true`; usage 116 in / 48 out / 0 cached / 35 reasoning tokens; $0.0000924; latency 0.952 s; auth-error probe `passed: true`, code `authentication_error` |

This is a genuine live probe, not a mock: both providers returned real
provider request IDs, real token usage, and real latency; each leg ran the
full README API flow end to end (put → offer → accept → materialize →
ready), called the provider once with the delivered material, parsed the
structured answer, and completed the ticket with the model's answer; each
leg also probed authentication failure with a bad key and got
`authentication_error` with no retry. Both legs passed verifier and ticket.

## 5. Linkage — the W14 probe ran from the installed W14 wheel

The evidence file alone does not name the wheel. The linkage is established
by the three records below, all read on disk:

1. **`artifacts/W14/release_candidate/install_matrix.json`**
   (SHA256 `207c9c9c48f8c96ec1c05bde97c1a344f547a335161b315d8301effa2b4a6aa4`):
   - `wheel.sha256` = `a0c54013acdacfb751514810aa3f9ce5f278269e0ec502b60362f0366b46a825`,
     `wheel.bytes` = 103,662 — the same wheel verified in §1 above.
   - `venv.pip_show` records `relaypatch 0.0.1` and `openai 3.57.0`
     installed in `/tmp/relaypatch-rc-venv` (Python 3.12.3).
   - Step `clean_venv_install` PASS (wheel install rc=0, openai SDK rc=0);
     step `live_two_provider_end_to_end` PASS (`rc=0`); `live: {"ran": true,
     "exit_code": 0}`; `all_passed: true`.
   - `workdir` = `/tmp/rc-work` (outside the source tree).
2. **`artifacts/W14/accept_release_candidate.stdout`** (line 28):
   `PASS live_two_provider_end_to_end — rc=0`.
3. **`artifacts/W14/run_rc_live_probe.py`** (the script step 13 executes):
   - Its module docstring states it "Runs under the release-candidate venv
     python (installed relaypatch wheel + openai SDK), with its working
     directory outside the source tree, so the probe exercises the shipped
     package, not the checkout."
   - The acceptance script invokes it as `[venv_python,
     run_rc_live_probe.py]` with `cwd=WORKDIR` (`/tmp/rc-work`) and a
     cleaned environment, after the wheel install step.
   - The probe imports `from relaypatch.adapters.base import adapter_config`
     and `from relaypatch.adapters.openai_compatible import
     OpenAICompatibleAdapter, parse_structured` — i.e. the live call path
     (adapter configuration, `complete()`, structured parsing, error
     mapping, usage normalization) executes the adapter modules **from the
     installed wheel**, not from the source checkout.
   - The probe refuses to overwrite an existing evidence file, so the
     on-disk `live_probe_evidence.json` is the output of exactly one probe
     run (the third W14 run; see below).
4. **`artifacts/W14/release_candidate.md`** (W14's own account of the runs):
   the first probe passed at $0.0001388, the second at $0.0001054, and the
   third (the one whose evidence survives on disk) at $0.0001198 — total
   W14 probe spend ≈ $0.00036 across three successful runs, all list-price
   estimates, invoice unknown. The on-disk evidence file's $0.0001198
   matches the third run exactly.

Chain, in one line: W14 wheel `a0c54013…` → installed into a clean venv
(`install_matrix.json`) → step 13 ran `run_rc_live_probe.py` under that venv
outside the source tree → the probe's adapter imports resolved to the
installed wheel → it produced `live_probe_evidence.json` ($0.0001198, both
providers passed) → that wheel's adapter modules are byte-identical to the
R5 wheel's adapter modules (§2).

## 6. Exemption conclusion — ESTABLISHED

- Adapter byte-identity: **5/5 files identical** (§2) — the GPT R5
  requirement's first half is met in full.
- Linkage to a real probe: **established** (§4–§5) — the W14 probe was a
  real two-provider live end-to-end run ($0.0001198, both providers
  `verifier_passed` and `ticket_passed`, both auth-error probes passed),
  executed from the installed W14 wheel.
- Inference (as GPT required): the adapter modules did not change between
  the W14 wheel and the R5 wheel, so the W14 live probe exercised the same
  adapter code — same `OpenAICompatibleAdapter.complete()`, same
  `parse_structured`, same `adapter_config`, same error mapping and usage
  normalization — that ships in the R5 wheel. The W14 live probe therefore
  covers the R5 wheel's adapter path, and a fresh live probe of the R5 wheel
  would re-exercise byte-identical adapter code against the same providers.
- **P1-R5-02 exemption: ESTABLISHED for the adapter modules. No new live
  probe is needed to validate the adapter path of the R5 wheel.**

## 7. Remaining limitations (stated honestly)

1. **Exemption scope is adapters only.** It does not exempt the rest of the
   R5 wheel: `report.py` and `verifiers.py` changed in R5 (§3), and the
   packaged `report.html` changed with them. Those changes are covered by
   the R5 offline acceptance (12/12 steps, 10/10 negative cases, 276 tests),
   not by this exemption.
2. **The probe's verifier is not byte-identical.** The probe used
   `StructuredVerifier.verify` from `verifiers.py`, which changed between
   W14 and R5 (W11 work). The live call path (adapters) is identical, but
   the R5 verifier code itself was not the code that ran in the W14 probe.
   The R5 verifier is validated offline (276-test suite, 10/10 negative
   cases in `artifacts/R5/release_acceptance.md` §3.1/§6).
3. **Invoice cost remains unknown.** The $0.0001198 is a list-price
   estimate; `invoice_usd` is `unknown` in the evidence file. The exemption
   says nothing about real invoiced cost.
4. **No re-run was performed in this task.** No live probe was run for R6;
   this file is an evidence-chain argument, not a new probe result. If the
   reviewer requires a fresh live run of the R5 wheel itself (rather than
   accepting byte-identity coverage), that run still needs authorization and
   keys and is a decision for the main chat / Sam.
5. **This exemption does not touch the other R5 blockers.** P1-R5-01
   (report reason wording) and W11 full execution safety remain open per
   the R5 verdict; this file addresses P1-R5-02 (W14_STEP_13) only.

## 8. Method note

- Wheels unpacked read-only via `zipfile` to `/tmp/w14_wheel` and
  `/tmp/r5_wheel`; per-file SHA256 computed from the extracted bytes and
  cross-checked against a full 41-entry zip-content hash comparison
  (37 identical, 4 differ — §3).
- No wheel, evidence file, or any other file was modified. Root
  `MANIFEST.sha256` was not touched. No live call, no key read, no model
  call, no browser task, no GitHub upload.
- Only file written by this task: this file,
  `artifacts/R6/live_probe_exemption.md`.
