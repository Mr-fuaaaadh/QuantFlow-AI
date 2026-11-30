"""Print a redacted, read-only local Phase 1.11 acceptance evidence report.

Windows CMD from project root:
  cd backend
  python tools/local_data_acceptance.py --file ../data/xauusd_m5_eet_trial_001.json --file ../data/eurusd_m5_eet_trial_001.json

Never reads account credentials, places orders, imports batches, or connects
to the broker/database. A pass is NOT a research acceptance authorization.
"""
import argparse
import json
from pathlib import Path

from app.local_acceptance import inspect_local_files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", action="append", type=Path, required=True,
                        help="private normalized history JSON; sidecar is inferred")
    args = parser.parse_args()
    report = inspect_local_files(args.file)
    print(json.dumps(report, indent=2, sort_keys=True))
    # 0 means *local evidence readable*, not approved for ingest or research.
    return 0 if report["ready_for_operator_evidence_review"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
