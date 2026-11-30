"""Explicit opt-in broker wall-clock hypothesis; deterministic DST boundary tests."""
import importlib.util
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

MT5_TOOLS = Path(__file__).resolve().parents[2] / "mt5" / "tools"
sys.path.insert(0, str(MT5_TOOLS))
from server_wall_time import correct_records, normalize_server_wall_epoch

spec = importlib.util.spec_from_file_location("demo_export_wall_time_test", MT5_TOOLS / "export_demo_history.py")
exporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)


def epoch(iso):
    return datetime.fromisoformat(iso).replace(tzinfo=timezone.utc).timestamp()


def test_november_eet_observed_two_hour_offset():
    raw = epoch("2026-11-30T05:40:00")
    corrected, hours = normalize_server_wall_epoch(raw)
    assert hours == 2
    assert datetime.fromtimestamp(corrected, timezone.utc).isoformat() == "2026-11-30T03:40:00+00:00"


def test_july_eest_three_hour_offset():
    corrected, hours = normalize_server_wall_epoch(epoch("2026-07-15T13:40:00"))
    assert hours == 3
    assert datetime.fromtimestamp(corrected, timezone.utc).isoformat() == "2026-07-15T10:40:00+00:00"


def test_spring_forward_nonexistent_wall_clock_fails_closed():
    # Last Sunday in March: EET jumps from 02:59:59 to 04:00:00.
    with pytest.raises(ValueError, match="ambiguous or nonexistent"):
        normalize_server_wall_epoch(epoch("2026-03-29T03:30:00"))


def test_autumn_repeated_hour_is_ambiguous_and_fails_closed():
    # Last Sunday in October: 03:00-03:59 occurs twice, EEST then EET.
    with pytest.raises(ValueError, match="ambiguous or nonexistent"):
        normalize_server_wall_epoch(epoch("2026-10-25T03:30:00"))


def test_tick_epoch_and_time_msc_consistent_after_conversion():
    raw = epoch("2026-11-30T05:47:53")
    rec = {"time_utc": datetime.fromtimestamp(raw, timezone.utc).isoformat(),
           "time_msc": int(raw * 1000) + 217, "bid": 1.1, "ask": 1.2, "flags": 0}
    result, audit = correct_records([rec], timeframe="TICK")
    assert result[0]["time_msc"] == rec["time_msc"] - 7200000
    assert result[0]["time_utc"] == "2026-11-30T03:47:53+00:00"
    assert audit[0]["assumed_offset_hours"] == 2
    assert rec["time_msc"] == int(raw * 1000) + 217


class FakeMT5:
    ACCOUNT_TRADE_MODE_DEMO = 1
    TIMEFRAME_M5 = 5
    def __init__(self, raw):
        self.raw = raw
        self.shutdown_count = 0
    def initialize(self):
        return True
    def account_info(self):
        return SimpleNamespace(trade_mode=1)
    def symbol_select(self, symbol, enabled):
        return True
    def symbol_info(self, symbol):
        return SimpleNamespace(name=symbol)
    def copy_rates_from_pos(self, symbol, timeframe, start, count):
        return [{"time": int(self.raw), "open": 2500.0, "high": 2502.0,
                 "low": 2499.0, "close": 2501.0,
                 "tick_volume": 10, "spread": 8, "real_volume": 0}]
    def shutdown(self):
        self.shutdown_count += 1


def test_default_export_rejects_future_bars(monkeypatch):
    monkeypatch.setattr(exporter, "datetime", SimpleNamespace(
        now=lambda tz: datetime(2026, 11, 30, 3, 47, tzinfo=timezone.utc),
        fromtimestamp=datetime.fromtimestamp))
    fake = FakeMT5(epoch("2026-11-30T05:40:00"))
    with pytest.raises(RuntimeError, match="Future-dated history"):
        exporter.export_history(fake, "XAUUSD", "M5", 1)
    assert fake.shutdown_count == 1


def test_explicit_export_converts_with_audit(monkeypatch):
    monkeypatch.setattr(exporter, "datetime", SimpleNamespace(
        now=lambda tz: datetime(2026, 11, 30, 3, 47, tzinfo=timezone.utc),
        fromtimestamp=datetime.fromtimestamp))
    audit = []
    fake = FakeMT5(epoch("2026-11-30T05:40:00"))
    result = exporter.export_history(fake, "XAUUSD", "M5", 1,
        timestamp_policy="explicit-eet-eest-wall-clock", audit=audit)
    assert result["records"][0]["time_utc"] == "2026-11-30T03:40:00+00:00"
    assert audit[0]["raw_time_utc_interpretation"] == "2026-11-30T05:40:00+00:00"
    assert result["exported_at_utc"] == "2026-11-30T03:47:00+00:00"
    assert fake.shutdown_count == 1
