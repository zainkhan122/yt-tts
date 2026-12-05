#!/usr/bin/env python3
"""CLI compatibility wrapper; cover policy and image checks live in cover_rules.py."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import cover_rules


def validate(cover_path, headline=None):
    problems = cover_rules.validate_image(cover_path, headline=headline)
    if problems:
        print("COVER VALIDATION FAILED:")
        for problem in problems:
            print(f"  - {problem}")
        return False
    print(f"COVER VALIDATION PASSED: {cover_path}")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate a cover image using the canonical cover rules")
    parser.add_argument("cover")
    parser.add_argument("--headline")
    args = parser.parse_args()
    sys.exit(0 if validate(args.cover, args.headline) else 1)
