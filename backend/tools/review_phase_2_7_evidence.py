"""Offline Phase 2.7 operator checklist. No private evidence is printed.

Run from backend: python tools/review_phase_2_7_evidence.py
Optional: --manifest PATH (Phase 1.19 private evidence manifest)
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from app.independent_evidence import inventory_evidence
from app.real_evidence_review import review_real_evidence


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline read-only evidence blockers; never authorizes data")
    parser.add_argument("--manifest", type=Path, help="Existing local Phase 1.19 manifest outside Git")
    args = parser.parse_args(argv)
    try:
        summary = inventory_evidence(args.manifest) if args.manifest is not None else None
        report = review_real_evidence(inventory=summary)
    except (OSError, ValueError, TypeError, KeyError):
        # Do not print the path, source ID, private JSON or exception text.
        print("EVIDENCE_REVIEW_INPUT_INVALID", file=sys.stderr)
        return 2
    print(json.dumps(asdict(report), sort_keys=True, separators=(",", ":")))
    return 0  # Report generated; NOT evidence approved.


if __name__ == "__main__":
    raise SystemExit(main())
