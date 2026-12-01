"""W14: core negative cases from the installed wheel (offline, no spend).

Runs under the release-candidate venv python, with its working directory
outside the source tree, so the cases exercise the shipped package.

Cases (all must fail closed with a named RelayError, or with a failed
verdict where the contract says so):
 1. validate_request with a missing key
 2. adapter_config for an unknown provider
 3. error mapping: 401 -> authentication_error (no retry), 429 -> rate_limited
 4. stale delta (same base version applied twice)
 5. stale receiver epoch (old receipt after epoch rotation)
 6. duplicate offer / duplicate ack (idempotent, no extra side effects)
 7. complete with a wrong answer (verdict passed False, never an exception)
 8. unknown model revision stays "unknown"
 9. invoke_native always raises Unsupported

Writes artifacts/W14/release_candidate/negative_cases.json.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path("/home/hatch/workspace/relaypatch-handoff/RelayPatch_Muse_Handoff")
OUT = ROOT / "artifacts" / "R15" / "release_candidate" / "negative_cases.json"


def main() -> int:
    from relaypatch import RelayError, Runtime, Store, Unsupported
    from relaypatch.adapters.base import (
        adapter_config, map_error, normalize_response, validate_request,
    )
    from relaypatch.capabilities import invoke_native
    from relaypatch.demo import envelope

    cases: list[dict] = []

    def record(name: str, passed: bool, detail: str = "") -> None:
        cases.append({"case": name, "passed": bool(passed), "detail": detail})

    # 1. Missing request key.
    try:
        validate_request({"system_prompt": "x", "user_evidence": "y"})
        record("validate_request_missing_model", False, "no error raised")
    except RelayError as exc:
        record("validate_request_missing_model", True, str(exc))

    # 2. Unknown provider.
    try:
        adapter_config("no_such_provider", "model-x")
        record("adapter_config_unknown_provider", False, "no error raised")
    except RelayError as exc:
        record("adapter_config_unknown_provider", True, str(exc))

    # 3. Error mapping.
    err401 = map_error(401, "bad key")
    err429 = map_error(429, "slow down")
    record("map_error_401_authentication_no_retry",
           err401["code"] == "authentication_error"
           and err401["retry_allowed"] is False, str(err401["code"]))
    record("map_error_429_rate_limited_retry",
           err429["code"] == "rate_limited"
           and err429["retry_allowed"] is True, str(err429["code"]))

    # 4-7. Store/Runtime negative paths (demo.py shapes).
    store = Store()
    try:
        runtime = Runtime(store)
        initial = {"limit_cents": 30000, "status": "pending",
                   "revision_note": "draft"}
        state = store.create_state("rc", "neg", "document", initial)
        current = store.apply_delta("rc", "neg", "document", state["version"],
                                    state["digest"], {"status": "approved"},
                                    ["revision_note"])
        try:
            store.apply_delta("rc", "neg", "document", state["version"],
                              state["digest"], {"status": "bad-stale-write"}, [])
            record("stale_delta_rejected", False, "no error raised")
        except RelayError as exc:
            record("stale_delta_rejected", True, str(exc))

        epoch = store.new_epoch("rc", "neg", "reviewer")
        env = envelope(current["digest"], epoch, "neg-handoff-1", "neg-request-1")
        env["tenant"], env["task"] = "rc", "neg"
        runtime.offer(env)
        runtime.offer(env)  # Duplicate offer: no extra side effect.
        runtime.ack("rc", "neg", "neg-handoff-1", "delivery-1")
        runtime.ack("rc", "neg", "neg-handoff-1", "delivery-1")
        after_ack = runtime.status("rc", "neg", "neg-handoff-1")
        record("duplicate_offer_ack_idempotent",
               after_ack["state"] == "OFFERED",
               f"state={after_ack['state']}")
        runtime.accept("rc", "neg", "neg-handoff-1")
        delivery = store.materialize("rc", "neg", "reviewer", epoch,
                                     "neg-request-1", current["digest"],
                                     ["limit_cents", "status"])
        ticket = runtime.ready("rc", "neg", "neg-handoff-1",
                               delivery["receipt_digest"])
        wrong = dict(delivery["content"])
        wrong["status"] = "denied"
        verdict = runtime.complete("rc", "neg", "neg-handoff-1",
                                   ticket["ticket"], wrong)
        record("complete_wrong_answer_fails_closed",
               verdict["passed"] is False,
               f"passed={verdict['passed']}")

        # 5. Stale receiver epoch: the old receipt is rejected.
        store.new_epoch("rc", "neg", "reviewer")
        try:
            store.receipt("rc", "neg", delivery["receipt_digest"])
            record("stale_receiver_epoch_rejected", False, "no error raised")
        except RelayError as exc:
            record("stale_receiver_epoch_rejected", True, str(exc))
    finally:
        store.close()

    # 8. Unknown model revision stays "unknown".
    rec = normalize_response(
        {"text": "{}", "usage": {"input_tokens": 1, "output_tokens": 1,
                                 "cached_tokens": 0, "reasoning_tokens": 0},
         "returned_model": "m", "provider_request_id": "r",
         "resolved_revision": None},
        provider="openai", configured_model="gpt-6-luna")
    record("unknown_revision_stays_unknown",
           rec["resolved_revision"] == "unknown"
           and rec["revision_visibility"] == "unknown",
           rec["resolved_revision"])

    # 9. Native execution is always Unsupported.
    try:
        invoke_native("kv_cache", {"family": "same"}, {"family": "same"})
        record("invoke_native_unsupported", False, "no error raised")
    except Unsupported as exc:
        record("invoke_native_unsupported", True, str(exc)[:120])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "scope": "core negative cases from the installed wheel (offline)",
        "cases": cases,
        "all_passed": all(c["passed"] for c in cases),
    }, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for case in cases:
        print(("PASS " if case["passed"] else "FAIL ") + case["case"]
              + (f" — {case['detail']}" if case["detail"] else ""))
    print("ALL NEGATIVE CASES PASSED"
          if all(c["passed"] for c in cases) else "SOME NEGATIVE CASES FAILED")
    return 0 if all(c["passed"] for c in cases) else 1


if __name__ == "__main__":
    sys.exit(main())
