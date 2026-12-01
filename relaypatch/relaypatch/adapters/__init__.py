"""Provider adapter base contract, capability registry and probe gates."""
from __future__ import annotations

from .base import BaseAdapter, adapter_config, map_error, normalize_response, validate_request
from .capabilities import capability_record, clear, get, matrix, register

__all__ = ["BaseAdapter", "adapter_config", "capability_record", "clear", "get",
           "map_error", "matrix", "normalize_response", "register", "validate_request"]
