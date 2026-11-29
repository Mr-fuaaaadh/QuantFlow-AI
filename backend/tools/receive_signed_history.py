"""Operator-run receiver for signed DEMO history files. No network server.

Do not expose this command as an HTTP endpoint. Expects a private directory,
an Alembic-migrated isolated DB and a separately provisioned shared HMAC key.
"""
import argparse
import os
from pathlib import Path

from sqlalchemy import create_engine, inspect, text

from app.sync_package import verify_package
from tools.ingest_verified_history import ingest_file


def ingest_signed(
    engine, *, file: Path, manifest: Path, key_file: Path,
    source_id: str, broker_label: str,
):
    verify_package(
        file, manifest, key_file,
        expected_source_id=source_id,
        expected_broker_label=broker_label,
    )
    # Existing import path validates payload again and enforces strict
    # quality policy, source isolation and SHA256 digest idempotency.
    return ingest_file(engine, file, source_id=source_id, broker_label=broker_label)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--broker-label", required=True)
    args = parser.parse_args()
    url = os.getenv("QUANTFLOW_HISTORY_DATABASE_URL")
    if not url:
        parser.error("QUANTFLOW_HISTORY_DATABASE_URL is required")
    engine = create_engine(url, pool_pre_ping=True)
    try:
        if "alembic_version" not in inspect(engine).get_table_names():
            raise RuntimeError("Isolated Alembic-migrated database required")
        with engine.connect() as conn:
            revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        if revision != "0001_history_baseline":
            raise RuntimeError("Schema version is not approved for this CLI")
        result = ingest_signed(
            engine,
            file=args.file, manifest=args.manifest,
            key_file=args.key_file, source_id=args.source_id,
            broker_label=args.broker_label,
        )
        print("Signed history ingestion:", result)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
