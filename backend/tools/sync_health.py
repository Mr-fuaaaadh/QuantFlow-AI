"""Read-only receipt-based freshness report for offline MT5 history imports.

Import receipt timestamp is NOT a market-health heartbeat; market closures,
manual collection schedules and source delays must be interpreted by operator.
"""
import argparse
import json
import os
from datetime import datetime, timezone, timedelta

from sqlalchemy import create_engine, func, inspect, select
from sqlalchemy.orm import Session

from app.history_store import DataSource, IngestionEvent


def get_sync_status(engine, *, max_age_hours: int = 24, now=None) -> dict:
    if max_age_hours < 1:
        raise ValueError("max_age_hours must be positive")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() != timedelta(0):
        raise ValueError("now must be UTC-aware")
    with Session(engine) as session:
        sources = session.scalars(select(DataSource)).all()
        if not sources:
            return {"state": "NO_IMPORTS", "latest_receipt": None, "total_receipts": 0}
        if len(sources) > 1:
            return {"state": "SOURCE_CONFLICT", "latest_receipt": None, "total_receipts": 0}
        source = sources[0]
        receipt = session.scalar(
            select(IngestionEvent)
            .where(IngestionEvent.source_id == source.source_id)
            .order_by(IngestionEvent.imported_at.desc())
            .limit(1)
        )
        count = session.scalar(select(func.count()).select_from(IngestionEvent))
        if receipt is None:
            return {"state": "NO_IMPORTS", "source_id": source.source_id,
                    "latest_receipt": None, "total_receipts": count}
        dt = receipt.imported_at
        # SQLite may drop the timezone; the project writes only UTC datetimes.
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age = now - dt
        state = "CLOCK_SKEW" if age < -timedelta(seconds=2) else (
            "STALE_RECEIPTS" if age > timedelta(hours=max_age_hours) else "RECENT_RECEIPT"
        )
        return {"state": state, "source_id": source.source_id,
                "symbol": receipt.symbol, "timeframe": receipt.timeframe,
                "latest_receipt": dt.isoformat(), "total_receipts": count}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-age-hours", type=int, default=24)
    args = parser.parse_args()
    url = os.getenv("QUANTFLOW_HISTORY_DATABASE_URL")
    if not url:
        parser.error("Set QUANTFLOW_HISTORY_DATABASE_URL privately")
    engine = create_engine(url, pool_pre_ping=True)
    try:
        if "mt5_ingestion_events" not in inspect(engine).get_table_names():
            raise RuntimeError("QuantFlow history schema is missing")
        report = get_sync_status(engine, max_age_hours=args.max_age_hours)
        print(json.dumps(report, indent=2))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
