"""Synthetic replay tests: HTF close boundaries, lookahead and gap veto."""
from datetime import datetime, timedelta, timezone

import pytest

from app.history_models import Bar
from app.multi_timeframe_replay import analyze_as_of, replay

T0 = datetime(2026, 1, 5, 0, 0, tzinfo=timezone.utc)


def candle(minutes, close=10, high=11, low=9):
    return Bar(
        time_utc=T0 + timedelta(minutes=minutes),
        open=close, high=high, low=low, close=close,
        tick_volume=1, spread_points=0, real_volume=0, closed=True,
    )


def test_higher_timeframe_bar_is_hidden_until_full_close():
    frames = {"M5": [candle(0)], "H1": [candle(0)]}
    at_5 = analyze_as_of(frames, as_of_utc=T0 + timedelta(minutes=5), atr_period=1)
    assert [(f.timeframe, f.bars_available) for f in at_5.frames] == [("M5", 1), ("H1", 0)]
    at_60 = analyze_as_of(frames, as_of_utc=T0 + timedelta(minutes=60), atr_period=1)
    assert [(f.timeframe, f.bars_available) for f in at_60.frames] == [("M5", 1), ("H1", 1)]
    assert at_5.execution_allowed is False


def test_future_candles_do_not_change_past_snapshot():
    first = [candle(i * 5, high=11 + i, low=9 + i, close=10 + i) for i in range(5)]
    now = T0 + timedelta(minutes=15)
    before = analyze_as_of({"M5": first[:3]}, as_of_utc=now, atr_period=1)
    after = analyze_as_of({"M5": first}, as_of_utc=now, atr_period=1)
    assert before == after
    assert before.frames[0].bars_available == 3


def test_gap_flags_block_consensus():
    bars = [candle(0), candle(5), candle(20)]
    point = analyze_as_of({"M5": bars}, as_of_utc=T0 + timedelta(minutes=25), atr_period=1)
    assert point.frames[0].gaps_detected == 1
    assert point.frames[0].status == "GAP_REVIEW_REQUIRED"
    assert point.consensus == "UNKNOWN"


def test_short_history_remains_unknown():
    point = analyze_as_of({"M15": [candle(0)]}, as_of_utc=T0 + timedelta(minutes=15))
    assert point.frames[0].status == "INSUFFICIENT_DATA"
    assert point.consensus == "UNKNOWN"


def test_replay_chronology_and_boundary():
    frames = {"M5": [candle(0), candle(5)]}
    points = replay(frames, [T0 + timedelta(minutes=5), T0 + timedelta(minutes=10)], atr_period=1)
    assert [p.frames[0].bars_available for p in points] == [1, 2]
    assert all(not p.execution_allowed for p in points)
    with pytest.raises(ValueError, match="strictly increasing"):
        replay(frames, [T0, T0])


def test_reject_unsupported_timeframe_and_naive_as_of():
    with pytest.raises(ValueError, match="unsupported"):
        analyze_as_of({"D1": []}, as_of_utc=T0)
    with pytest.raises(ValueError, match="UTC"):
        analyze_as_of({"M5": []}, as_of_utc=T0.replace(tzinfo=None))


def test_reject_overlapping_or_unordered_bars():
    with pytest.raises(ValueError, match="overlapping"):
        analyze_as_of({"M15": [candle(0), candle(5)]}, as_of_utc=T0 + timedelta(minutes=20))
    with pytest.raises(ValueError, match="strictly increasing"):
        analyze_as_of({"M5": [candle(5), candle(0)]}, as_of_utc=T0 + timedelta(minutes=20))


def test_m15_h4_close_boundaries():
    frames = {"M15": [candle(0)], "H4": [candle(0)]}
    at_15 = analyze_as_of(frames, as_of_utc=T0 + timedelta(minutes=15))
    assert [e.bars_available for e in at_15.frames] == [1, 0]
    at_240 = analyze_as_of(frames, as_of_utc=T0 + timedelta(minutes=240))
    assert [e.bars_available for e in at_240.frames] == [1, 1]
