from datetime import datetime, timedelta, timezone

import pytest

from app.data_quality import assess_batch
from app.history_models import HistoryBatch


NOW = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)


def bars(*offsets, volume=5):
    records = []
    for minutes in offsets:
        t = NOW - timedelta(minutes=minutes)
        records.append({
            "time_utc": t.isoformat(),
            "open": 2500.0, "high": 2501.0, "low": 2499.0, "close": 2500.5,
            "tick_volume": volume, "spread_points": 10, "real_volume": 0,
            "closed": True,
        })
    return HistoryBatch.model_validate({
        "schema_version": "1.0", "source": "mt5-demo",
        "broker_symbol": "XAUUSD", "timeframe": "M5",
        "exported_at_utc": NOW.isoformat(), "records": records,
    })


def test_fresh_regular_closed_bars_are_accepted():
    report = assess_batch(bars(15, 10, 5), now=NOW)
    assert report.accepted_for_research
    assert report.issues == []


def test_weekend_gap_is_flagged_without_claiming_market_was_open():
    report = assess_batch(bars(65, 5), now=NOW)
    assert not report.accepted_for_research
    assert report.issues[0].code == "BAR_GAP"
    assert "market closure" in report.issues[0].message


def test_stale_export_is_rejected():
    report = assess_batch(bars(15, 10, 5), now=NOW + timedelta(days=2))
    assert not report.accepted_for_research
    assert report.issues[0].code == "STALE_EXPORT"


def test_zero_volume_needs_review():
    report = assess_batch(bars(10, 5, volume=0), now=NOW)
    assert not report.accepted_for_research
    assert any(x.code == "ZERO_TICK_VOLUME" for x in report.issues)


def test_future_export_is_rejected():
    report = assess_batch(bars(10, 5), now=NOW - timedelta(seconds=4))
    assert not report.accepted_for_research
    assert report.issues[0].code == "FUTURE_EXPORT"


def test_now_must_be_utc_aware():
    with pytest.raises(ValueError):
        assess_batch(bars(10, 5), now=datetime(2026, 11, 28, 12))


def test_invalid_threshold_is_rejected():
    with pytest.raises(ValueError):
        assess_batch(bars(10, 5), now=NOW, max_export_age_hours=0)


def test_large_relative_tick_spread_flagged():
    ts = NOW - timedelta(seconds=10)
    batch = HistoryBatch.model_validate({
        "schema_version": "1.0", "source": "mt5-demo",
        "broker_symbol": "EURUSD", "timeframe": "TICK",
        "exported_at_utc": NOW.isoformat(),
        "records": [{
            "time_utc": ts.isoformat(),
            "time_msc": int(ts.timestamp() * 1000),
            "bid": 1.1, "ask": 1.2, "flags": 6,
        }],
    })
    report = assess_batch(batch, now=NOW)
    assert not report.accepted_for_research
    assert any(x.code == "LARGE_RELATIVE_SPREAD" for x in report.issues)
