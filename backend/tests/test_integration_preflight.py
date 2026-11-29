"""Read-only integration readiness tests: no schema mutation, no secrets leaked."""
import importlib.util
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.history_store import DataSource, initialize_schema
from tools.integration_preflight import assess_readiness, check_database, check_private_directory

PACKAGER = Path(__file__).resolve().parents[2] / "mt5" / "tools" / "package_demo_history.py"
spec = importlib.util.spec_from_file_location("phase18_packager", PACKAGER)
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


def setup(tmp_path):
    inbox = tmp_path / "inbox"
    spool = tmp_path / "spool"
    inbox.mkdir(mode=0o700)
    spool.mkdir(mode=0o700)
    if os.name == "posix":
        inbox.chmod(0o700)
        spool.chmod(0o700)
    now = datetime.now(timezone.utc)
    stamp = datetime.fromtimestamp(
        int((now - timedelta(minutes=10)).timestamp()) // 300 * 300,
        timezone.utc,
    )
    batch = inbox / "batch_0001.json"
    batch.write_text(json.dumps({
        "schema_version": "1.0", "source": "mt5-demo",
        "broker_symbol": "XAUUSD", "timeframe": "M5",
        "exported_at_utc": now.isoformat(),
        "records": [{
            "time_utc": stamp.isoformat(), "open": 2500,
            "high": 2501, "low": 2499, "close": 2500.5,
            "tick_volume": 10, "spread_points": 10,
            "real_volume": 0, "closed": True,
        }],
    }))
    key = tmp_path / "secret.key"
    key.write_bytes(b"test-unique-placeholder-" * 2)
    if os.name == "posix":
        key.chmod(0o600)
    signed = packager.create_manifest(
        batch, key, source_id="DemoA", broker_label="Broker A DEMO",
    )
    manifest = inbox / "batch_0001.json.manifest.json"
    manifest.write_text(json.dumps(signed))
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    return dict(inbox=inbox, spool=spool, batch=batch,
                manifest=manifest, key_file=key, engine=engine)


def run(fixture):
    return assess_readiness(**fixture, source_id="DemoA", broker_label="Broker A DEMO")


def test_missing_schema_fails_without_migrations(tmp_path):
    fixture = setup(tmp_path)
    report = run(fixture)
    assert not report["ready_for_manual_test"]
    assert "MISSING_SCHEMA" in {c["reason"] for c in report["checks"]}
    with fixture["engine"].connect() as conn:
        from sqlalchemy import inspect
        assert "alembic_version" not in inspect(conn).get_table_names()


def test_verified_package_and_approved_db_is_ready(tmp_path):
    fixture = setup(tmp_path)
    with fixture["engine"].begin() as conn:
        from sqlalchemy import text
        conn.execute(text("CREATE TABLE alembic_version (version_num TEXT)"))
        conn.execute(text("INSERT INTO alembic_version VALUES ('0001_history_baseline')"))
    report = run(fixture)
    assert report["ready_for_manual_test"]
    assert report["execution_enabled"] is False
    assert all(c["ok"] for c in report["checks"])
    assert "secret.key" not in json.dumps(report)


def test_wrong_identity_fails_closed(tmp_path):
    fixture = setup(tmp_path)
    with fixture["engine"].begin() as conn:
        from sqlalchemy import text
        conn.execute(text("CREATE TABLE alembic_version (version_num TEXT)"))
        conn.execute(text("INSERT INTO alembic_version VALUES ('0001_history_baseline')"))
    with Session(fixture["engine"]) as session:
        session.add(DataSource(source_id="Other", broker_label="Other Broker",
                               first_seen_at=datetime.now(timezone.utc)))
        session.commit()
    report = run(fixture)
    assert not report["ready_for_manual_test"]
    assert "SOURCE_CONFLICT" in {c["reason"] for c in report["checks"]}


def test_tampered_batch_fails_and_no_sensitive_text(tmp_path):
    fixture = setup(tmp_path)
    fixture["batch"].write_bytes(fixture["batch"].read_bytes() + b" ")
    report = run(fixture)
    assert not report["ready_for_manual_test"]
    assert "INVALID_SIGNED_PACKAGE" in {c["reason"] for c in report["checks"]}
    assert str(fixture["key_file"]) not in json.dumps(report)


def test_insecure_spool_fails(tmp_path):
    fixture = setup(tmp_path)
    if os.name == "posix":
        fixture["spool"].chmod(0o755)
        check = check_private_directory(fixture["spool"], name="spool")
        assert not check["ok"]
        assert check["reason"] == "INSECURE_PERMISSIONS"


def test_symlink_inbox_fails(tmp_path):
    fixture = setup(tmp_path)
    alias = tmp_path / "alias"
    try:
        alias.symlink_to(fixture["inbox"], target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable on this filesystem")
    check = check_private_directory(alias, name="inbox")
    assert check["reason"] == "MISSING_OR_SYMLINKED_DIRECTORY"
