"""Request-level material delivery (W05).

Built on ``Store.materialize`` (W00), which already proves the worker
holds the exact fields and issues a receipt whose meaning is
``available_not_understood``. This module adds the request layer: which
provider, model revision, session, epoch and request the material went
into, which fragments, and by which method.

Cache hits and not-provided inputs are recorded as different methods:
``cache_hit`` means the provider already held the content and it was not
re-sent; ``not_provided`` means the worker materialized the content but
it was never passed as input. Neither is a submission.

``revalidate`` never says "already delivered, skip it". After a restart,
a truncation, a digest change, a model change or a system-prompt change,
the old record is not reusable and the required material must be
re-injected. The function only reports whether the old record may still
be referenced for this request.
"""
from __future__ import annotations

from typing import Any

from .canonical import RelayError, canonical, identifier
from .session import ensure_session_tables, record_delivery, session_record
from .store import Store


def require_content(store: Store, tenant: str, task: str, artifact_digest: str) -> Any:
    """Return the artifact's content. A receiver holding only the hash
    cannot deliver: it must request or fetch the actual content first."""
    identifier(tenant)
    identifier(task)
    try:
        return store.get(tenant, task, artifact_digest)
    except RelayError as exc:
        raise RelayError("receiver holds only an artifact hash; fetch the actual content before delivery") from exc


def fragments_for(projection: Any, fields: list[str] | None) -> list[dict[str, Any]]:
    """Exact byte ranges of each delivered fragment inside the canonical
    projection bytes. A field's canonical ``"field":value`` pair is a
    contiguous substring of the sorted canonical object, so the range is
    measured, not asserted. A full-context delivery is one fragment over
    the whole object."""
    encoded = canonical(projection)
    if fields is None:
        return [{"field": None, "byte_range": [0, len(encoded)]}]
    fragments = []
    for field in fields:
        pair = canonical({field: projection[field]})
        start = encoded.find(pair[1:-1])
        if start < 0:
            raise RelayError("fragment not found in canonical projection")
        fragments.append({"field": field, "byte_range": [start, start + len(pair) - 2]})
    return fragments


def deliver(store: Store, tenant: str, task: str, receiver: str, epoch: str,
            request_id: str, artifact_digest: str, fields: list[str] | None,
            *, provider: str, model_revision: str, session_id: str,
            delivery: str = "exact_projection",
            system_prompt_digest: str, template_digest: str,
            revision_visibility: str = "provider_reported") -> dict[str, Any]:
    """Deliver material for one request. Proves the stored layer, then the
    materialized layer, then records the submitted layer (or, for
    ``not_provided``, records that the content was materialized but never
    passed as input). ``fields=None`` means full-context delivery; it is
    a separate path from the 256-field exact projection and is not bound
    by that limit."""
    ensure_session_tables(store)
    identifier(tenant)
    identifier(task)
    identifier(receiver)
    identifier(epoch)
    identifier(request_id)
    identifier(session_id)
    if delivery not in ("exact_projection", "full_context", "cache_hit", "not_provided"):
        raise RelayError("unknown delivery method")
    if delivery == "exact_projection" and fields is None:
        raise RelayError("exact projection requires a field list")
    if delivery in ("full_context", "cache_hit") and fields is not None:
        raise RelayError("full-context and cache-hit deliveries carry the whole object")
    require_content(store, tenant, task, artifact_digest)
    selected = None if delivery in ("full_context", "cache_hit") else fields
    materialized = store.materialize(tenant, task, receiver, epoch, request_id,
                                     artifact_digest, selected)
    projection = materialized["content"]
    fragments = fragments_for(projection, None if delivery in ("full_context", "cache_hit") else fields)
    layer = "materialized" if delivery == "not_provided" else "submitted"
    record = session_record(provider=provider, model_revision=model_revision,
                            session_id=session_id, epoch=epoch, request_id=request_id,
                            artifact_digest=artifact_digest, fragments=fragments,
                            delivery=delivery, layer=layer,
                            system_prompt_digest=system_prompt_digest,
                            template_digest=template_digest,
                            revision_visibility=revision_visibility)
    record["receipt_digest"] = materialized["receipt_digest"]
    delivery_digest = record_delivery(store, tenant, task, record)
    return {"delivery_digest": delivery_digest,
            "receipt_digest": materialized["receipt_digest"],
            "layer": layer, "delivery": delivery, "fragments": fragments,
            "content": projection}


def revalidate(store: Store, tenant: str, task: str, delivery_digest: str, *,
               provider: str, model_revision: str, system_prompt_digest: str,
               template_digest: str, epoch: str) -> dict[str, Any]:
    """Check whether an old delivery record may still be referenced for
    a request. Any change in provider, model revision, system prompt,
    template, epoch or artifact makes it unusable; the caller must then
    re-inject the required material. This function never authorizes
    skipping a delivery."""
    from .session import delivery as fetch_delivery

    try:
        record = fetch_delivery(store, tenant, task, delivery_digest)
    except RelayError:
        return {"reusable": False, "reason": "delivery unknown"}
    if record["provider"] != provider:
        return {"reusable": False, "reason": "provider changed"}
    if record["model_revision"] != model_revision:
        return {"reusable": False, "reason": "model revision changed"}
    if record["system_prompt_digest"] != system_prompt_digest:
        return {"reusable": False, "reason": "system prompt changed"}
    if record["template_digest"] != template_digest:
        return {"reusable": False, "reason": "template changed"}
    if record["epoch"] != epoch:
        return {"reusable": False, "reason": "epoch rotated"}
    try:
        require_content(store, tenant, task, record["artifact_digest"])
    except RelayError:
        return {"reusable": False, "reason": "artifact changed or unavailable"}
    return {"reusable": True, "reason": "delivery still valid for this request"}


def lifecycle_matrix(store: Store, tenant: str, task: str, artifact_digest: str) -> dict[str, Any]:
    """The four-layer evidence matrix for one artifact. Each layer is a
    measured fact from the store, not a claim: stored means the artifact
    is in the store; materialized means a receipt exists for it;
    submitted means a delivery with the submitted layer exists;
    continuable means a provider session with a provider-reported
    revision exists for the task."""
    ensure_session_tables(store)
    identifier(tenant)
    identifier(task)
    try:
        require_content(store, tenant, task, artifact_digest)
        stored = True
    except RelayError:
        stored = False
    materialized = False
    submitted = False
    if stored:
        # Receipts are keyed by digest; check each receipt's source digest.
        for (ref,) in store.db.execute(
                "SELECT digest FROM receipts WHERE tenant=? AND task=?", (tenant, task)).fetchall():
            data = store._receipt_data(tenant, task, ref)
            if data["source_digest"] == artifact_digest:
                materialized = True
                break
        deliveries = store.db.execute(
            "SELECT layer FROM deliveries WHERE tenant=? AND task=? AND artifact_digest=?",
            (tenant, task, artifact_digest)).fetchall()
        submitted = any(row["layer"] == "submitted" for row in deliveries)
    continuable = False
    for row in store.db.execute(
            "SELECT revision_visibility FROM provider_sessions WHERE tenant=? AND task=?",
            (tenant, task)).fetchall():
        if row["revision_visibility"] == "provider_reported":
            continuable = True
            break
    return {"artifact_digest": artifact_digest, "stored": stored,
            "materialized": materialized, "submitted": submitted,
            "continuable": continuable,
            "note": "A receipt proves material was available, not that a model understood it."}
