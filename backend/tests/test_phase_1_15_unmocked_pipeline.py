"""Phase 1.15: signed transport and private inbox through REAL approval gate.

No security monkeypatch, real broker data, network listener or persistent DB.
All approval receipts and transport signatures are synthetic ephemeral fixtures.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import Session

from app.durable_inbox import enqueue, status
from app.history_store import ImportBatch, StoredBar, initialize_schema
from tools.private_inbox import process_once
from tools.receive_signed_history import ingest_signed

from test_import_approval import signed_receipt


def load_fixture():
    path = Path(__file__).with_name("test_signed_sync.py")
    spec = importlib.util.spec_from_file_location("phase115_signed_fixtures", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.fixture_files


def db():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(64) NOT NULL)"))
        conn.execute(text("INSERT INTO alembic_version VALUES ('0001_history_baseline')"))
    return engine


def counts(engine):
    with Session(engine) as session:
        return (
            session.scalar(select(func.count()).select_from(ImportBatch)),
            session.scalar(select(func.count()).select_from(StoredBar)),
        )


def receive(engine, batch, manifest, transport_key):
    return ingest_signed(
        engine, file=batch, manifest=manifest, key_file=transport_key,
        source_id="broker_demo_A", broker_label="Broker A DEMO",
    )


def stage(root, batch, manifest, key):
    return enqueue(
        root, batch, manifest, key,
        source_id="broker_demo_A", broker_label="Broker A DEMO",
    )


def test_signed_transport_is_not_research_approval(tmp_path, monkeypatch):
    batch, manifest, key = load_fixture()(tmp_path)
    monkeypatch.delenv("QUANTFLOW_IMPORT_APPROVAL_DIR", raising=False)
    monkeypatch.delenv("QUANTFLOW_IMPORT_APPROVAL_KEY_FILE", raising=False)
    engine = db()
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_MISSING_CONFIGURATION"):
        receive(engine, batch, manifest, key)
    assert counts(engine) == (0, 0)


def test_signed_receiver_approved_replay_and_revocation(tmp_path, monkeypatch):
    batch, manifest, key = load_fixture()(tmp_path)
    digest = hashlib.sha256(batch.read_bytes()).hexdigest()
    receipt = signed_receipt(tmp_path, monkeypatch, digest, changes={"symbol": "XAUUSD"})
    engine = db()
    assert receive(engine, batch, manifest, key)["inserted"] == 1
    assert receive(engine, batch, manifest, key)["already_imported"] is True
    assert counts(engine) == (1, 1)
    receipt.unlink()
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_MISSING_RECEIPT"):
        receive(engine, batch, manifest, key)
    assert counts(engine) == (1, 1)


def test_signed_receiver_tampered_approval_denied(tmp_path, monkeypatch):
    batch, manifest, key = load_fixture()(tmp_path)
    digest = hashlib.sha256(batch.read_bytes()).hexdigest()
    receipt = signed_receipt(tmp_path, monkeypatch, digest, changes={"symbol": "XAUUSD"})
    payload = json.loads(receipt.read_text())
    payload["historical_dst_verified"] = False
    receipt.write_text(json.dumps(payload))
    engine = db()
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_DENIED"):
        receive(engine, batch, manifest, key)
    assert counts(engine) == (0, 0)


def test_private_inbox_missing_approval_fails_terminal(tmp_path, monkeypatch):
    batch, manifest, key = load_fixture()(tmp_path)
    root = tmp_path / "spool"
    stage(root, batch, manifest, key)
    monkeypatch.delenv("QUANTFLOW_IMPORT_APPROVAL_DIR", raising=False)
    monkeypatch.delenv("QUANTFLOW_IMPORT_APPROVAL_KEY_FILE", raising=False)
    engine = db()
    result = process_once(root, key, engine)
    assert result == {"result": "FAILED", "reason": "INVALID_OR_UNTRUSTED_BATCH"}
    assert status(root)["queue"]["FAILED"] == 1
    assert counts(engine) == (0, 0)


def test_private_inbox_approved_synthetic_snapshot(tmp_path, monkeypatch):
    batch, manifest, key = load_fixture()(tmp_path)
    digest = hashlib.sha256(batch.read_bytes()).hexdigest()
    signed_receipt(tmp_path, monkeypatch, digest, changes={"symbol": "XAUUSD"})
    root = tmp_path / "spool"
    stage(root, batch, manifest, key)
    engine = db()
    result = process_once(root, key, engine)
    assert result["result"] == "DONE"
    assert result["inserted"] == 1
    assert counts(engine) == (1, 1)


def test_private_inbox_signed_snapshot_cannot_bypass_approval(tmp_path, monkeypatch):
    batch, manifest, key = load_fixture()(tmp_path)
    digest = hashlib.sha256(batch.read_bytes()).hexdigest()
    signed_receipt(tmp_path, monkeypatch, digest, changes={
        "symbol": "XAUUSD", "independent_utc_verified": False,
    })
    root = tmp_path / "spool"
    stage(root, batch, manifest, key)
    engine = db()
    assert process_once(root, key, engine)["result"] == "FAILED"
    assert counts(engine) == (0, 0)


def test_distinct_transport_key_cannot_sign_approval(tmp_path, monkeypatch):
    batch, manifest, key = load_fixture()(tmp_path)
    digest = hashlib.sha256(batch.read_bytes()).hexdigest()
    receipt = signed_receipt(tmp_path, monkeypatch, digest, changes={"symbol": "XAUUSD"})
    payload = json.loads(receipt.read_text())
    import hmac
    canonical = json.dumps({k: v for k, v in payload.items() if k != "signature"},
                           sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    payload["signature"] = hmac.new(key.read_bytes(), canonical, hashlib.sha256).hexdigest()
    receipt.write_text(json.dumps(payload))
    engine = db()
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_DENIED"):
        receive(engine, batch, manifest, key)
    assert counts(engine) == (0, 0)
