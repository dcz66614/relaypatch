# W08 / W09 live probe — OpenAI + DeepSeek (2026-11-25)

## What ran

Two real providers, probed end to end through the W09
`OpenAICompatibleAdapter` (`relaypatch/relaypatch/adapters/openai_compatible.py`):

- **openai** — model `gpt-4o-mini` (configured), returned `gpt-4o-mini-2024-07-18`
- **deepseek** — model `deepseek-flash` (configured and returned)

Runner: `artifacts/W09/run_live_probe.py` (venv `relaypatch/.venv-probe`,
`openai` SDK 3.57.0, the version frozen in the W08 matrix). Keys were read
from the files Sam uploaded on 2026-11-24, held in memory only for their
own provider run, and never written anywhere: the evidence JSON was
checked for the string `sk-` before being written (0 occurrences) and the
run fails closed if any is found.

Evidence: `artifacts/W09/live_request_evidence.json`,
SHA-256 `98ba215fe90f8280ef456fd4ce98dccb79b9c786ee18c9b719c021a14ce68e57`.
Ledger: `artifacts/W09/probe_costs.sqlite3` (reservation `live-probe`,
USD 1, outcome `unknown_outcome` — held, not released, because the
invoice amount is unknown until the providers bill it).

## Per-provider steps (all five, both providers)

| step | openai | deepseek |
|---|---|---|
| text_completion | `PONG`, request `chatcmpl-EnvW49OQxM1tD3woLuia1G5jIe1pI` | `PONG`, request `9cc905a3-fdf1-40a4-81e4-d922e1ee3415` |
| timeout (0.001 s) | `failed_as_expected`, error `timeout` | `failed_as_expected`, error `timeout` |
| authentication_error (bad key) | `failed_as_expected`, error `authentication_error` | `failed_as_expected`, error `authentication_error` |
| usage_saved | 33 in / 2 out, cached 0, reasoning 0 | 52 in / 3 out, cache miss 52 / hit 0, reasoning 0 |
| structured_result_failure | live `{"word": "PONG"}` parses; `"not json {"` rejected | live `{"word":"PONG"}` parses; `"not json {"` rejected |

Revision: both providers report no weights revision, so
`resolved_revision` is `unknown` and `revision_visibility` is `unknown`
for both — never guessed from the alias or a date, per the W09
acceptance rule.

## Cost (list-price estimate, not an invoice)

- openai: $0.00000615 (33 in × $0.15 + 2 out × $0.60 per 1M tokens)
- deepseek: $0.00001920 (52 in × $0.30 + 3 out × $1.20 per 1M tokens,
  peak rates; the run was at 00:51 UTC, just before the 01:00 peak window)
- **total $0.00002535** against the $1.00 budget cap — about 0.0025% of it.

The estimate is priced from provider-reported usage at list prices
(`money_origin: list_price_estimate`). It is not an invoice.

## What this closes

- **W08** — the probed column is now filled for openai and deepseek
  (text / usage / timeout / model_id True, tools and session None — not
  probed) in `artifacts/W08/capability_matrix.json`, each record citing
  the evidence digest above. Anthropic and gemini stay empty: no live
  adapter exists for them.
- **W09** — two real providers' requests pass end to end; per provider
  at least one success, one timeout, one authentication error, one usage
  saved, one structured-result failure path, each with evidence;
  configured/returned models, request IDs and revision visibility all
  recorded; no keys in logs.

## Honest gaps

- tools and session are declared (docs) but **not probed** for either
  provider; anthropic and gemini have no live adapter at all.
- The cost is an estimate, not an invoice; the $1 reservation stays
  held until the providers bill.
- `gpt-4o-mini` is deprecated and retires 2027-01-14 (replacement:
  GPT-6 Luna); a future re-probe should switch the configured model.
- First attempt (2026-11-24 ~12:55 GMT) failed: the OpenAI call timed
  out after 60 s and the approval card timed out unanswered, so nothing
  was spent and DeepSeek never ran. Retry (2026-11-25 00:51 GMT, after
  Sam tapped "重新跑探测") completed in 18 s. Both provider endpoints
  had answered 401 in under 1 s on a no-key reachability check minutes
  before, so the first timeout was a transient stall, not a dead route.
- The runner hard-coded `checked_on: 2026-11-24` (the date of the first
  attempt); the successful run was 2026-11-25, so the date in the
  evidence file and in the runner was corrected to 2026-11-25 and the
  evidence digest recomputed.

## Re-probe: OpenAI with gpt-6-luna (2026-11-25, Sam's instruction)

After W09 closed, Sam said "openai 用 6luna 测试". The model ID was
verified live against `/v1/models` first (103 models; `gpt-6-luna`
present, distinct from `gpt-5.6-luna`), and list prices were confirmed
from five independent sources against OpenAI's pricing page (latest
quote 2026-11-20): $0.10 input / $0.01 cached / $0.50 output per 1M
tokens, standard short-context rates. `PROBE_MODELS["openai"]` and
`PROBE_PRICES["openai"]` were updated to these values (the W09
gpt-4o-mini evidence file is untouched); offline suite still 133
(132 pass + 1 skipped) on both interpreters.

Runner: `artifacts/W09/run_live_probe_6luna.py` (OpenAI only, budget
$1.00). Evidence: `artifacts/W09/live_request_evidence_openai_6luna.json`,
SHA-256 `95fba7b3d62ec557baaaf63d124d77f1033aab50725dea973e8122effc7e0da0`,
0 occurrences of `sk-`; ledger `artifacts/W09/probe_costs_6luna.sqlite3`
(reservation `live-probe-6luna`, USD 1, `unknown_outcome`, held).

Result, all five steps: text `PONG`, returned model `gpt-6-luna`,
request `chatcmpl-EnvaATvX3MocAEY34kKXdacVeB1Mn`, revision `unknown`;
timeout and 401 failed as expected; usage 32 in / 28 out (cached 0,
reasoning 17); structured `{"word":"PONG"}` parses, malformed input
rejected. Estimated cost **$0.0000172** (list-price estimate, not an
invoice).

Observation: Luna spent 17 reasoning tokens on a one-word reply
(gpt-4o-mini spent 0), so despite cheaper rates this run cost more
than the mini run ($0.0000172 vs $0.00000615) — the billable output
count includes reasoning, which the W06 normalization counts
correctly (`reasoning_included=True`).

## Verification (final state, logs in artifacts/W09/)

- Full test suite: 133 tests, 132 pass + 1 skipped (126 old + 6 new W09
  offline tests + 1 opt-in live-probe integration test, skipped by
  default so the suite never spends money), run on both the system
  interpreter and the probe venv.
- plan / demo (0 model calls) / verify / independent contracts 5/5: all PASS.
- `bootstrap.py` still fails only at `bundle_manifest` for the 3 known
  frozen-manifest mismatches (W00/W01 edits) — expected, not a regression.
