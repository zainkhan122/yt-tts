#!/usr/bin/env python3
"""Request and verify the house-voice review handoff for ai-business-action-01."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.voice_review_handoff import run_many

if __name__ == "__main__":
    raise SystemExit(bool(run_many(["ai-business-action-01"], max_workers=1)))
