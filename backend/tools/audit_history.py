"""Review a private, locally stored MT5 history export without importing it.

Exit codes: 0 = no quality flags, 2 = warnings or errors, 1 = malformed file.
Run from backend/: python tools/audit_history.py /path/to/export.json
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from app.data_quality import assess_batch
from app.history_store import load_batch_file


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--max-export-age-hours", type=float, default=24)
    args = parser.parse_args()
    try:
        batch, _ = load_batch_file(args.file)
        report = assess_batch(batch, max_export_age_hours=args.max_export_age_hours)
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "invalid", "reason": str(exc)}))
        return 1
    print(report.model_dump_json(indent=2))
    return 0 if report.accepted_for_research else 2


if __name__ == "__main__":
    raise SystemExit(main())
