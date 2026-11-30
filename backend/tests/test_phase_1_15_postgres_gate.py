"""Unmocked Phase 1.15 approval checks on disposable CI PostgreSQL only.

Never connects to a non-loopback host or a database other than quantflow_ci.
No production data, accounts, credentials or order interfaces.
"""
import hashlib
import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.history_store import ImportBatch, StoredBar, import_batch
from test_import_approval import raw, sample, signed_receipt


@pytest.mark.skipif(not os.environ.get("QUANTFLOW_TEST_POSTGRES_URL"),
                    reason="Only disposable CI PostgreSQL service")
def test_postgres_real_approval_gate(tmp_path, monkeypatch):
    url = os.environ["QUANTFLOW_TEST_POSTGRES_URL"]
    parsed = make_url(url)
    if parsed.get_backend_name() != "postgresql" or parsed.host not in ("127.0.0.1", "localhost"):
        pytest.fail("Only isolated local PostgreSQL allowed")
    if parsed.database != "quantflow_ci":
        pytest.fail("Only disposable quantflow_ci allowed")

    engine = create_engine(url)
    batch = sample()
    blob = raw(batch)
    digest = hashlib.sha256(blob).hexdigest()
    try:
        with Session(engine) as session:
            before_imports = session.scalar(select(func.count()).select_from(ImportBatch))
            before_bars = session.scalar(select(func.count()).select_from(StoredBar))
        monkeypatch.delenv("QUANTFLOW_IMPORT_APPROVAL_DIR", raising=False)
        monkeypatch.delenv("QUANTFLOW_IMPORT_APPROVAL_KEY_FILE", raising=False)
        with pytest.raises(ValueError, match="IMPORT_APPROVAL_MISSING_CONFIGURATION"):
            import_batch(engine, batch, digest=digest, raw_bytes=blob,
                         source_id="CI_Demo", broker_label="Isolated CI demo")
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(ImportBatch)) == before_imports
            assert session.scalar(select(func.count()).select_from(StoredBar)) == before_bars

        receipt = signed_receipt(tmp_path, monkeypatch, digest)
        result = import_batch(engine, batch, digest=digest, raw_bytes=blob,
                              source_id="CI_Demo", broker_label="Isolated CI demo")
        assert result["inserted"] == 1
        assert import_batch(engine, batch, digest=digest, raw_bytes=blob,
                            source_id="CI_Demo", broker_label="Isolated CI demo")["already_imported"]
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(ImportBatch)) == before_imports + 1
            assert session.scalar(select(func.count()).select_from(StoredBar)) == before_bars + 1
        receipt.unlink()
        with pytest.raises(ValueError, match="IMPORT_APPROVAL_MISSING_RECEIPT"):
            import_batch(engine, batch, digest=digest, raw_bytes=blob,
                         source_id="CI_Demo", broker_label="Isolated CI demo")
    finally:
        engine.dispose()
