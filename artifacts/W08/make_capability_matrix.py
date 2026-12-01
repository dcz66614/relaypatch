"""Generate artifacts/W08/capability_matrix.json from declared data.

Reads artifacts/W08/declared_capabilities.json (SDK versions and
declared capabilities, each with its official-docs source, as researched
2026-11-23) and builds one capability record per provider through the
registry in relaypatch.adapters.capabilities. The probed column comes
from the same file: openai and deepseek were probed live on 2026-11-25
(artifacts/W09/live_request_evidence.json, digest cited per record);
anthropic and gemini stay empty — no live adapter exists for them and
nothing is claimed as measured. A probed True without evidence is
rejected by the registry by design.
Run once from the handoff root:
    PYTHONPATH=relaypatch python artifacts/W08/make_capability_matrix.py
"""
from __future__ import annotations

import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "relaypatch"))

from relaypatch.adapters.capabilities import capability_record, clear, matrix, register  # noqa: E402

DECLARED = ROOT / "artifacts" / "W08" / "declared_capabilities.json"
OUT = ROOT / "artifacts" / "W08" / "capability_matrix.json"


def main() -> int:
    declared = json.loads(DECLARED.read_text(encoding="utf-8"))
    clear()
    for entry in declared["providers"]:
        register(capability_record(
            entry["provider"], sdk=entry["sdk"], sdk_version=entry["sdk_version"],
            declared=entry["declared"], probed=entry.get("probed", {}),
            probe_evidence=entry.get("probe_evidence"),
            checked_on=declared["checked_on"], source=entry["source"]))
    result = {"schema_version": "relaypatch.handoff/0.1",
              "generated_by": "artifacts/W08/make_capability_matrix.py",
              "checked_on": declared["checked_on"],
              "python": sys.version.split()[0],
              "platform": platform.platform(),
              "model_calls_performed": 0,
              "note": ("Declared capabilities come from each provider's official docs "
                       "(source URL per provider). The probed column is filled only "
                       "for openai and deepseek, from the live probe of 2026-11-25 "
                       "(artifacts/W09/live_request_evidence.json); anthropic and "
                       "gemini stay empty — no live adapter exists for them and "
                       "nothing is claimed as measured. Native flags default to "
                       "false until proven."),
              "providers": matrix()}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
