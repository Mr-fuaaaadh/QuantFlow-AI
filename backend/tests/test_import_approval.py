"""Real approval verifier and shared DB gate: NO mocks of the security check."""
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.history_models import HistoryBatch
from app.history_store import ImportBatch, StoredBar, import_batch, initialize_schema
from app.import_approval import require_import_approval


def sample():
    now = datetime.now(timezone.utc)
    t = datetime.fromtimestamp(int((now - timedelta(minutes=10)).timestamp()) // 300 * 300, timezone.utc)
    return HistoryBatch.model_validate({
        "schema_version": "1.0", "source": "mt5-demo", "broker_symbol": "EURUSD",
        "timeframe": "M5", "exported_at_utc": now.isoformat(),
        "records": [{"time_utc": t.isoformat(), "open": 1.1, "high": 1.2,
                     "low": 1.0, "close": 1.15, "tick_volume": 10,
                     "spread_points": 10, "real_volume": 0, "closed": True}],
    })


def signed_receipt(tmp_path, monkeypatch, digest, *, changes=None, sign=True):
    root = tmp_path / "approvals"
    root.mkdir(exist_ok=True)
    key = tmp_path / "approval.key"
    key.write_bytes(b"synthetic-test-key-not-real-secret-0123456789")
    root.chmod(0o700)
    key.chmod(0o600)
    monkeypatch.setenv("QUANTFLOW_IMPORT_APPROVAL_DIR", str(root))
    monkeypatch.setenv("QUANTFLOW_IMPORT_APPROVAL_KEY_FILE", str(key))
    payload = {
        "schema_version": 1, "digest": digest, "symbol": "EURUSD",
        "timeframe": "M5", "independent_utc_verified": True,
        "historical_dst_verified": True, "broker_sessions_verified": True,
        "accepted_for_research": True,
        "expires_at_utc": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
    }
    payload.update(changes or {})
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    signature = hmac.new(key.read_bytes(), canonical, hashlib.sha256).hexdigest()
    receipt = root / (digest + ".approval.json")
    receipt.write_text(json.dumps(payload | {"signature": signature if sign else "0" * 64}))
    receipt.chmod(0o600)
    return receipt


def raw(batch):
    return json.dumps(batch.model_dump(mode="json")).encode()


def test_missing_approval_denies_before_database_mutation(monkeypatch):
    monkeypatch.delenv("QUANTFLOW_IMPORT_APPROVAL_DIR", raising=False)
    monkeypatch.delenv("QUANTFLOW_IMPORT_APPROVAL_KEY_FILE", raising=False)
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    batch = sample()
    blob = raw(batch)
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_MISSING_CONFIGURATION"):
        import_batch(engine, batch, digest=hashlib.sha256(blob).hexdigest(), raw_bytes=blob)
    with Session(engine) as s:
        assert s.scalar(select(func.count()).select_from(ImportBatch)) == 0
        assert s.scalar(select(func.count()).select_from(StoredBar)) == 0


def test_valid_synthetic_receipt_and_idempotent_replay(tmp_path, monkeypatch):
    batch = sample()
    blob = raw(batch)
    digest = hashlib.sha256(blob).hexdigest()
    signed_receipt(tmp_path, monkeypatch, digest)
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    assert import_batch(engine, batch, digest=digest, raw_bytes=blob)["inserted"] == 1
    assert import_batch(engine, batch, digest=digest, raw_bytes=blob)["already_imported"]


@pytest.mark.parametrize("changes", [
    {"digest": "c" * 64},
    {"symbol": "XAUUSD"},
    {"timeframe": "M1"},
    {"independent_utc_verified": False},
    {"historical_dst_verified": False},
    {"broker_sessions_verified": False},
    {"accepted_for_research": False},
    {"expires_at_utc": "2020-01-01T00:00:00+00:00"},
])
def test_invalid_receipt_denied(tmp_path, monkeypatch, changes):
    digest = "d" * 64
    signed_receipt(tmp_path, monkeypatch, digest, changes=changes)
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_DENIED"):
        require_import_approval(digest, "EURUSD", "M5")


def test_tampered_signature_denied(tmp_path, monkeypatch):
    digest = "e" * 64
    signed_receipt(tmp_path, monkeypatch, digest, sign=False)
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_DENIED"):
        require_import_approval(digest, "EURUSD", "M5")


def test_receipt_absent_and_digest_malformed(tmp_path, monkeypatch):
    signed_receipt(tmp_path, monkeypatch, "f" * 64)
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_MISSING_RECEIPT"):
        require_import_approval("a" * 64, "EURUSD", "M5")
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_INVALID_DIGEST"):
        require_import_approval("../bad", "EURUSD", "M5")


def test_approval_revocation_blocks_duplicate_replay(tmp_path, monkeypatch):
    batch = sample()
    blob = raw(batch)
    digest = hashlib.sha256(blob).hexdigest()
    receipt = signed_receipt(tmp_path, monkeypatch, digest)
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    assert import_batch(engine, batch, digest=digest, raw_bytes=blob)["inserted"] == 1
    receipt.unlink()
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_MISSING_RECEIPT"):
        import_batch(engine, batch, digest=digest, raw_bytes=blob)


def test_operator_file_path_denies_without_approval(tmp_path, monkeypatch):
    from tools.ingest_verified_history import ingest_file
    batch = sample()
    file = tmp_path / "batch.json"
    file.write_text(json.dumps(batch.model_dump(mode="json")))
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    monkeypatch.delenv("QUANTFLOW_IMPORT_APPROVAL_DIR", raising=False)
    monkeypatch.delenv("QUANTFLOW_IMPORT_APPROVAL_KEY_FILE", raising=False)
    with pytest.raises(ValueError, match="IMPORT_APPROVAL_MISSING_CONFIGURATION"):
        ingest_file(engine, file, source_id="demo", broker_label="Synthetic")
    with Session(engine) as s:
        assert s.scalar(select(func.count()).select_from(ImportBatch)) == 0


def test_approved_digest_cannot_authorize_different_batch(tmp_path, monkeypatch):
    batch = sample()
    blob = raw(batch)
    digest = hashlib.sha256(blob).hexdigest()
    signed_receipt(tmp_path, monkeypatch, digest)
    different = sample()
    different.records[0].close = 1.16
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    with pytest.raises(ValueError, match="IMPORT_BATCH_CONTENT_MISMATCH"):
        import_batch(engine, different, digest=digest, raw_bytes=blob)
    with pytest.raises(ValueError, match="IMPORT_DIGEST_NOT_BOUND_TO_BATCH"):
        import_batch(engine, different, digest=digest, raw_bytes=raw(different))
