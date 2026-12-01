"""Console entry point. The command line lives in :mod:`relaypatch.cli`;
this module only forwards to it, so ``python -m relaypatch`` and the
``relaypatch`` console script behave identically."""
from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
