import json
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.market_data import MarketSnapshot, SnapshotUnavailable, read_latest_snapshot


NOW = datetime(2026, 11, 28, 10, 0, tzinfo=timezone.utc)


def valid_data():
    return {
        "schema_version": "1.0",
        "source": "mt5-demo",
        "symbol": "XAUUSD",
        "broker_symbol": "XAUUSD",
        "observed_at_utc": (NOW - timedelta(seconds=1)).isoformat(),
        "collected_at_utc": NOW.isoformat(),
        "bid": 2500.00, "ask": 2500.20, "digits": 2, "point": 0.01,
        "spread_points": 20.0, "tick_size": 0.01, "volume_min": 0.01,
        "volume_max": 100.0, "volume_step": 0.01,
    }


def test_valid_snapshot():
    assert MarketSnapshot.model_validate(valid_data()).symbol == "XAUUSD"


@pytest.mark.parametrize("change", [
    {"source": "mt5-live"},
    {"ask": 2499.5},
    {"spread_points": 10.0},
    {"volume_step": 0},
    {"observed_at_utc": "2026-11-28T10:00:00"},
    {"volume_max": 0.001},
    {"bid": float("nan")},
])
def test_reject_invalid_snapshots(change):
    with pytest.raises(ValidationError):
        MarketSnapshot.model_validate({**valid_data(), **change})


def test_missing_configuration_fails_closed(monkeypatch):
    monkeypatch.delenv("QUANTFLOW_MARKET_SNAPSHOT_FILE", raising=False)
    with pytest.raises(SnapshotUnavailable):
        read_latest_snapshot("XAUUSD", now=NOW)


def test_private_local_export(monkeypatch, tmp_path):
    path = tmp_path / "quotes.jsonl"
    path.write_text(json.dumps(valid_data()) + "\n")
    monkeypatch.setenv("QUANTFLOW_MARKET_SNAPSHOT_FILE", str(path))
    assert read_latest_snapshot("XAUUSD", now=NOW).bid == 2500.0
    with pytest.raises(SnapshotUnavailable):
        read_latest_snapshot("EURUSD", now=NOW)
    with pytest.raises(SnapshotUnavailable):
        read_latest_snapshot("XAUUSD", now=NOW + timedelta(minutes=1))


def test_malformed_trailing_line_fails_closed(monkeypatch, tmp_path):
    path = tmp_path / "quotes.jsonl"
    path.write_text(json.dumps(valid_data()) + "\n" + "{not-json}\n")
    monkeypatch.setenv("QUANTFLOW_MARKET_SNAPSHOT_FILE", str(path))
    with pytest.raises(SnapshotUnavailable):
        read_latest_snapshot("XAUUSD", now=NOW)
