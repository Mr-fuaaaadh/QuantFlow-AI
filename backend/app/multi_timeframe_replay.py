"""As-of multi-timeframe closed-bar replay for synthetic research fixtures.

Bars are timestamped by UTC *open*. A higher-timeframe bar is visible only
after its entire duration has elapsed. No resampling or broker-session guesses.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Literal, Mapping, Sequence

from app.history_models import Bar
from app.technical_baselines import TechnicalSnapshot, analyze_closed_bars

TIMEFRAME_MINUTES: dict[str, int] = {"M5": 5, "M15": 15, "H1": 60, "H4": 240}


@dataclass(frozen=True)
class FrameEvidence:
    timeframe: str
    bars_available: int
    snapshot: TechnicalSnapshot
    gaps_detected: int
    status: Literal["RESEARCH_ONLY", "INSUFFICIENT_DATA", "GAP_REVIEW_REQUIRED"]


@dataclass(frozen=True)
class ReplayPoint:
    as_of_utc: datetime
    frames: tuple[FrameEvidence, ...]
    consensus: Literal["UP", "DOWN", "MIXED", "UNKNOWN"]
    execution_allowed: bool = False


def _utc_aware(value: datetime) -> bool:
    return value.tzinfo is not None and value.utcoffset() == timedelta(0)


def _validate_frame(timeframe: str, bars: Sequence[Bar]) -> None:
    if timeframe not in TIMEFRAME_MINUTES:
        raise ValueError("unsupported timeframe")
    step = timedelta(minutes=TIMEFRAME_MINUTES[timeframe])
    for i, bar in enumerate(bars):
        if not isinstance(bar, Bar) or bar.closed is not True or not _utc_aware(bar.time_utc):
            raise ValueError("validated UTC closed bars required")
        if i and bar.time_utc <= bars[i - 1].time_utc:
            raise ValueError("bar timestamps must be strictly increasing")
        if i and bar.time_utc - bars[i - 1].time_utc < step:
            raise ValueError("overlapping bars for timeframe")


def _gap_count(bars: Sequence[Bar], step: timedelta) -> int:
    return sum(
        (b.time_utc - a.time_utc) > step
        for a, b in zip(bars, bars[1:])
    )


def analyze_as_of(
    frames: Mapping[str, Sequence[Bar]],
    *,
    as_of_utc: datetime,
    left: int = 2,
    right: int = 2,
    atr_period: int = 14,
) -> ReplayPoint:
    """Only include bars with close time <= as_of; never use partial HTF bars.

    Gaps are flagged conservatively, not automatically treated as market errors.
    UNKNOWN/MIXED is not converted into a directional recommendation.
    """
    if not _utc_aware(as_of_utc):
        raise ValueError("as_of_utc must be timezone-aware UTC")
    if not frames:
        raise ValueError("at least one timeframe required")
    evidence: list[FrameEvidence] = []
    for timeframe in sorted(frames, key=lambda tf: TIMEFRAME_MINUTES.get(tf, -1)):
        bars = frames[timeframe]
        _validate_frame(timeframe, bars)
        step = timedelta(minutes=TIMEFRAME_MINUTES[timeframe])
        visible = [bar for bar in bars if bar.time_utc + step <= as_of_utc]
        gaps = _gap_count(visible, step)
        snapshot = analyze_closed_bars(visible, left=left, right=right, atr_period=atr_period)
        status: Literal["RESEARCH_ONLY", "INSUFFICIENT_DATA", "GAP_REVIEW_REQUIRED"]
        if gaps:
            status = "GAP_REVIEW_REQUIRED"
        else:
            status = snapshot.status
        evidence.append(FrameEvidence(timeframe, len(visible), snapshot, gaps, status))
    reliable = [e.snapshot.bias for e in evidence if e.status == "RESEARCH_ONLY"]
    if not reliable or any(e.status != "RESEARCH_ONLY" for e in evidence):
        consensus: Literal["UP", "DOWN", "MIXED", "UNKNOWN"] = "UNKNOWN"
    elif all(bias == reliable[0] and bias != "UNKNOWN" for bias in reliable):
        consensus = reliable[0]  # type: ignore[assignment]
    elif "UP" in reliable and "DOWN" in reliable:
        consensus = "MIXED"
    else:
        consensus = "UNKNOWN"
    return ReplayPoint(as_of_utc, tuple(evidence), consensus)


def replay(
    frames: Mapping[str, Sequence[Bar]],
    checkpoints_utc: Sequence[datetime],
    *,
    left: int = 2,
    right: int = 2,
    atr_period: int = 14,
) -> tuple[ReplayPoint, ...]:
    """Chronological snapshots; no strategy returns, fills or future labels."""
    if any(b <= a for a, b in zip(checkpoints_utc, checkpoints_utc[1:])):
        raise ValueError("replay checkpoints must be strictly increasing")
    return tuple(
        analyze_as_of(frames, as_of_utc=t, left=left, right=right, atr_period=atr_period)
        for t in checkpoints_utc
    )
