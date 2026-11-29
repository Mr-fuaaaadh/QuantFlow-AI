"""Non-mutating Phase 1.8 operator preflight for isolated MT5 DEMO ingestion.

Checks signed files, private directory permissions, dedicated DB schema and
declared source compatibility without starting a process, creating tables,
opening a port, enqueuing, importing, reading broker credentials or placing orders.
No secret values or full database URLs are emitted.
"""
import argparse
import json
import os
import stat
from pathlib import Path

from sqlalchemy import create_engine, inspect, select, text

from app.history_store import DataSource
from app.sync_package import verify_package

EXPECTED_REVISION = "0001_history_baseline"


def check_private_directory(path: Path, *, name: str) -> dict:
    """Fail closed on missing/symlinked/unprotected local directories."""
    if path.is_symlink() or not path.is_dir():
        return {"check": name, "ok": False, "reason": "MISSING_OR_SYMLINKED_DIRECTORY"}
    if os.name == "posix":
        perms = stat.S_IMODE(path.stat().st_mode)
        if perms & 0o077:
            return {"check": name, "ok": False, "reason": "INSECURE_PERMISSIONS"}
    return {"check": name, "ok": True, "reason": "PRIVATE_DIRECTORY"}


def check_database(engine, *, source_id: str, broker_label: str) -> dict:
    """SELECT-only. Never initialize, stamp, migrate or modify a database."""
    expected_tables = {
        "alembic_version", "mt5_data_sources", "mt5_history_bars",
        "mt5_history_ticks", "mt5_history_imports", "mt5_ingestion_events",
    }
    if not expected_tables.issubset(set(inspect(engine).get_table_names())):
        return {"check": "database", "ok": False, "reason": "MISSING_SCHEMA"}
    with engine.connect() as connection:
        revisions = connection.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
    if revisions != [EXPECTED_REVISION]:
        return {"check": "database", "ok": False, "reason": "UNEXPECTED_REVISION"}
    with engine.connect() as connection:
        sources = connection.execute(select(DataSource.source_id, DataSource.broker_label)).all()
    if len(sources) > 1 or (sources and sources[0] != (source_id, broker_label)):
        return {"check": "database", "ok": False, "reason": "SOURCE_CONFLICT"}
    return {"check": "database", "ok": True, "reason": "ISOLATED_SCHEMA_READY"}


def check_signed_files(
    batch: Path, manifest: Path, key_file: Path, *,
    source_id: str, broker_label: str,
) -> dict:
    """Validate verified bytes without reporting paths, manifest or HMAC key."""
    for path in (batch, manifest, key_file):
        if path.is_symlink() or not path.is_file():
            return {"check": "signed_package", "ok": False, "reason": "MISSING_OR_SYMLINKED_FILE"}
    if os.name == "posix" and stat.S_IMODE(key_file.stat().st_mode) & 0o077:
        return {"check": "signed_package", "ok": False, "reason": "INSECURE_KEY_PERMISSIONS"}
    try:
        signed, batch_data, digest = verify_package(
            batch, manifest, key_file,
            expected_source_id=source_id, expected_broker_label=broker_label,
        )
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return {"check": "signed_package", "ok": False, "reason": "INVALID_SIGNED_PACKAGE"}
    return {"check": "signed_package", "ok": True, "reason": "VERIFIED",
            "timeframe": signed.timeframe, "symbol": batch_data.broker_symbol,
            "sha256_prefix": digest[:12]}


def assess_readiness(
    *, inbox: Path, spool: Path, batch: Path, manifest: Path, key_file: Path,
    source_id: str, broker_label: str, engine,
) -> dict:
    checks = [
        check_private_directory(inbox, name="inbox"),
        check_private_directory(spool, name="spool"),
        check_signed_files(
            batch, manifest, key_file, source_id=source_id,
            broker_label=broker_label,
        ),
    ]
    try:
        checks.append(check_database(engine, source_id=source_id, broker_label=broker_label))
    except Exception:
        # Operator-facing output never contains URL/credentials or SQL exception.
        checks.append({"check": "database", "ok": False, "reason": "DATABASE_UNAVAILABLE"})
    return {
        "ready_for_manual_test": all(item["ok"] for item in checks),
        "checks": checks, "execution_enabled": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("inbox", "spool", "file", "manifest", "key-file"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--broker-label", required=True)
    args = parser.parse_args()
    url = os.environ.get("QUANTFLOW_HISTORY_DATABASE_URL")
    if not url:
        parser.error("QUANTFLOW_HISTORY_DATABASE_URL must point at an isolated QuantFlow DB")
    # Driver connection errors are reported generically, without the DSN.
    try:
        engine = create_engine(url, pool_pre_ping=True, connect_args={})
    except Exception:
        print(json.dumps({"ready_for_manual_test": False,
                          "checks": [{"check": "database", "ok": False,
                                      "reason": "INVALID_DATABASE_CONFIGURATION"}],
                          "execution_enabled": False}))
        raise SystemExit(2)
    try:
        report = assess_readiness(
            inbox=args.inbox, spool=args.spool, batch=args.file,
            manifest=args.manifest, key_file=args.key_file,
            source_id=args.source_id, broker_label=args.broker_label, engine=engine,
        )
        print(json.dumps(report, indent=2))
        if not report["ready_for_manual_test"]:
            raise SystemExit(2)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
