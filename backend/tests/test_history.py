import json
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.history_models import HistoryBatch
from app.history_store import (
    StoredBar, StoredTick, import_batch, initialize_schema, load_batch_file,
)


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def bar(stamp, price=2500.0):
    return {
        "time_utc": stamp.isoformat(), "open": price, "high": price + 1,
        "low": price - 1, "close": price + 0.25,
        "tick_volume": 10, "spread_points": 12,
        "real_volume": 0, "closed": True,
    }


def batch(*records, timeframe="M5"):
    return {
        "schema_version": "1.0", "source": "mt5-demo",
        "broker_symbol": "XAUUSD", "timeframe": timeframe,
        "exported_at_utc": NOW.isoformat(), "records": list(records),
    }


def tick(ms, bid=2500.0):
    return {
        "time_utc": datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat(),
        "time_msc": ms, "bid": bid, "ask": bid + 0.2, "flags": 6,
    }


def test_two_closed_bars_and_atomic_duplicate_import(tmp_path):
    first = bar(NOW - timedelta(minutes=10))
    second = bar(NOW - timedelta(minutes=5))
    obj = batch(first, second)
    p = tmp_path / "history.json"
    p.write_text(json.dumps(obj))
    validated, digest = load_batch_file(p)
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    assert import_batch(engine, validated, digest=digest)["inserted"] == 2
    assert import_batch(engine, validated, digest=digest)["already_imported"]
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(StoredBar)) == 2


def test_overlapping_batches_skip_duplicate_rows():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    a = HistoryBatch.model_validate(batch(bar(NOW - timedelta(minutes=10))))
    b = HistoryBatch.model_validate(batch(
        bar(NOW - timedelta(minutes=10)), bar(NOW - timedelta(minutes=5))
    ))
    assert import_batch(engine, a, digest="a")["inserted"] == 1
    assert import_batch(engine, b, digest="b")["inserted"] == 1


def test_tick_records_and_storage():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    initialize_schema(engine)
    ms = int((NOW - timedelta(seconds=10)).timestamp() * 1000)
    obj = HistoryBatch.model_validate(batch(tick(ms), tick(ms+100), timeframe="TICK"))
    assert import_batch(engine, obj, digest="t")["inserted"] == 2
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(StoredTick)) == 2


@pytest.mark.parametrize("alter", [
    lambda x: x.update(source="mt5-live"),
    lambda x: x.update(timeframe="TICK"),
    lambda x: x["records"][0].update(closed=False),
    lambda x: x["records"][0].update(high=1),
    lambda x: x["records"][0].update(time_utc="2026-11-28T10:00:00"),
    lambda x: x.update(records=[]),
])
def test_invalid_batch_rejected(alter):
    obj = batch(bar(NOW - timedelta(minutes=5)))
    alter(obj)
    with pytest.raises(ValidationError):
        HistoryBatch.model_validate(obj)


def test_duplicate_or_out_of_order_times_rejected():
    record = bar(NOW - timedelta(minutes=5))
    with pytest.raises(ValidationError):
        HistoryBatch.model_validate(batch(record, record))


def test_file_size_limit(tmp_path):
    p = tmp_path / "bad.json"
    p.write_bytes(b"x" * 3000001)
    with pytest.raises(ValueError):
        load_batch_file(p)

pytestmark = pytest.mark.usefixtures("legacy_synthetic_import")
