"""Phase 1.9 read-only acceptance tests; no installed Windows MT5 required."""
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine

from app.history_models import HistoryBatch
from app.history_store import import_batch, initialize_schema
from tools.history_acceptance import report

PROBE = Path(__file__).resolve().parents[2] / "mt5" / "tools" / "probe_demo_terminal.py"
spec = importlib.util.spec_from_file_location("demo_probe_phase19", PROBE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class MT5Fake:
    ACCOUNT_TRADE_MODE_DEMO = 1

    def __init__(self, *, trade_mode=1, available=True, initialized=True):
        self.trade_mode = trade_mode
        self.available = available
        self.initialized = initialized
        self.info_calls = 0
        self.shutdown_calls = 0

    def initialize(self):
        return self.initialized

    def account_info(self):
        return SimpleNamespace(trade_mode=self.trade_mode, login=999999,
                               balance=123456, server="private-broker-name")

    def symbol_info(self, symbol):
        self.info_calls += 1
        return SimpleNamespace(name=symbol) if self.available else None

    def shutdown(self):
        self.shutdown_calls += 1


def test_demo_probe_reports_only_safe_metadata():
    mt5 = MT5Fake()
    result = module.probe(mt5, symbols=("XAUUSD", "EURUSD"))
    assert result["demo_account"]
    assert all(check["status"] == "PASS" for check in result["checks"])
    serialized = json.dumps(result)
    assert "999999" not in serialized and "123456" not in serialized
    assert "private-broker-name" not in serialized
    assert result["orders_sent"] is False
    assert result["approved_for_trading"] is False
    assert mt5.shutdown_calls == 1


def test_live_account_fails_before_symbol_access():
    mt5 = MT5Fake(trade_mode=0)
    result = module.probe(mt5, symbols=("XAUUSD",))
    assert not result["demo_account"]
    assert mt5.info_calls == 0
    assert mt5.shutdown_calls == 1


def test_missing_symbol_fails_closed():
    mt5 = MT5Fake(available=False)
    result = module.probe(mt5, symbols=("EURUSD",))
    assert result["checks"][1]["status"] == "FAIL"


def test_mt5_connection_failure_is_redacted():
    mt5 = MT5Fake(initialized=False)
    result = module.probe(mt5, symbols=("XAUUSD",))
    assert result["checks"] == [{"check": "terminal", "status": "FAIL"}]
    assert mt5.info_calls == 0
    assert mt5.shutdown_calls == 0


def test_probe_rejects_unbounded_symbols():
    with pytest.raises(ValueError):
        module.probe(MT5Fake(), symbols=("XAUUSD", "EURUSD", "GBPUSD"))


def _new_db():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    with engine.begin() as conn:
        from sqlalchemy import text
        conn.execute(text("CREATE TABLE alembic_version (version_num TEXT)"))
        conn.execute(text("INSERT INTO alembic_version VALUES ('0001_history_baseline')"))
    return engine


def _batch():
    now = datetime.now(timezone.utc)
    stamp = datetime.fromtimestamp(
        int((now - timedelta(minutes=10)).timestamp()) // 300 * 300, tz=timezone.utc
    )
    return HistoryBatch.model_validate({
        "schema_version": "1.0", "source": "mt5-demo",
        "broker_symbol": "XAUUSD", "timeframe": "M5",
        "exported_at_utc": now.isoformat(),
        "records": [{"time_utc": stamp.isoformat(), "open": 2500,
                     "high": 2502, "low": 2498, "close": 2501,
                     "tick_volume": 5, "spread_points": 9,
                     "real_volume": 0, "closed": True}],
    })


def test_acceptance_matches_atomic_source_receipt():
    engine = _new_db()
    digest = "a" * 64
    import_batch(engine, _batch(), digest=digest,
                 source_id="demo_broker", broker_label="Demo broker")
    result = report(engine, expected_source="demo_broker", digest=digest)
    assert result["status"] == "PASS"
    assert result["history_rows_for_symbol"] == 1
    assert result["duplicate_receipt_count"] == 1
    assert "demo_broker" not in json.dumps(result)
    assert "aaaaaa" not in json.dumps(result)


def test_acceptance_rejects_other_source_or_unknown_receipt():
    engine = _new_db()
    digest = "a" * 64
    import_batch(engine, _batch(), digest=digest,
                 source_id="demo_broker", broker_label="Demo broker")
    assert report(engine, expected_source="other", digest=digest)["status"] == "FAIL"
    assert report(engine, expected_source="demo_broker", digest="b"*64)["status"] == "FAIL"


def test_acceptance_rejects_unmigrated_database_and_bad_digest():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    assert report(engine, expected_source="demo_broker", digest="a"*64)["status"] == "FAIL"
    with pytest.raises(ValueError, match="digest"):
        report(engine, expected_source="demo_broker", digest="not-sha256")

# Legacy receipt-report tests use synthetic placeholder digests; the real
# import approval and digest gate is tested unmocked in test_import_approval.py.
pytestmark = pytest.mark.usefixtures("legacy_synthetic_import")
