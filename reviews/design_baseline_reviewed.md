> 历史审查快照：此文件保留审查时的原设计，不是当前执行规范。重试分类、费用口径和根预算等已按审查修订；实施以 02、03、04、07 和当前实现状态为准。原环境绝对路径仅作出处记录。

# RelayPatch design baseline 2026-11-21

This is a proposed product, not a new universal latent language. Build a small developer-facing handoff runtime for heterogeneous agent workflows. Research is showing AVP, LeanCTX, ProtocolRouter, and AgentDropoutV2 already cover much of the generic idea. The wedge is deterministic no-model control flow plus contract-specific verified delivery, measured with full task cost and quality.

## Scope of runnable starter

The starter is an offline executable vertical slice, not a mock advertised as cloud or GPU integration. Python >=3.11, standard library only. Project path `/workspace/scratch/00e5870f2e88/deliverable/relaypatch`. Namespace `relaypatch`. CLI `python -m relaypatch demo` and `python -m relaypatch verify`. Unit tests use `unittest`. Dependencies optional later.

Implement real: deterministic canonical JSON hashing (explicit restricted profile; no floats/NaN/unknown implicit fields), immutable tenant/task-scoped artifact storage in SQLite with digest verification; handoff envelope and schema validation; exact safe top-level state deltas with base digest/version compare and swap; receiver session epoch ledger; idempotency replay check that rejects same key/different payload; deterministic task offer/accept/complete/error and ACK handling with bounded retries; need/materialize receipt that is scoped to provider session epoch and request; strict native capability negotiation; cost ledger using Decimal with provider actual vs estimates flagged; offline demo with output verification and useful negative tests.

Do not implement fake network adapters, fake LLM text, fake GPUs, or claim production speedup. Backend stubs must raise explicit unsupported and remain in future integration docs. No paid calls, no external publication. No localhost HTTP service needed: CLI/library first.

## Invariants

1. Control events cannot call a model. Only explicit task-ready transition can schedule execution. Duplicate delivery has zero extra side effects, but do not claim globally exactly-once external tool execution.
2. Artifact presence is not receiver cognition. A receipt means available/materialized, not understood. A new model request must include required exact facts again unless a provider-owned explicit continuation proves carryover; prompt caches may discount computation, not remove billed logical input.
3. Raw token ID exchange requires exact tokenizer revision/hash/template/special-token agreement AND receiving endpoint support. It saves tokenization/serialization, not generation or universal billed tokens.
4. Same-model KV reuse requires exact weights revision, adapter revision, tokenizer/template, positions/RoPE, KV format/dtype, prefix digest and isolation scope. Shape/family equality is never sufficient.
5. Cross-model latent transmission requires a route-specific evaluation record and implementation; starter always rejects it as unimplemented. Backend capability claims alone are not certificates of useful semantic transfer.
6. Costs include sender/receiver model usage, cache writes/reads, projection, retrieval, judge, retries/fallback, CPU/GPU/network. Unknown remains null/unmeasured, never zero. Demo byte counts are wire bytes only.
7. Remote or artifact content is data, never execution authority. No arbitrary URLs, pickle, shell, model-provided instructions as policy. Restore missing data before trying again; at most two repairs and one full-context fallback.
8. Deterministic validators prove scoped output properties only, not global semantic correctness. Frozen evaluation and task-specific quality gates determine routes; no 'semantic lossless' claim.

## Planned product layers

- User interface: one local CLI demo, Python SDK wrap_handoff, later MCP tool set and A2A binding.
- Control: state machine, session epoch, idempotency, acknowledgements, bounded repair.
- Data: content-addressed artifacts, exact deltas, deterministic projection of required fields, size limits and access scope.
- Delivery: portable text/JSON today; raw tokens/KV/native latents later behind capability/evaluation gates.
- Verification: contract predicate and evidence refs before acceptance; quality evidence never inferred from payload length.
- Receipts: per-handoff causal trace, actual usage, estimates separately, replay and comparison.

## First user journey

Research/producer emits a structured change task and evidence. Planner passes handles and exact constraints. Worker materializes what its task needs; ACK does not trigger any model. Reviewer sees exact artifact/version and runs deterministic acceptance. When a receiver restarts, epoch changes and required evidence is reintroduced. Missing base rejects a delta and recovers full current state. Offline replay shows events, rejections and bytes plus measured local duration; no claim of model savings.

## Future real integrations

OpenAI, Anthropic and Gemini portable adapters must be verified with official SDKs and actual usage reports. Model IDs configured, never invented or hardcoded as 'latest'. LangGraph and MCP first; A2A reference binding next; AVP native extension only after strong baselines. No new orchestration framework, agent marketplace, vector database, training platform, blockchain, or model gateway in MVP.
