"""Signed manual transfer tests: signature, tamper, expiry, source, replay and health."""
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.history_store import IngestionEvent, initialize_schema
from app.sync_package import verify_package
from tools.receive_signed_history import ingest_signed
from tools.sync_health import get_sync_status


PACKAGER = Path(__file__).resolve().parents[2] / "mt5" / "tools" / "package_demo_history.py"
spec = importlib.util.spec_from_file_location("demo_packager", PACKAGER)
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


def fixture_files(tmp_path):
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    stamp = (now - timedelta(minutes=10)).replace(minute=((now.minute - 10) % 60) // 5 * 5)
    # Align UTC M5 bars without depending on the time pytest runs.
    stamp = datetime.fromtimestamp(int((now - timedelta(minutes=10)).timestamp()) // 300 * 300, tz=timezone.utc)
    payload = {
        "schema_version": "1.0", "source": "mt5-demo",
        "broker_symbol": "XAUUSD", "timeframe": "M5",
        "exported_at_utc": now.isoformat(),
        "records": [{
            "time_utc": stamp.isoformat(), "open": 2500.0,
            "high": 2501.0, "low": 2499.0, "close": 2500.5,
            "tick_volume": 10, "spread_points": 10, "real_volume": 0,
            "closed": True,
        }],
    }
    batch = tmp_path / "xau_m5.json"
    batch.write_text(json.dumps(payload), encoding="utf-8")
    key = tmp_path / "shared.key"
    key.write_bytes(b"k" * 40)
    manifest = packager.create_manifest(
        batch, key, source_id="broker_demo_A",
        broker_label="Broker A DEMO",
    )
    path = tmp_path / "xau_m5.json.manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return batch, path, key


def test_hmac_roundtrip_and_idempotent_receipt(tmp_path):
    batch, manifest, key = fixture_files(tmp_path)
    verified, data, digest = verify_package(
        batch, manifest, key, expected_source_id="broker_demo_A",
        expected_broker_label="Broker A DEMO",
    )
    assert verified.sha256 == digest
    assert data.broker_symbol == "XAUUSD"
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    first = ingest_signed(
        engine, file=batch, manifest=manifest, key_file=key,
        source_id="broker_demo_A", broker_label="Broker A DEMO",
    )
    again = ingest_signed(
        engine, file=batch, manifest=manifest, key_file=key,
        source_id="broker_demo_A", broker_label="Broker A DEMO",
    )
    assert first["inserted"] == 1
    assert again["already_imported"] is True
    report = get_sync_status(engine, max_age_hours=24)
    assert report["state"] == "RECENT_RECEIPT"
    assert report["total_receipts"] == 1
    with Session(engine) as session:
        assert len(session.scalars(select(IngestionEvent)).all()) == 1


def test_modified_batch_is_rejected(tmp_path):
    batch, manifest, key = fixture_files(tmp_path)
    batch.write_bytes(batch.read_bytes() + b" ")
    with pytest.raises(ValueError, match="batch"):
        verify_package(batch, manifest, key,
            expected_source_id="broker_demo_A", expected_broker_label="Broker A DEMO")


def test_modified_manifest_rejected_by_hmac(tmp_path):
    batch, manifest, key = fixture_files(tmp_path)
    payload = json.loads(manifest.read_text())
    payload["broker_symbol"] = "EURUSD"
    manifest.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="HMAC"):
        verify_package(batch, manifest, key,
            expected_source_id="broker_demo_A", expected_broker_label="Broker A DEMO")


def test_wrong_source_rejected(tmp_path):
    batch, manifest, key = fixture_files(tmp_path)
    with pytest.raises(ValueError, match="source identity"):
        verify_package(batch, manifest, key,
            expected_source_id="broker_demo_B", expected_broker_label="Broker A DEMO")


def test_expired_manifest_rejected(tmp_path):
    batch, manifest, key = fixture_files(tmp_path)
    with pytest.raises(ValueError, match="expired"):
        verify_package(batch, manifest, key,
            expected_source_id="broker_demo_A", expected_broker_label="Broker A DEMO",
            now=datetime.now(timezone.utc) + timedelta(days=3))


def test_invalid_key_is_rejected(tmp_path):
    batch, manifest, key = fixture_files(tmp_path)
    key.write_bytes(b"short")
    with pytest.raises(ValueError, match="at least 32"):
        verify_package(batch, manifest, key,
            expected_source_id="broker_demo_A", expected_broker_label="Broker A DEMO")


def test_empty_health_has_no_receipt():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    assert get_sync_status(engine)["state"] == "NO_IMPORTS"


def test_unsafe_filename_fails(tmp_path):
    batch, manifest, key = fixture_files(tmp_path)
    payload = json.loads(manifest.read_text())
    payload["filename"] = "../private.json"
    manifest.write_text(json.dumps(payload))
    with pytest.raises(ValueError):
        verify_package(batch, manifest, key,
            expected_source_id="broker_demo_A", expected_broker_label="Broker A DEMO")

pytestmark = pytest.mark.usefixtures("legacy_synthetic_import")
