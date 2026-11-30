"""Operator-run, source-bound historical ingestion. No HTTP or broker orders.

Requires a NEW isolated, Alembic-migrated database. Stops if offline data-quality
preflight finds any anomalies. Broker identity is operator asserted, not cryptographic
proof of MT5 origin.
"""
import argparse
import os
from pathlib import Path

from sqlalchemy import create_engine, inspect, text

from app.data_quality import assess_batch
from app.history_store import import_batch, load_batch_file
from app.import_safety import reject_unverified_timestamp_sidecar


def ingest_file(engine, file: Path, *, source_id: str, broker_label: str) -> dict:
    """Validate before any database mutation, then record atomic source receipt."""
    reject_unverified_timestamp_sidecar(file)
    batch, digest = load_batch_file(file)
    quality = assess_batch(batch)
    if not quality.accepted_for_research:
        raise ValueError(
            "Batch failed preflight: " +
            ",".join(sorted({issue.code for issue in quality.issues}))
        )
    return import_batch(
        engine, batch, digest=digest, source_id=source_id, broker_label=broker_label, raw_bytes=file.read_bytes()
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--broker-label", required=True)
    args = parser.parse_args()
    url = os.environ.get("QUANTFLOW_HISTORY_DATABASE_URL")
    if not url:
        parser.error("Set QUANTFLOW_HISTORY_DATABASE_URL privately; no implicit default DB")
    engine = create_engine(url, pool_pre_ping=True)
    try:
        if "alembic_version" not in inspect(engine).get_table_names():
            raise RuntimeError("New isolated database must be migrated with Alembic first")
        with engine.connect() as conn:
            revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        if revision != "0001_history_baseline":
            raise RuntimeError("Unexpected Alembic schema revision; stop and review")
        result = ingest_file(
            engine, args.file, source_id=args.source_id, broker_label=args.broker_label
        )
        print("History ingestion:", result)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
