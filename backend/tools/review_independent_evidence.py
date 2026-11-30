"""Offline read-only MT5 evidence inventory CLI; never approves data."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.independent_evidence import inventory_evidence


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Private JSON manifest (not committed)")
    args = parser.parse_args()
    try:
        report = inventory_evidence(args.manifest)
    except (OSError, ValueError, TypeError, KeyError):
        print(json.dumps({
            "kind": "quantflow.phase_1_19_independent_evidence_inventory",
            "status": "INVALID_OR_UNREADABLE_EVIDENCE",
            "accepted_for_research": False,
            "database_import_authorized": False,
        }, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0 if all(item["digest_matches_claim"] for item in report["items"]) else 2


if __name__ == "__main__":
    raise SystemExit(main())
