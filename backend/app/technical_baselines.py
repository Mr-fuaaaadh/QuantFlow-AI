"""Deterministic closed-bar technical research baselines.

Pure calculations only: no MT5, database, network, execution or model training.
Pivots become visible only after right-hand confirmation candles have closed.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Sequence

from app.history_models import Bar


@dataclass(frozen=True)
class Pivot:
    kind: Literal["HIGH", "LOW"]
    index: int
    confirmed_index: int
    time_utc: datetime
    price: float


@dataclass(frozen=True)
class StructureEvent:
    kind: Literal["BOS_UP", "BOS_DOWN", "CHOCH_UP", "CHOCH_DOWN"]
    index: int
    time_utc: datetime
    broken_pivot_index: int
    level: float


@dataclass(frozen=True)
class TechnicalSnapshot:
    as_of_utc: datetime | None
    atr: float | None
    confirmed_pivots: tuple[Pivot, ...]
    structure_events: tuple[StructureEvent, ...]
    bias: Literal["UP", "DOWN", "UNKNOWN"]
    status: Literal["RESEARCH_ONLY", "INSUFFICIENT_DATA"]
    execution_allowed: bool = False


def _validate_bars(bars: Sequence[Bar]) -> None:
    if any(not isinstance(bar, Bar) or bar.closed is not True for bar in bars):
        raise ValueError("only validated closed Bar objects are accepted")
    if any(a.time_utc >= b.time_utc for a, b in zip(bars, bars[1:])):
        raise ValueError("bar timestamps must be strictly increasing")


def confirmed_pivots(
    bars: Sequence[Bar], *, left: int = 2, right: int = 2
) -> tuple[Pivot, ...]:
    """Strict local extrema; ties are not pivots; confirmation never backdates availability."""
    _validate_bars(bars)
    if left < 1 or right < 1:
        raise ValueError("pivot windows must be positive")
    found: list[Pivot] = []
    for i in range(left, len(bars) - right):
        neighbors = list(bars[i - left:i]) + list(bars[i + 1:i + right + 1])
        if all(bars[i].high > bar.high for bar in neighbors):
            found.append(Pivot("HIGH", i, i + right, bars[i].time_utc, bars[i].high))
        if all(bars[i].low < bar.low for bar in neighbors):
            found.append(Pivot("LOW", i, i + right, bars[i].time_utc, bars[i].low))
    return tuple(sorted(found, key=lambda p: (p.confirmed_index, p.index, p.kind)))


def latest_atr(bars: Sequence[Bar], *, period: int = 14) -> float | None:
    """Simple mean true range, requiring period+1 closed bars (prior close included)."""
    _validate_bars(bars)
    if period < 1:
        raise ValueError("ATR period must be positive")
    if len(bars) <= period:
        return None
    ranges = [
        max(
            bars[i].high - bars[i].low,
            abs(bars[i].high - bars[i - 1].close),
            abs(bars[i].low - bars[i - 1].close),
        )
        for i in range(len(bars) - period, len(bars))
    ]
    return sum(ranges) / period


def structure_events(
    bars: Sequence[Bar], pivots: Sequence[Pivot]
) -> tuple[StructureEvent, ...]:
    """Close-only breaks of the most recently confirmed high/low.

    A pivot cannot be broken on its own confirmation candle. Each pivot can
    generate at most one break; CHoCH is a change from the previous break bias,
    not a claim of institutional order flow.
    """
    _validate_bars(bars)
    events: list[StructureEvent] = []
    high: Pivot | None = None
    low: Pivot | None = None
    used: set[tuple[str, int]] = set()
    bias: Literal["UP", "DOWN", "UNKNOWN"] = "UNKNOWN"
    by_confirmation: dict[int, list[Pivot]] = {}
    for p in pivots:
        if p.index < 0 or p.confirmed_index <= p.index or p.confirmed_index >= len(bars):
            raise ValueError("invalid pivot confirmation")
        if p.price != (bars[p.index].high if p.kind == "HIGH" else bars[p.index].low):
            raise ValueError("pivot does not match input bars")
        by_confirmation.setdefault(p.confirmed_index, []).append(p)
    for i, bar in enumerate(bars):
        # Existing confirmed pivots are eligible; today's newly confirmed pivots are not.
        if high is not None and i > high.confirmed_index and bar.close > high.price and ("HIGH", high.index) not in used:
            events.append(StructureEvent("CHOCH_UP" if bias == "DOWN" else "BOS_UP", i, bar.time_utc, high.index, high.price))
            used.add(("HIGH", high.index))
            bias = "UP"
        elif low is not None and i > low.confirmed_index and bar.close < low.price and ("LOW", low.index) not in used:
            events.append(StructureEvent("CHOCH_DOWN" if bias == "UP" else "BOS_DOWN", i, bar.time_utc, low.index, low.price))
            used.add(("LOW", low.index))
            bias = "DOWN"
        for pivot in by_confirmation.get(i, []):
            if pivot.kind == "HIGH":
                high = pivot
            else:
                low = pivot
    return tuple(events)


def analyze_closed_bars(
    bars: Sequence[Bar], *, left: int = 2, right: int = 2, atr_period: int = 14
) -> TechnicalSnapshot:
    """Research-only snapshot; not a signal or authorization to import data."""
    _validate_bars(bars)
    pivots = confirmed_pivots(bars, left=left, right=right)
    events = structure_events(bars, pivots)
    atr = latest_atr(bars, period=atr_period)
    bias: Literal["UP", "DOWN", "UNKNOWN"] = "UNKNOWN"
    if events:
        bias = "UP" if events[-1].kind.endswith("UP") else "DOWN"
    return TechnicalSnapshot(
        as_of_utc=bars[-1].time_utc if bars else None,
        atr=atr,
        confirmed_pivots=pivots,
        structure_events=events,
        bias=bias,
        status="RESEARCH_ONLY" if atr is not None else "INSUFFICIENT_DATA",
    )
