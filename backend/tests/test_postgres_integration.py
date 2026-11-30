"""Ephemeral PostgreSQL CI integration: no production credentials or hosts.

Enabled only when QUANTFLOW_TEST_POSTGRES_URL is set by the isolated CI job.
"""
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.history_models import HistoryBatch
from app.history_store import DataSource, IngestionEvent, StoredBar, import_batch


@pytest.mark.skipif(
    not os.environ.get("QUANTFLOW_TEST_POSTGRES_URL"),
    reason="Run only against ephemeral isolated PostgreSQL test service",
)
def test_postgres_migrations_source_and_dedupe(monkeypatch):
    url = os.environ["QUANTFLOW_TEST_POSTGRES_URL"]
    # Refuse non-local network destinations even when env was misconfigured.
    from sqlalchemy.engine import make_url
    parsed = make_url(url)
    if parsed.get_backend_name() != "postgresql" or parsed.host not in ("127.0.0.1", "localhost"):
        pytest.fail("Integration test must target isolated local PostgreSQL")
    if parsed.database != "quantflow_ci":
        pytest.fail("Integration test requires exact disposable quantflow_ci database")

    config_path = Path(__file__).resolve().parents[1] / "alembic.ini"
    monkeypatch.setenv("QUANTFLOW_HISTORY_DATABASE_URL", url)
    command.upgrade(Config(str(config_path)), "head")

    current = datetime.now(timezone.utc)
    t = datetime.fromtimestamp(int((current - timedelta(minutes=10)).timestamp()) // 300 * 300, timezone.utc)
    batch = HistoryBatch.model_validate({
        "schema_version": "1.0", "source": "mt5-demo", "broker_symbol": "XAUUSD",
        "timeframe": "M5", "exported_at_utc": current.isoformat(),
        "records": [{"time_utc": t.isoformat(), "open": 2500, "high": 2502,
                     "low": 2498, "close": 2501, "tick_volume": 5,
                     "spread_points": 10, "real_volume": 0, "closed": True}],
    })
    engine = create_engine(url)
    try:
        first = import_batch(engine, batch, digest="ci-postgres-digest", source_id="CI_Demo",
                             broker_label="Isolated CI demo")
        repeated = import_batch(engine, batch, digest="ci-postgres-digest", source_id="CI_Demo",
                                broker_label="Isolated CI demo")
        assert first["inserted"] == 1
        assert repeated["already_imported"]
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(StoredBar)) == 1
            assert session.scalar(select(func.count()).select_from(IngestionEvent)) == 1
            assert session.scalar(select(func.count()).select_from(DataSource)) == 1
        with pytest.raises(ValueError, match="another broker source"):
            import_batch(engine, batch, digest="second-ci-digest",
                         source_id="Other_Demo", broker_label="Different broker")
    finally:
        engine.dispose()

pytestmark = pytest.mark.usefixtures("legacy_synthetic_import")


# Explicitly include the real (unmocked) approval gate test in CI jobs that
# target only this historical PostgreSQL integration test module.
from test_phase_1_15_postgres_gate import test_postgres_real_approval_gate as _real_gate


@pytest.mark.skipif(not os.environ.get("QUANTFLOW_TEST_POSTGRES_URL"),
                    reason="Only disposable CI PostgreSQL service")
def test_postgres_unmocked_approval_gate(tmp_path, monkeypatch):
    # Module-level legacy_synthetic_import fixture is active in this file;
    # restore the genuine functions for this specific test only.
    from app import history_store
    from app.import_approval import require_import_approval
    from app.history_store import verify_digest_binding
    with monkeypatch.context() as restore:
        restore.setattr(history_store, "require_import_approval", require_import_approval)
        restore.setattr(history_store, "verify_digest_binding", verify_digest_binding)
        _real_gate(tmp_path, monkeypatch)
