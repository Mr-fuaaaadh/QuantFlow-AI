"""Operator-triggered reliable signed inbox: enqueue, process-once, status.

Local private spool; NO scheduler, API listener, or automatic MT5 trading.
Connection URL must point to an isolated Alembic-migrated QuantFlow DB.
"""
import argparse
import json
import os
import re
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import OperationalError

from app.durable_inbox import claim_next, enqueue, finish, status
from tools.receive_signed_history import ingest_signed


def check_database(engine) -> None:
    if "alembic_version" not in inspect(engine).get_table_names():
        raise RuntimeError("Isolated Alembic schema required")
    with engine.connect() as conn:
        version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    if version != "0001_history_baseline":
        raise RuntimeError("Unexpected database schema revision")


def process_once(root: Path, key_file: Path, engine, *, lease_seconds: int = 120) -> dict:
    """Claims at most one job. Safe across restarts; DB receipts dedupe replay."""
    check_database(engine)
    claim = claim_next(root, lease_seconds=lease_seconds)
    if claim is None:
        return {"result": "EMPTY"}
    digest = claim["digest"]
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("corrupt job digest; manual quarantine required")
    try:
        result = ingest_signed(
            engine,
            file=root / digest / claim["filename"],
            manifest=root / digest / "manifest.json",
            key_file=key_file,
            source_id=claim["source_id"],
            broker_label=claim["broker_label"],
        )
    except OperationalError:
        # Only database availability errors are eligible for bounded retry.
        next_state = finish(
            root, digest, success=False, attempts=claim["attempts"],
            error_code="DATABASE_UNAVAILABLE",
        )
        return {"result": next_state, "reason": "DATABASE_UNAVAILABLE"}
    except (OSError, ValueError, RuntimeError, TypeError, KeyError):
        # Signature/quality/source/schema and missing files are terminal: never
        # retry invalid evidence or print potentially sensitive exception text.
        next_state = finish(
            root, digest, success=False, attempts=claim["attempts"],
            error_code="INVALID_OR_UNTRUSTED_BATCH", max_attempts=1,
        )
        return {"result": next_state, "reason": "INVALID_OR_UNTRUSTED_BATCH"}
    finish(root, digest, success=True, attempts=claim["attempts"])
    return {"result": "DONE", "already_imported": result["already_imported"],
            "inserted": result["inserted"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    cmd = parser.add_subparsers(dest="command", required=True)
    add = cmd.add_parser("enqueue")
    add.add_argument("--file", required=True, type=Path)
    add.add_argument("--manifest", required=True, type=Path)
    add.add_argument("--key-file", required=True, type=Path)
    add.add_argument("--source-id", required=True)
    add.add_argument("--broker-label", required=True)
    run = cmd.add_parser("process-once")
    run.add_argument("--key-file", required=True, type=Path)
    cmd.add_parser("status")
    args = parser.parse_args()
    if args.command == "enqueue":
        result = enqueue(
            args.root, args.file, args.manifest, args.key_file,
            source_id=args.source_id, broker_label=args.broker_label,
        )
    elif args.command == "status":
        result = status(args.root)
    else:
        url = os.getenv("QUANTFLOW_HISTORY_DATABASE_URL")
        if not url:
            parser.error("QUANTFLOW_HISTORY_DATABASE_URL is required")
        engine = create_engine(url, pool_pre_ping=True)
        try:
            result = process_once(args.root, args.key_file, engine)
        finally:
            engine.dispose()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
