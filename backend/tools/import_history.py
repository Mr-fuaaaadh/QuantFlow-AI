"""Private, operator-invoked market history importer (NO HTTP ingestion).

Usage:
  python tools/import_history.py --database-url sqlite:///./dev_history.db --init-schema
  python tools/import_history.py --database-url sqlite:///./dev_history.db --file /private/export.json

For PostgreSQL supply a dedicated DATABASE URL from private environment, not
command line, to avoid secrets in shell history. Never expose DB publicly.
"""
import argparse
import os
import sys
from pathlib import Path

from sqlalchemy import create_engine

from app.history_store import import_batch, initialize_schema, load_batch_file
from app.import_safety import reject_unverified_timestamp_sidecar


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", default=None)
    parser.add_argument("--init-schema", action="store_true")
    parser.add_argument("--file", type=Path)
    args = parser.parse_args()
    url = args.database_url or os.environ.get("QUANTFLOW_HISTORY_DATABASE_URL")
    if not url:
        parser.error("Set QUANTFLOW_HISTORY_DATABASE_URL or use local --database-url")
    if args.init_schema == bool(args.file):
        parser.error("Choose exactly one of --init-schema or --file")
    engine = create_engine(url, pool_pre_ping=True)
    try:
        if args.init_schema:
            initialize_schema(engine)
            print("History schema initialized (isolated database only)")
        else:
            reject_unverified_timestamp_sidecar(args.file)
            batch, digest = load_batch_file(args.file)
            result = import_batch(engine, batch, digest=digest, raw_bytes=args.file.read_bytes())
            print("Imported", batch.broker_symbol, batch.timeframe, result)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
