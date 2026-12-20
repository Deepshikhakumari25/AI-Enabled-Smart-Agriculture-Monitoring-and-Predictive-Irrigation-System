import sys
from pathlib import Path

# Make the backend package importable for integration tests.
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
