# Contracts — versioned record definitions

Schema version: `relaypatch.handoff/0.1`. Every record carries `schema_version`
and is validated strictly **before** its hash is trusted: unknown fields are
rejected, unknown schema versions are rejected, and a format error is a
different outcome from a digest mismatch (see `canonical.py`).

## Records

| File | Record | Source |
| --- | --- | --- |
| `envelope.json` | Envelope | 03 §4 target message format |
| `artifact_ref.json` | ArtifactRef | 03 §4 `artifact_refs[]`, §7 |
| `task_contract.json` | TaskContract | 03 §5 |
| `receipt.json` | Receipt | 03 §8, store receipt shape |
| `capability.json` | Capability | 03 §11, `capabilities.negotiate` shape |
| `delta.json` | Delta | 03 §7, `delta.apply_delta` (W03) |
| `test_vectors.json` | Cross-implementation test vectors | W01 acceptance |

## Shared rules

- Canonical form: restricted JSON from `canonical.py` — UTF-8, sorted keys,
  `{"a":1}` separators `(",", ":")`, no floats, no NaN/Infinity, no duplicate
  keys, no surrogate strings, safe-range integers (`-(2**53-1)` to `2**53-1`),
  at most 1 MiB / depth 32 / 4096 collection entries.
- Digest: `sha256:` + hex of the canonical bytes. Reordering keys does not
  change the digest; changing any protected value does.
- Identifiers match `[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}`. Digests match
  `sha256:[0-9a-f]{64}`. Money is a decimal **string** (finite, >= 0, at most
  30 digits, exponent within ±30), never a float.
- `fields: null` on a Receipt means an explicit full-object materialization,
  not a bounded field projection (see C02). A targeted projection lists at
  most 256 field names.
- A Receipt's `meaning` is always `available_not_understood`: it proves the
  payload was materialized, not that a model understood it.

## Mapping: relaypatch/0 (current runtime) → relaypatch.handoff/0.1

The running code speaks `relaypatch/0` (`runtime.validate_envelope`,
contract `exact_projection/v1`). That protocol is **not** silently renamed
to 0.1: the mapping is explicit, partial, and fail-closed.

| v0.1 field | v0 source | Rule |
| --- | --- | --- |
| `schema_version` | `protocol` | `relaypatch/0` → `relaypatch.handoff/0.1` |
| `event_id` | `handoff_id` | copied verbatim |
| `task_id` | `task` | copied verbatim |
| `idempotency_key` | `idempotency_key` | copied verbatim |
| `contract_ref` | — | **no v0 source**: the caller supplies the digest of the v0.1 TaskContract; a v0 envelope alone cannot produce it |
| `root_task_id`, `lineage_id` | — | **no v0 source**: must be supplied by the trusted host; never derived from `task_id` or `handoff_id` |
| `receiver_epoch` | `epoch` | **not convertible**: v0 `epoch` is a UUID-hex string, v0.1 `receiver_epoch` is an integer; the host supplies the integer epoch |
| `parent_event_id` | — | `null` unless the host supplies a prior event id |
| `kind` | — | v0 has no `kind`; the host supplies one of the §3 kinds |
| `sender_id` / `receiver_id` | `source` / `receiver` | copied verbatim |
| `artifact_refs` | `artifact_digest` | single-element list; `media_type` defaults to `application/json`, `size_bytes` and `logical_version` must be supplied by the host (a digest alone does not state them) |
| `requested_mode` | — | `portable` unless the host supplies another admitted mode |
| `max_repairs` | — | `2`, matching the current bounded-repair policy |

`canonical.envelope_v0_to_v01()` implements exactly this mapping and raises
`RelayError` when any host-supplied field is missing or invalid. There is no
reverse mapping that drops fields: a v0.1 Envelope must never be silently
downgraded to v0.

The same discipline applies to the other records: `receipt_to_v01()` only
adds `schema_version` to a store receipt after re-validating it;
`exact_projection_contract()` builds a v0.1 TaskContract for the current
`exact_projection/v1` validator. Native modes stay `implemented: false` /
`usable: false` in every Capability record until a real backend and an
evaluation record exist.
