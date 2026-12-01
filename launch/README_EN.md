# RelayPatch

**Let agents call models for work, while code handles coordination.**

RelayPatch is a small handoff runtime for existing multi-agent workflows. It gives control messages a deterministic path, delivers task-scoped evidence, and records what happened so a handoff can be inspected and replayed.

**Current status: offline reference implementation.** The bundled demo makes no model calls. Live provider adapters, framework integrations, and native token/KV/latent routes still require separate implementation and validation. This repository does not yet establish token or dollar savings.

## Try the offline handoff

From the project source directory in this handoff package, with Python 3.11 or newer:

```bash
cd relaypatch
python -m relaypatch demo
python -m relaypatch verify
```

The demo submits a typed task, materializes selected JSON fields, handles a duplicate acknowledgement, rejects an outdated delta and receiver epoch, and records the result. Its validator checks exact selected fields; it is not a test of general semantic understanding.

The report distinguishes local measurements from unmeasured model costs:

```json
{
  "implemented_path": "portable_json",
  "model_calls_performed": 0,
  "task_contract_passed": true,
  "billing_and_model_tokens": null,
  "provider_savings": null
}
```

A zero-call offline demo proves local behavior. It does not prove that a live workflow will make fewer calls.

## What belongs on a handoff boundary?

| Message or material | Intended handling |
| --- | --- |
| Delivery acknowledgements and status | Update state without asking a model to interpret the notification |
| A real work request | Create an explicit execution intent after its delivery contract is satisfied |
| Files, structured data, and exact constraints | Store immutable versions and deliver the required content |
| Missing or outdated evidence | Repair within a bounded policy, or return a clear incomplete result |
| Usage and retries | Attribute all attempts to their task, preserving actual, estimated, and missing values |

An artifact on disk is not knowledge in a model. Required information must reach the current request, or a verified provider continuation must carry it forward.

## Start with one edge

The intended integration is one explicit handoff edge in a workflow you already own. RelayPatch does not replace your agent framework, model gateway, tools, or IDE.

Its value is conditional. If your current framework already handles acknowledgements in code and delivers precise task artifacts, there may be no call-count saving. The project must then earn its place through recovery, delivery checks, or useful diagnostics.

Only traffic routed through a verified adapter can be controlled. An MCP server by itself cannot suppress a host's internal model calls.

## Capability status

| Area | Current scope |
| --- | --- |
| Local control and exact-field delivery | Offline starter; see implementation status and validation report |
| Cloud model calls and provider usage | Planned; no live integration claim |
| LangGraph, MCP, and A2A adapters | Planned; support must be verified per host and version |
| Raw token IDs, KV transfer, and cross-model latents | Research extensions; unavailable in the starter |
| End-to-end savings and quality comparison | Unmeasured; requires controlled live experiments |

## Measure complete tasks

Compare against a disciplined short-text or JSON handoff, the framework's native path, and a single-agent workflow where appropriate. Include retrieval, failed attempts, repairs, fallback, cached input, and latency. Publish negative results.

The project is useful only if the complete workflow improves. Shorter payloads alone do not establish lower bills.

See the accompanying project proposal, technical specification, evaluation protocol, and implementation status before treating this starter as a production integration.

---

**Publication note:** This is prepared README copy for the project. The current task has not published a repository, package, benchmark claim, or launch announcement. Replace this note only when an authorized release actually occurs.

