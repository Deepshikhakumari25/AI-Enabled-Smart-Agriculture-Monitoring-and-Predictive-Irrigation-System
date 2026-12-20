"""Validate every JSON asset in the repository (CI-friendly, stdlib only)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXCLUDED = {".git", ".venv", "node_modules", ".pio", ".pytest_cache", "__pycache__"}


def main() -> int:
    files = sorted(
        path
        for path in ROOT.rglob("*.json")
        if not any(part in EXCLUDED for part in path.relative_to(ROOT).parts)
    )
    failures = 0
    for path in files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
            print(f"OK   {path.relative_to(ROOT).as_posix()}")
        except json.JSONDecodeError as exc:
            failures += 1
            print(f"FAIL {path.relative_to(ROOT).as_posix()}: {exc}")
    print(f"\n{len(files) - failures}/{len(files)} JSON files valid")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
