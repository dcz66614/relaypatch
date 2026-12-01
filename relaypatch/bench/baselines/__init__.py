"""Baseline strategies for the W12 bench (04 §3)."""
from .strategies import (
    CONDITIONS,
    NOT_RUN_CONDITIONS,
    UNKNOWN_COSTS,
    UNSUPPORTED_CONDITIONS,
    run_baseline,
)

__all__ = ["CONDITIONS", "NOT_RUN_CONDITIONS", "UNKNOWN_COSTS",
           "UNSUPPORTED_CONDITIONS", "run_baseline"]
