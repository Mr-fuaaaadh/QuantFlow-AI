"""Synthetic signed export -> private spool -> Alembic SQLite -> receipt E2E.

No actual MT5 terminal, SSH transport, or production PostgreSQL connection.
The separate PostgreSQL integration job covers SQL dialect compatibility.
"""
import importlib.util
import json
import pytest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.durable_inbox import enqueue, status
from app.history_store import IngestionEvent, StoredBar
from tools.private_inbox import process_once

PACKAGER = Path(__file__).resolve().parents[2] / "mt5" / "tools" / "package_demo_history.py"
spec = importlib.util.spec_from_file_location("mt5_demo_packager_e2e", PACKAGER)
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


def test_synthetic_full_private_pipeline(tmp_path, monkeypatch):
    now = datetime.now(timezone.utc)
    bar_stamp = datetime.fromtimestamp(
        int((now - timedelta(minutes=10)).timestamp()) // 300 * 300,
        tz=timezone.utc,
    )
    file = tmp_path / "xau_export_001.json"
    file.write_text(json.dumps({
        "schema_version": "1.0", "source": "mt5-demo",
        "broker_symbol": "XAUUSD", "timeframe": "M5",
        "exported_at_utc": now.isoformat(),
        "records": [{
            "time_utc": bar_stamp.isoformat(),
            "open": 2500.0, "high": 2502.0, "low": 2498.0,
            "close": 2501.0, "tick_volume": 20,
            "spread_points": 12, "real_volume": 0, "closed": True,
        }],
    }))
    key = tmp_path / "secret"
    key.write_bytes(b"synthetic-demo-key-material-1234567890")
    manifest = tmp_path / "xau_export_001.json.manifest.json"
    manifest.write_text(json.dumps(packager.create_manifest(
        file, key, source_id="demo_ci", broker_label="CI synthetic broker",
    )))
    db_url = "sqlite:///" + str(tmp_path / "history.db")
    monkeypatch.setenv("QUANTFLOW_HISTORY_DATABASE_URL", db_url)
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    engine = create_engine(db_url)
    spool = tmp_path / "private-spool"
    try:
        queued = enqueue(
            spool, file, manifest, key,
            source_id="demo_ci", broker_label="CI synthetic broker",
        )
        assert queued["status"] == "PENDING"
        first = process_once(spool, key, engine)
        assert first["result"] == "DONE"
        assert first["inserted"] == 1
        assert process_once(spool, key, engine)["result"] == "EMPTY"
        duplicate = enqueue(
            spool, file, manifest, key,
            source_id="demo_ci", broker_label="CI synthetic broker",
        )
        assert duplicate["status"] == "DONE"
        assert status(spool)["queue"]["DONE"] == 1
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(IngestionEvent)) == 1
            assert session.scalar(select(func.count()).select_from(StoredBar)) == 1
    finally:
        engine.dispose()

pytestmark = pytest.mark.usefixtures("legacy_synthetic_import")
