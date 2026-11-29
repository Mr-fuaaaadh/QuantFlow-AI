"""Read-only, redacted acceptance report against an isolated history database.

SELECT-only, no migrations, inserts, broker calls or network listeners.
Use only after a dedicated isolated QuantFlow DB has been provisioned.
"""
import argparse
import json
import os
import re
from pathlib import Path

from sqlalchemy import create_engine, func, inspect, select, text
from sqlalchemy.orm import Session

from app.history_store import DataSource, ImportBatch, IngestionEvent, StoredBar, StoredTick


def report(engine, *, expected_source: str, digest: str) -> dict:
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("digest must be 64 lowercase hexadecimal characters")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}", expected_source):
        raise ValueError("invalid source identifier")
    result = {
        "kind": "quantflow.history_acceptance",
        "schema_version": 1,
        "schema_ok": False,
        "source_ok": False,
        "receipt_ok": False,
        "duplicate_receipt_count": 0,
        "history_rows_for_symbol": None,
        "status": "FAIL",
        "writes_performed": False,
        "approved_for_trading": False,
    }
    required = {
        "alembic_version", "mt5_data_sources", "mt5_history_imports",
        "mt5_ingestion_events", "mt5_history_bars", "mt5_history_ticks",
    }
    if not required.issubset(set(inspect(engine).get_table_names())):
        return result
    with engine.connect() as con:
        version = con.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
    if version != ["0001_history_baseline"]:
        return result
    result["schema_ok"] = True
    with Session(engine) as session:
        sources = session.scalars(select(DataSource)).all()
        result["source_ok"] = len(sources) == 1 and sources[0].source_id == expected_source
        receipts = session.scalars(select(IngestionEvent).where(IngestionEvent.digest == digest)).all()
        imports = session.scalars(select(ImportBatch).where(ImportBatch.digest == digest)).all()
        result["duplicate_receipt_count"] = len(receipts)
        result["receipt_ok"] = (
            len(receipts) == 1 and len(imports) == 1
            and receipts[0].source_id == expected_source
            and receipts[0].symbol == imports[0].symbol
            and receipts[0].timeframe == imports[0].timeframe
            and receipts[0].inserted == imports[0].inserted
        )
        if result["receipt_ok"]:
            event = receipts[0]
            rows = session.scalar(
                select(func.count()).select_from(StoredTick).where(
                    StoredTick.symbol == event.symbol,
                )
            ) if event.timeframe == "TICK" else session.scalar(
                select(func.count()).select_from(StoredBar).where(
                    StoredBar.symbol == event.symbol,
                    StoredBar.timeframe == event.timeframe,
                )
            )
            result["history_rows_for_symbol"] = rows
    result["status"] = "PASS" if all((
        result["schema_ok"], result["source_ok"], result["receipt_ok"]
    )) else "FAIL"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--digest", required=True, help="Full batch SHA-256; never prints value")
    args = parser.parse_args()
    url = os.environ.get("QUANTFLOW_HISTORY_DATABASE_URL")
    if not url:
        parser.error("Set a dedicated isolated database via private environment variable")
    engine = create_engine(url, pool_pre_ping=True)
    try:
        try:
            result = report(engine, expected_source=args.source_id, digest=args.digest)
        except Exception:
            # Fail closed and never print SQL exception text, private DSN or account info.
            result = {"kind": "quantflow.history_acceptance", "status": "FAIL",
                      "reason": "DATABASE_OR_CONFIGURATION_UNAVAILABLE",
                      "writes_performed": False, "approved_for_trading": False}
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["status"] == "PASS" else 2
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
