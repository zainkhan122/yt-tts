#!/usr/bin/env python3
"""Request and verify house-voice review handoffs for the four named review drafts."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.voice_review_handoff import run_many

IDS = ["claude-motion-25", "ai-income-25", "paper-motion-25", "free-video-25"]

if __name__ == "__main__":
    raise SystemExit(bool(run_many(IDS, max_workers=4)))
