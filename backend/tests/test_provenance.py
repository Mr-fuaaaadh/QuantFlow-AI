"""Source isolation and atomic replay receipt tests use isolated SQLite databases."""
import hashlib
import json
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.history_models import HistoryBatch
from app.history_store import (
    DataSource, ImportBatch, IngestionEvent, StoredBar,
    import_batch, initialize_schema,
)

NOW = datetime.now(timezone.utc).replace(second=0, microsecond=0)


def example(time_minutes: int = 5):
    ts = NOW - timedelta(minutes=time_minutes)
    # M5 UTC-aligned timestamp.
    ts = ts.replace(minute=ts.minute // 5 * 5)
    return HistoryBatch.model_validate({
        "schema_version": "1.0", "source": "mt5-demo",
        "broker_symbol": "XAUUSD", "timeframe": "M5",
        "exported_at_utc": NOW.isoformat(),
        "records": [{
            "time_utc": ts.isoformat(), "open": 2500.0,
            "high": 2501.0, "low": 2499.0, "close": 2500.5,
            "tick_volume": 3, "spread_points": 10,
            "real_volume": 0, "closed": True,
        }],
    })


def test_same_source_repeat_is_idempotent():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    batch = example()
    one = import_batch(engine, batch, digest="abc", source_id="broker_demo_A",
                       broker_label="Broker A demo")
    two = import_batch(engine, batch, digest="abc", source_id="broker_demo_A",
                       broker_label="Broker A demo")
    assert one["inserted"] == 1
    assert two == {"inserted": 0, "already_imported": True}
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(StoredBar)) == 1
        assert session.scalar(select(func.count()).select_from(DataSource)) == 1
        assert session.scalar(select(func.count()).select_from(IngestionEvent)) == 1


def test_different_source_fails_closed_even_if_digest_same():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    batch = example()
    import_batch(engine, batch, digest="abc", source_id="broker_demo_A",
                 broker_label="Broker A demo")
    with pytest.raises(ValueError, match="another broker source"):
        import_batch(engine, batch, digest="abc", source_id="broker_demo_B",
                     broker_label="Broker B demo")


def test_legacy_without_source_cannot_mix_with_bound_history():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    batch = example()
    import_batch(engine, batch, digest="a", source_id="broker_demo_A",
                 broker_label="Broker A demo")
    with pytest.raises(ValueError, match="requires explicit source_id"):
        import_batch(engine, batch, digest="b")


def test_cannot_falsely_assign_source_to_legacy_db():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    import_batch(engine, example(), digest="a")
    with pytest.raises(ValueError, match="Legacy history"):
        import_batch(engine, example(), digest="b", source_id="new_source",
                     broker_label="Broker A demo")
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(DataSource)) == 0


def test_quality_preflight_is_mandatory_for_operator_path(tmp_path):
    from tools.ingest_verified_history import ingest_file

    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    payload = example().model_dump(mode="json")
    payload["exported_at_utc"] = (NOW - timedelta(days=2)).isoformat()
    payload["records"][0]["time_utc"] = (datetime.fromisoformat(payload["records"][0]["time_utc"]) - timedelta(days=2)).isoformat()
    file = tmp_path / "old.json"
    file.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="STALE_EXPORT"):
        ingest_file(engine, file, source_id="broker_demo_A", broker_label="Broker A demo")
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(ImportBatch)) == 0
        assert session.scalar(select(func.count()).select_from(DataSource)) == 0


def test_source_receipt_rolls_back_on_invalid_source_id():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    with pytest.raises(ValueError, match="Invalid source_id"):
        import_batch(engine, example(), digest="zzz", source_id="bad id",
                     broker_label="Broker A demo")
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(ImportBatch)) == 0
        assert session.scalar(select(func.count()).select_from(DataSource)) == 0

pytestmark = pytest.mark.usefixtures("legacy_synthetic_import")
