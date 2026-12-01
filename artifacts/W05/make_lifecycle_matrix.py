"""Generate artifacts/W05/lifecycle_matrix.json from a real run.

Every figure is measured from the run itself: layer booleans, fragment
ranges, delivery digests and revalidation outcomes. No token count, no
cost conversion, no model call. Run once from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W05/make_lifecycle_matrix.py
"""
from __future__ import annotations

import json
import os
import platform
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from relaypatch import RelayError, Store, canonical, digest  # noqa: E402
from relaypatch.materialize import deliver, lifecycle_matrix, revalidate  # noqa: E402
from relaypatch.session import register_provider_session  # noqa: E402

OUT = ROOT / "artifacts" / "W05" / "lifecycle_matrix.json"
SOURCE = {"limit_cents": 30000, "status": "approved"}
SYSTEM_V1 = digest({"system": "v1"})
SYSTEM_V2 = digest({"system": "v2"})
TEMPLATE_V1 = digest({"template": "v1"})
EMPTY_DIGEST = "sha256:44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "lifecycle.db")
        store = Store(path)
        matrix: dict = {"schema_version": "relaypatch.handoff/0.1",
                        "generated_by": "artifacts/W05/make_lifecycle_matrix.py",
                        "python": sys.version.split()[0],
                        "platform": platform.platform(),
                        "model_calls_performed": 0,
                        "note": "All values are measured from this run. A receipt proves material was available, not that a model understood it.",
                        "steps": []}
        # Hash-only receiver: nothing but a digest.
        matrix["steps"].append({"name": "hash_only_receiver",
                               "matrix": lifecycle_matrix(store, "demo", "review-change", EMPTY_DIGEST)})
        # Exact projection of two fields.
        ref = store.put("demo", "review-change", dict(SOURCE))
        epoch = store.new_epoch("demo", "review-change", "reviewer")
        register_provider_session(store, "demo", "review-change", "acme",
                                  "model-2026-01", "s-1", epoch)
        exact = deliver(store, "demo", "review-change", "reviewer", epoch,
                        "request-1", ref, ["limit_cents", "status"],
                        provider="acme", model_revision="model-2026-01",
                        session_id="s-1", system_prompt_digest=SYSTEM_V1,
                        template_digest=TEMPLATE_V1)
        matrix["steps"].append({"name": "exact_projection_delivery",
                               "delivery": exact["delivery"],
                               "layer": exact["layer"],
                               "fragments": exact["fragments"],
                               "receipt_meaning": store.receipt("demo", "review-change",
                                                                exact["receipt_digest"])["meaning"],
                               "matrix": lifecycle_matrix(store, "demo", "review-change", ref)})
        # Cache hit and not-provided are recorded as different methods.
        hit = deliver(store, "demo", "review-change", "reviewer", epoch,
                      "request-2", ref, None, delivery="cache_hit",
                      provider="acme", model_revision="model-2026-01",
                      session_id="s-1", system_prompt_digest=SYSTEM_V1,
                      template_digest=TEMPLATE_V1)
        skipped = deliver(store, "demo", "review-change", "reviewer", epoch,
                          "request-3", ref, ["limit_cents"],
                          delivery="not_provided",
                          provider="acme", model_revision="model-2026-01",
                          session_id="s-1", system_prompt_digest=SYSTEM_V1,
                          template_digest=TEMPLATE_V1)
        matrix["steps"].append({"name": "cache_hit_vs_not_provided",
                               "cache_hit": {"delivery": hit["delivery"], "layer": hit["layer"]},
                               "not_provided": {"delivery": skipped["delivery"], "layer": skipped["layer"]}})
        # 257-field object: projection limit and full-context fallback split.
        big = {f"field-{i:03d}": i for i in range(257)}
        big_ref = store.put("demo", "review-change", big)
        try:
            deliver(store, "demo", "review-change", "reviewer", epoch,
                    "request-4", big_ref, sorted(big),
                    provider="acme", model_revision="model-2026-01",
                    session_id="s-1", system_prompt_digest=SYSTEM_V1,
                    template_digest=TEMPLATE_V1)
            projection_257 = "applied"
        except RelayError as exc:
            projection_257 = str(exc)
        full = deliver(store, "demo", "review-change", "reviewer", epoch,
                       "request-5", big_ref, None, delivery="full_context",
                       provider="acme", model_revision="model-2026-01",
                       session_id="s-1", system_prompt_digest=SYSTEM_V1,
                       template_digest=TEMPLATE_V1)
        matrix["steps"].append({"name": "257_field_object",
                               "exact_projection_outcome": projection_257,
                               "full_context_fragments": full["fragments"],
                               "full_context_size_bytes": len(canonical(big))})
        # Revalidation: same context reusable; any change is not.
        same = {"provider": "acme", "model_revision": "model-2026-01",
                "system_prompt_digest": SYSTEM_V1, "template_digest": TEMPLATE_V1,
                "epoch": epoch}
        matrix["steps"].append({"name": "revalidation",
                               "same_context": revalidate(store, "demo", "review-change",
                                                          exact["delivery_digest"], **same),
                               "system_prompt_changed": revalidate(store, "demo", "review-change",
                                                                   exact["delivery_digest"],
                                                                   **{**same, "system_prompt_digest": SYSTEM_V2}),
                               "epoch_rotated": revalidate(store, "demo", "review-change",
                                                           exact["delivery_digest"],
                                                           **{**same, "epoch": store.new_epoch("demo", "review-change", "reviewer")})})
        # Restart: the delivery and the matrix survive reopening.
        store.close()
        reopened = Store(path)
        try:
            matrix["steps"].append({"name": "restart_persistence",
                                   "revalidation_after_restart": revalidate(
                                       reopened, "demo", "review-change",
                                       exact["delivery_digest"], **same),
                                   "matrix_after_restart": lifecycle_matrix(
                                       reopened, "demo", "review-change", ref)})
        finally:
            reopened.close()
        OUT.write_text(json.dumps(matrix, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(matrix, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
