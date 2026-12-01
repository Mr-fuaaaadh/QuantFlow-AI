"""Synthetic-only Phase 2 regression checks; no broker data or DB imports."""
from datetime import datetime, timedelta, timezone

import pytest

from app.history_models import Bar
from app.technical_baselines import analyze_closed_bars, confirmed_pivots, latest_atr, structure_events


START = datetime(2026, 1, 5, tzinfo=timezone.utc)


def make_bars(highs, lows=None, closes=None):
    lows = lows if lows is not None else [h - 2 for h in highs]
    closes = closes if closes is not None else [(h + l) / 2 for h, l in zip(highs, lows)]
    return [
        Bar(
            time_utc=START + timedelta(minutes=5 * i),
            open=closes[i],
            high=highs[i],
            low=lows[i],
            close=closes[i],
            tick_volume=1,
            spread_points=0,
            real_volume=0,
            closed=True,
        )
        for i in range(len(highs))
    ]


def test_pivot_only_after_right_hand_candles():
    bars = make_bars([10, 11, 15, 12, 11], [8, 9, 10, 9, 8])
    assert confirmed_pivots(bars[:4], left=2, right=2) == ()
    pivots = confirmed_pivots(bars, left=2, right=2)
    assert [(p.kind, p.index, p.confirmed_index) for p in pivots] == [("HIGH", 2, 4)]


def test_tied_extrema_not_confirmed():
    bars = make_bars([10, 11, 15, 15, 11, 10])
    assert not any(p.kind == "HIGH" for p in confirmed_pivots(bars, left=1, right=1))


def test_atr_includes_previous_close_and_requires_warmup():
    bars = make_bars([11, 15, 14], [9, 13, 12], [10, 14, 13])
    assert latest_atr(bars[:2], period=2) is None
    assert latest_atr(bars, period=2) == pytest.approx(3.5)


def test_close_break_only_after_confirmation_and_once():
    bars = make_bars(
        [10, 11, 15, 12, 11, 16, 17, 18],
        [8, 9, 10, 9, 8, 11, 12, 13],
        [9, 10, 12, 10, 10, 15.5, 16, 17],
    )
    pivots = confirmed_pivots(bars, left=2, right=2)
    events = structure_events(bars, pivots)
    assert [(e.kind, e.index, e.broken_pivot_index) for e in events] == [("BOS_UP", 5, 2)]
    assert structure_events(bars[:5], confirmed_pivots(bars[:5], left=2, right=2)) == ()


def test_snapshot_is_research_only_even_with_break():
    bars = make_bars(
        [10, 11, 15, 12, 11, 16, 17, 18],
        [8, 9, 10, 9, 8, 11, 12, 13],
        [9, 10, 12, 10, 10, 15.5, 16, 17],
    )
    report = analyze_closed_bars(bars, atr_period=2)
    assert report.status == "RESEARCH_ONLY"
    assert report.execution_allowed is False
    assert report.bias == "UP"
    assert report.as_of_utc == bars[-1].time_utc


def test_empty_and_short_input_fail_closed():
    empty = analyze_closed_bars([])
    assert empty.status == "INSUFFICIENT_DATA"
    assert empty.bias == "UNKNOWN"
    assert empty.execution_allowed is False
    assert analyze_closed_bars(make_bars([10]), atr_period=14).atr is None


def test_reject_out_of_order_bars():
    bars = make_bars([10, 11, 12])
    with pytest.raises(ValueError, match="strictly increasing"):
        analyze_closed_bars([bars[1], bars[0]])


def test_reject_bad_windows_and_period():
    bars = make_bars([10, 11, 12])
    with pytest.raises(ValueError, match="positive"):
        confirmed_pivots(bars, left=0)
    with pytest.raises(ValueError, match="positive"):
        latest_atr(bars, period=0)


def test_invalid_pivot_is_not_trusted():
    bars = make_bars([10, 11, 15, 12, 11])
    pivot = confirmed_pivots(bars, left=2, right=2)[0]
    with pytest.raises(ValueError, match="invalid pivot confirmation"):
        structure_events(bars[:4], [pivot])
