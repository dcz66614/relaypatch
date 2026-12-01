"""Bounded repair and recovery (W11).

Drives the 03_TECHNICAL_SPEC.md §10 error policy deterministically:

- missing_required_evidence: at most 2 targeted repairs, then at most
  1 full-context fallback, and only when the caller authorizes it and
  the contract allows it. Each targeted repair claims one ticket from
  the root repair budget (W04) when a store is bound.
- 401 / 403 / budget_exceeded / isolation_violation /
  schema_hash_mismatch: blocking. The run stops at once, with no retry,
  no fallback, and no change of message format.
- 429 / timeout / 5xx: transport retries are bounded (default 3),
  respect Retry-After, the deadline, and the remaining budget. A
  possibly-submitted attempt whose side effect is unknown is verified
  before any repeat — a side-effecting step is never repeated blindly.
- A failed attempt that is not missing evidence is terminal: the run
  fails with its reason, and the trace is kept.

The runner calls no model. ``model_calls_performed`` is 0 in every
record it returns. The attempt, repair, fallback and side-effect
check are caller-supplied callables; the runner owns only the policy.
"""
from __future__ import annotations

import time
from decimal import Decimal
from typing import Any, Callable

from ..canonical import RelayError
from ..control import claim_root_repair

BLOCKING_ERRORS = frozenset({
    "authentication_error", "authorization_error", "budget_exceeded",
    "isolation_violation", "schema_hash_mismatch",
})
RETRYABLE_TRANSPORT = frozenset({"timeout", "rate_limited", "server_error"})
OUTCOMES = frozenset({"pass", "missing_evidence", "transport_error",
                      "blocked", "failed"})


class RecoveryRunner:
    """Run one task's attempts under the bounded-repair policy."""

    def __init__(self, *, max_targeted_repairs: int = 2,
                 max_full_fallback: int = 1, max_transport_retries: int = 3,
                 budget_usd: str | None = None,
                 deadline_seconds: float | None = None,
                 store: Any = None, tenant: str | None = None,
                 root_task_id: str | None = None,
                 clock: Callable[[], float] = time.monotonic,
                 wait: Callable[[float], None] = time.sleep):
        if not isinstance(max_targeted_repairs, int) or max_targeted_repairs < 0:
            raise RelayError("max_targeted_repairs must be a non-negative integer")
        if not isinstance(max_full_fallback, int) or max_full_fallback < 0:
            raise RelayError("max_full_fallback must be a non-negative integer")
        if not isinstance(max_transport_retries, int) or max_transport_retries < 0:
            raise RelayError("max_transport_retries must be a non-negative integer")
        self.max_targeted_repairs = max_targeted_repairs
        self.max_full_fallback = max_full_fallback
        self.max_transport_retries = max_transport_retries
        self.budget = Decimal(budget_usd) if budget_usd is not None else None
        if self.budget is not None and self.budget < 0:
            raise RelayError("budget_usd must be non-negative")
        self.deadline = deadline_seconds
        self.store = store
        self.tenant = tenant
        self.root_task_id = root_task_id
        self._clock = clock
        self._wait = wait

    def run(self, attempt: Callable[[], dict[str, Any]],
            repair: Callable[[list[str], int], dict[str, Any]] | None = None,
            fallback: Callable[[], dict[str, Any]] | None = None,
            verify_side_effect: Callable[[], bool] | None = None,
            allow_full_fallback: bool = False) -> dict[str, Any]:
        """Drive attempts until pass, failure, or a blocking error.

        ``attempt`` returns {"outcome": ...} plus, per outcome:
        pass: nothing more; missing_evidence: {"missing": [names]};
        transport_error: {"error": code, "retry_after_seconds": float|None,
        "submitted": bool, "cost_usd": str|None}; blocked: {"error": code};
        failed: {"reason": str}.
        """
        start = self._clock()
        trace: list[dict[str, Any]] = []
        targeted_repairs = 0
        full_fallbacks = 0
        transport_retries = 0
        attempts = 0
        spent = Decimal("0")
        unknown_costs = 0
        step = 0

        def log(kind: str, detail: dict[str, Any]) -> None:
            nonlocal step
            step += 1
            trace.append({"step": step, "kind": kind, "detail": detail,
                          "elapsed_seconds": round(self._clock() - start, 6)})

        def claim_repair() -> None:
            if self.store is None:
                return
            try:
                claim_root_repair(self.store, self.tenant, self.root_task_id)
            except RelayError as exc:
                raise RelayError("root repair budget exceeded") from exc

        current = attempt
        while True:
            call_start = self._clock()
            result = current()
            attempts += 1
            log("attempt", {"outcome": result.get("outcome"),
                            "elapsed_seconds": round(self._clock() - call_start, 6)})
            if not isinstance(result, dict) or result.get("outcome") not in OUTCOMES:
                raise RelayError("attempt must return a known outcome")
            outcome = result["outcome"]
            if outcome == "pass":
                return self._record("pass", None, trace, targeted_repairs,
                                    full_fallbacks, transport_retries,
                                    spent, unknown_costs)
            if outcome == "blocked":
                error = result.get("error", "blocked")
                log("blocked", {"error": error})
                return self._record("blocked", str(error), trace,
                                    targeted_repairs, full_fallbacks,
                                    transport_retries, spent, unknown_costs)
            if outcome == "failed":
                reason = str(result.get("reason", "attempt failed"))
                log("failed", {"reason": reason})
                return self._record("failed", reason, trace, targeted_repairs,
                                    full_fallbacks, transport_retries,
                                    spent, unknown_costs)
            if outcome == "missing_evidence":
                missing = result.get("missing", [])
                if not isinstance(missing, list):
                    raise RelayError("missing evidence must be a list")
                if targeted_repairs < self.max_targeted_repairs \
                        and repair is not None:
                    try:
                        claim_repair()
                    except RelayError as exc:
                        log("blocked", {"error": str(exc)})
                        return self._record("blocked", str(exc), trace,
                                            targeted_repairs, full_fallbacks,
                                            transport_retries, spent, unknown_costs)
                    targeted_repairs += 1
                    try:
                        repaired = repair(list(missing), targeted_repairs)
                    except RelayError as exc:
                        log("failed", {"reason": "repair failed: " + str(exc)})
                        return self._record("failed", "repair failed: " + str(exc),
                                            trace, targeted_repairs,
                                            full_fallbacks, transport_retries,
                                            spent, unknown_costs)
                    log("targeted_repair", {"repair": targeted_repairs,
                                            "missing": missing,
                                            "repaired": repaired})
                    current = attempt
                    continue
                if full_fallbacks < self.max_full_fallback and allow_full_fallback \
                        and fallback is not None:
                    full_fallbacks += 1
                    try:
                        fallback_result = fallback()
                    except RelayError as exc:
                        log("failed", {"reason": "fallback failed: " + str(exc)})
                        return self._record("failed", "fallback failed: " + str(exc),
                                            trace, targeted_repairs,
                                            full_fallbacks, transport_retries,
                                            spent, unknown_costs)
                    log("full_fallback", {"fallback": full_fallbacks,
                                          "result": fallback_result})
                    current = lambda: fallback_result  # noqa: E731 - one-shot replay
                    continue
                reason = "full_fallback_not_authorized" \
                    if not allow_full_fallback or fallback is None \
                    else "repair_budget_exhausted"
                log("failed", {"reason": reason, "missing": missing})
                return self._record("failed", reason, trace, targeted_repairs,
                                    full_fallbacks, transport_retries,
                                    spent, unknown_costs)
            # transport_error
            error = result.get("error", "timeout")
            if error in BLOCKING_ERRORS:
                log("blocked", {"error": error})
                return self._record("blocked", str(error), trace,
                                    targeted_repairs, full_fallbacks,
                                    transport_retries, spent, unknown_costs)
            if error not in RETRYABLE_TRANSPORT:
                log("failed", {"reason": "unretryable transport error: " + str(error)})
                return self._record("failed",
                                    "unretryable transport error: " + str(error),
                                    trace, targeted_repairs, full_fallbacks,
                                    transport_retries, spent, unknown_costs)
            cost = result.get("cost_usd")
            if cost is None:
                unknown_costs += 1
            else:
                spent += Decimal(str(cost))
            if result.get("submitted") is True:
                if verify_side_effect is None:
                    log("blocked", {"error": "unknown_side_effect"})
                    return self._record("blocked", "unknown_side_effect", trace,
                                        targeted_repairs, full_fallbacks,
                                        transport_retries, spent, unknown_costs)
                confirmed = verify_side_effect()
                log("side_effect_check", {"confirmed": bool(confirmed)})
                if not confirmed:
                    log("blocked", {"error": "unknown_side_effect"})
                    return self._record("blocked", "unknown_side_effect", trace,
                                        targeted_repairs, full_fallbacks,
                                        transport_retries, spent, unknown_costs)
            if transport_retries >= self.max_transport_retries:
                log("failed", {"reason": "transport_retry_budget_exhausted"})
                return self._record("failed", "transport_retry_budget_exhausted",
                                    trace, targeted_repairs, full_fallbacks,
                                    transport_retries, spent, unknown_costs)
            if self.deadline is not None and self._clock() - start > self.deadline:
                log("failed", {"reason": "deadline_exceeded"})
                return self._record("failed", "deadline_exceeded", trace,
                                    targeted_repairs, full_fallbacks,
                                    transport_retries, spent, unknown_costs)
            if self.budget is not None and spent >= self.budget:
                log("blocked", {"error": "budget_exceeded"})
                return self._record("blocked", "budget_exceeded", trace,
                                    targeted_repairs, full_fallbacks,
                                    transport_retries, spent, unknown_costs)
            retry_after = result.get("retry_after_seconds")
            if retry_after is not None:
                try:
                    wait_seconds = float(retry_after)
                except (TypeError, ValueError) as exc:
                    raise RelayError("retry_after_seconds must be a number") from exc
                if wait_seconds < 0:
                    raise RelayError("retry_after_seconds must be non-negative")
                log("transport_retry", {"error": error,
                                        "retry_after_seconds": wait_seconds,
                                        "retry": transport_retries + 1})
                self._wait(wait_seconds)
            else:
                log("transport_retry", {"error": error,
                                        "retry_after_seconds": None,
                                        "retry": transport_retries + 1})
            transport_retries += 1
            current = attempt

    @staticmethod
    def _record(status: str, reason: str | None, trace: list[dict[str, Any]],
                targeted_repairs: int, full_fallbacks: int,
                transport_retries: int, spent: Decimal,
                unknown_costs: int) -> dict[str, Any]:
        attempts = sum(1 for event in trace if event["kind"] == "attempt")
        return {"status": status, "reason": reason, "attempts": attempts,
                "targeted_repairs": targeted_repairs,
                "full_fallbacks": full_fallbacks,
                "transport_retries": transport_retries,
                "spent_usd": format(spent, "f"),
                "unknown_costs": unknown_costs,
                "trace": trace, "model_calls_performed": 0}
