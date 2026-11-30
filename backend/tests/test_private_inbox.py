"""Durable inbox tests: recovery, retry bounds, spool integrity, receipt dedupe."""
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine

from app.durable_inbox import claim_next, enqueue, finish, status
from app.history_store import initialize_schema
from tools.private_inbox import process_once

PACKAGER = Path(__file__).resolve().parents[2] / "mt5" / "tools" / "package_demo_history.py"
spec = importlib.util.spec_from_file_location("demo_packager_for_queue", PACKAGER)
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


def files(tmp_path):
    now = datetime.now(timezone.utc)
    bar_time = datetime.fromtimestamp(
        int((now - timedelta(minutes=10)).timestamp()) // 300 * 300,
        tz=timezone.utc,
    )
    payload = {
        "schema_version": "1.0", "source": "mt5-demo",
        "broker_symbol": "XAUUSD", "timeframe": "M5",
        "exported_at_utc": now.isoformat(),
        "records": [{
            "time_utc": bar_time.isoformat(), "open": 2500.0,
            "high": 2501.0, "low": 2499.0, "close": 2500.4,
            "tick_volume": 10, "spread_points": 9, "real_volume": 0,
            "closed": True,
        }],
    }
    file = tmp_path / "xau_0001.json"
    file.write_text(json.dumps(payload))
    key = tmp_path / "secret.key"
    key.write_bytes(b"test-secret" * 5)
    manifest = tmp_path / "xau_0001.json.manifest.json"
    manifest.write_text(json.dumps(packager.create_manifest(
        file, key, source_id="demo_A", broker_label="Demo Broker A",
    )))
    return file, manifest, key


def add(root, file, manifest, key):
    return enqueue(
        root, file, manifest, key,
        source_id="demo_A", broker_label="Demo Broker A",
    )


def test_enqueue_process_and_restart_safe_dedupe(tmp_path):
    file, manifest, key = files(tmp_path)
    root = tmp_path / "spool"
    first = add(root, file, manifest, key)
    assert first["status"] == "PENDING"
    assert add(root, file, manifest, key)["status"] == "PENDING"
    assert status(root)["total"] == 1
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    # process_once requires Alembic migration revision (tested in CI separately).
    from sqlalchemy import text
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(64) NOT NULL)"))
        conn.execute(text("INSERT INTO alembic_version VALUES ('0001_history_baseline')"))
    result = process_once(root, key, engine)
    assert result["result"] == "DONE"
    assert result["inserted"] == 1
    assert process_once(root, key, engine)["result"] == "EMPTY"
    assert add(root, file, manifest, key)["status"] == "DONE"
    assert status(root)["queue"]["DONE"] == 1


def test_expired_lease_is_recovered(tmp_path):
    file, manifest, key = files(tmp_path)
    root = tmp_path / "spool"
    add(root, file, manifest, key)
    claim = claim_next(root, now=100000000000.0, lease_seconds=5)
    # Synthetic very-future time claims the job; then another claim recovers.
    assert claim["attempts"] == 1
    assert claim_next(root, now=100000000001.0) is None
    again = claim_next(root, now=100000000006.0)
    assert again["attempts"] == 2
    assert finish(root, again["digest"], success=True,
                  attempts=again["attempts"], now=100000000007.0) == "DONE"


def test_retry_exponential_backoff_and_limit(tmp_path):
    file, manifest, key = files(tmp_path)
    root = tmp_path / "spool"
    add(root, file, manifest, key)
    now = 100000000000.0
    first = claim_next(root, now=now)
    assert finish(root, first["digest"], success=False, attempts=1,
                  now=now, error_code="DATABASE_UNAVAILABLE") == "PENDING"
    assert claim_next(root, now=now+59) is None
    second = claim_next(root, now=now+60)
    assert second["attempts"] == 2
    assert finish(root, second["digest"], success=False, attempts=2,
                  now=now+60, error_code="DATABASE_UNAVAILABLE") == "PENDING"
    third = claim_next(root, now=now+180)
    assert third["attempts"] == 3
    assert finish(root, third["digest"], success=False, attempts=3,
                  now=now+180, error_code="DATABASE_UNAVAILABLE") == "FAILED"
    assert status(root)["queue"]["FAILED"] == 1


def test_bad_signature_never_enqueued(tmp_path):
    file, manifest, key = files(tmp_path)
    obj = json.loads(manifest.read_text())
    obj["source_id"] = "other"
    manifest.write_text(json.dumps(obj))
    with pytest.raises(ValueError):
        add(tmp_path / "spool", file, manifest, key)


def test_existing_spool_snapshot_is_immutable(tmp_path):
    file, manifest, key = files(tmp_path)
    root = tmp_path / "spool"
    record = add(root, file, manifest, key)
    snapshot = root / record["digest"] / file.name
    original = snapshot.read_bytes()
    file.write_bytes(b"bad file")
    with pytest.raises(Exception):
        add(root, file, manifest, key)
    assert snapshot.read_bytes() == original


def test_private_spool_perms_rejected(tmp_path):
    root = tmp_path / "exposed"
    root.mkdir(mode=0o755)
    file, manifest, key = files(tmp_path)
    if __import__("os").name == "posix":
        with pytest.raises(ValueError, match="spool"):
            add(root, file, manifest, key)


def test_status_empty(tmp_path):
    assert status(tmp_path / "spool") == {
        "queue": {"PENDING": 0, "PROCESSING": 0, "DONE": 0, "FAILED": 0},
        "total": 0,
    }


def test_expired_third_lease_becomes_failed_not_fourth_attempt(tmp_path):
    file, manifest, key = files(tmp_path)
    root = tmp_path / "spool"
    add(root, file, manifest, key)
    base = 100000000000.0
    for attempt in (1, 2, 3):
        claim = claim_next(root, now=base + (attempt - 1) * 10, lease_seconds=5)
        assert claim["attempts"] == attempt
    assert claim_next(root, now=base + 31, lease_seconds=5) is None
    assert status(root)["queue"]["FAILED"] == 1


def test_stale_worker_cannot_overwrite_new_worker_receipt(tmp_path):
    file, manifest, key = files(tmp_path)
    root = tmp_path / "spool"
    add(root, file, manifest, key)
    first = claim_next(root, now=100000000000.0, lease_seconds=5)
    current = claim_next(root, now=100000000006.0, lease_seconds=5)
    assert current["attempts"] == 2
    with pytest.raises(RuntimeError, match="Lease is no longer owned"):
        finish(root, first["digest"], success=True, attempts=first["attempts"],
               now=100000000007.0)
    assert finish(root, current["digest"], success=True,
                  attempts=current["attempts"], now=100000000007.0) == "DONE"

pytestmark = pytest.mark.usefixtures("legacy_synthetic_import")
