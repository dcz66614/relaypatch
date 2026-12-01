# RelayPatch — runnable offline reference core

RelayPatch explores verified handoffs between heterogeneous agents. This package is a **working offline mechanism demonstration**, using Python's standard library and SQLite. It does not call models, run GPUs, simulate agent intelligence, or claim provider token savings.

The implementation deliberately covers one small task contract: materialize exact top-level JSON fields, then verify that the submitted result equals those fields. The research and product plan surrounding this package describe the broader project.

## Run in under a minute

Requires Python 3.11 or newer. Run from this directory; no install, credentials, database server, or network access is required.

```sh
python -m relaypatch demo
python -m relaypatch verify
python -m unittest discover -s tests -v
```

Windows PowerShell uses the same commands when `python` resolves to Python 3.11+. Alternatively use `py -3.11 -m relaypatch demo` with an installed Python 3.11 interpreter.

To retain a database and a JSON report, use new paths:

```sh
python -m relaypatch demo --db demo.sqlite3 --output demo.json
python -m relaypatch verify --db demo.sqlite3
```

The demo refuses to replace an existing database or output file. `verify --db` opens an existing database read-only. The source tree runs without packaging dependencies; an optional `pip install --no-build-isolation --no-deps .` requires setuptools to already be installed.

A wheel is included in `dist/relaypatch-0.0.1-py3-none-any.whl`. It was built offline and installed into a clean Linux/Python 3.12.14 venv; module and console commands passed from a directory outside the source package. Install the included file with `python -m pip install --no-index --no-deps dist/relaypatch-0.0.1-py3-none-any.whl`. See `validation/package-check.json` for the wheel hash and exact scope.

## What the demo actually does

1. Stores a scoped immutable JSON artifact and updates it with a real SQLite compare-and-swap delta.
2. Rejects a stale delta; fetches the exact current state instead of guessing its contents.
3. Offers a handoff twice and acknowledges it twice, producing one offer and one acknowledgement event.
4. Shows that acknowledgements leave the task `OFFERED`; only an explicit `ready` call creates an execution ticket.
5. Materializes the two exact required fields and verifies the submitted local projection.
6. Rotates the receiver epoch, rejects the old receipt, and prepares the fields again for a new request.
7. Reports canonical JSON representation sizes and measured local elapsed time. Provider usage, invoices, LLM quality and savings remain unmeasured.

`model_calls_performed: 0` describes this offline run. It does **not** mean a future MCP invocation or model-generated acknowledgement is free: control traffic must be generated and consumed by application code to avoid model calls.

## Small Python API

```python
from relaypatch import Store, Runtime
from relaypatch.demo import envelope

store = Store()
ref = store.put("demo", "review-change", {
    "limit_cents": 30000, "status": "approved", "background": "omitted"
})
epoch = store.new_epoch("demo", "review-change", "reviewer")
offer = envelope(ref, epoch)
runtime = Runtime(store)
runtime.offer(offer)
runtime.accept("demo", "review-change", "handoff-1")
delivery = store.materialize(
    "demo", "review-change", "reviewer", epoch,
    "request-1", ref, ["limit_cents", "status"]
)
ticket = runtime.ready("demo", "review-change", "handoff-1", delivery["receipt_digest"])
verdict = runtime.complete(
    "demo", "review-change", "handoff-1", ticket["ticket"], delivery["content"]
)
assert verdict["passed"]
store.close()
```

The local application receives the ticket; the runtime does not execute it. External tools will need their own idempotency and reconciliation. This is not a promise of exactly-once external effects.

## Implemented boundaries

| Area | Implemented behavior |
|---|---|
| JSON | Sorted UTF-8 keys, no duplicate keys on decoding, floats/NaN forbidden, bounded nesting/size, safe-range integers |
| Artifacts | SQLite storage scoped by tenant and task, immutable digest addressing and read-time integrity verification |
| Deltas | Exact top-level set/delete, base digest plus version CAS, no implicit array edits |
| Receipts | Exact fields bound to receiver, epoch, request and source artifact; “available” does not mean “understood” |
| Control | Offer, accept, acknowledgement, task-ready ticket, completion/error and bounded evidence recovery |
| Recovery | Only `missing_required_evidence` allows two repairs followed by one full-context fallback; other failures cannot be relabeled to obtain retries |
| Task intent budget | Default 16 execution tickets per tenant/task, persisted across restart; new handoff IDs share the budget, identical ready replays do not spend it again |
| Native transport | Strict identity compatibility checks; all token/KV/latent execution is explicitly unsupported |
| Accounting | Exact Decimal strings, units separated, provider observations/local measurements/estimates/unknowns separated |
| Audit | Artifact/state/receipt integrity, envelope and event-chain hashes, cost-record hashes |

The JSON profile is **not RFC 8785/JCS**. Strings are not normalized; Unicode composed and decomposed strings remain distinct. Integers lie between `-(2**53-1)` and `2**53-1`. Each object is at most 1 MiB, nesting depth at most 32, collections at most 4096 entries, and targeted field projections at most 256 names. Full-context materialization uses `fields=null`, preserving the whole bounded object without imposing the targeted-projection field count. Represent money as integer minor units or decimal strings; floats are deliberately rejected.

## Scope and limitations

The database is local and caller controlled. Scope checks prevent accidental cross-scope reads through this API; supplied tenant strings are **not authentication**. A future network service must derive scopes from authenticated identities. The package has no remote server, URL fetching, arbitrary shell execution, pickle loading, telemetry or automatic publication.

Hash checks detect inconsistent local records, not a malicious database owner who replaces data and rehashes the entire log. No external anchor or digital signature is implemented. A receipt does not certify that a model understood anything, retained it after compaction, or produced a globally correct answer.

SQLite connections use Python's default thread affinity. Use a separate Store per thread/process. Writes are serialized with `BEGIN IMMEDIATE`; concurrent callers may receive a SQLite busy/timeout error. There is no distributed lease, encryption-at-rest layer, retention sweeper, provider token counter, dollar budget gate, or live invoice integration.

`Runtime(store, max_execution_intents=16)` is trusted host configuration. The first offer fixes that task's limit; changing the constructor later does not reset it. The host must keep child handoffs under the same authoritative task/root identity. Model-controlled creation of new task IDs would defeat a per-task budget. Cross-root causal loop detection and agent-pair progress detection are planned, not implemented.

MCP belongs to planned release **R2**. There is no MCP server, A2A binding, LangGraph adapter, cloud provider adapter, AVP integration, or native GPU backend in this package. `negotiate` distinguishes identity compatibility from implemented/usable capability; `invoke_native` always raises `Unsupported`.

See [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) for exact handoff notes to Muse, verification evidence and differences from the broader design.

## Install & run (offline)

Build the wheel from this directory and install it into a clean virtual
environment. No network, model, GPU or paid service is needed at any
step; the package has no third-party dependencies.

```sh
python -m pip wheel . --no-deps --no-build-isolation -w dist
python -m venv /tmp/relaypatch-venv
/tmp/relaypatch-venv/bin/pip install --no-index dist/relaypatch-*.whl
/tmp/relaypatch-venv/bin/relaypatch --help
/tmp/relaypatch-venv/bin/relaypatch demo
/tmp/relaypatch-venv/bin/relaypatch verify
/tmp/relaypatch-venv/bin/relaypatch demo-full
```

`demo` runs the exact-field handoff; `demo-full` walks one task through
the whole offline path (submit, deliver, 100 duplicate ACKs, a delta
conflict, a session restart, a bounded repair, acceptance and the cost
ledger) and prints a JSON report. `verify` re-checks a database produced
by either demo. The wheel also carries the versioned record definitions
(`contracts/*.json`) and the example reports (`examples/*.json`) under
`<venv>/share/relaypatch`; `demo-full` lists what it found in
`packaged_data`.

Evidence status is **OFFLINE_VERIFIED** only. Model calls, GPU time and
commercial billing are unmeasured or unknown, never zero; the demo
produces no model answers. The equivalent Windows commands were not run
in this environment and are recorded as `NOT_RUN` in
`../artifacts/W07/install_matrix.json`, not guessed as compatible.

R3 status note (2026-11-28): the W12 live3 experiment's formal verdict is
**INCONCLUSIVE** — its cost axis is incomplete (410 runs with unknown cost)
and the release candidate is on hold pending R3; see
`../artifacts/W12/live3.md` and `../artifacts/W14/release_decision.md`.
That does not change the offline demo above: the demo still runs with
0 model calls and reports OFFLINE_VERIFIED, which is an offline-only
statement, not a claim about the live experiment.

R4 status note (2026-11-29): R3 final review returned **FINAL_VERDICT: FAIL**
(public release not approved); the formal experiment stays INCONCLUSIVE and
all existing data are exploratory evidence only. B2's live cache effect is
not established (R4 label: B2_LIVE_CACHE_EFFECT: NOT_ESTABLISHED;
B2_OFFLINE_BYTE_ACCOUNTING: MEASURED — the B1/B2 model payloads are
byte-identical; the difference is only in offline byte accounting).
Fee wording (R5, per GPT R4 §2): $12.1531821 is the recoverable lower bound, not the true
total, which was not fully measured. G3 is split by supplier: 64 OpenAI runs ($1.1534336)
count in the live3 lineage; 21 DeepSeek runs ($0.9289728) belong to live2. Live3 scenario
upper bounds: conditional $14.7016561, strict structural $22.8509746, assumption-free
$26.3923396 (fallback if the split attribution is overturned: $13.5482225 / $21.6975410).
The release candidate is on hold pending R5; the old wheel is not a release candidate.

## License

Apache-2.0. This is original reference code; upstream projects informed the research, and their source code is not bundled or copied into this implementation.
