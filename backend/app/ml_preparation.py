"""Synthetic-only, point-in-time ML preparation contracts; no model training.

Features at a checkpoint use closed bars only. Targets are intentionally absent:
future outcomes must never enter feature rows or chronological split decisions.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from math import isfinite
from typing import Literal, Sequence

from app.history_models import Bar
from app.multi_timeframe_replay import TIMEFRAME_MINUTES, analyze_as_of


@dataclass(frozen=True)
class FeatureRow:
    as_of_utc: datetime
    timeframe: str
    close: float
    atr: float
    close_minus_previous: float
    bias: Literal["UP", "DOWN", "UNKNOWN"]
    execution_allowed: bool = False


@dataclass(frozen=True)
class ChronologicalSplit:
    train: tuple[FeatureRow, ...]
    validation: tuple[FeatureRow, ...]
    test: tuple[FeatureRow, ...]
    embargo: timedelta


def build_feature_rows(
    bars: Sequence[Bar],
    checkpoints_utc: Sequence[datetime],
    *,
    timeframe: str = "M5",
    atr_period: int = 14,
) -> tuple[FeatureRow, ...]:
    """Reject incomplete/gapped history; exclude future and unclosed bars."""
    if timeframe not in TIMEFRAME_MINUTES:
        raise ValueError("unsupported timeframe")
    if atr_period < 1:
        raise ValueError("ATR period must be positive")
    if any(b <= a for a, b in zip(checkpoints_utc, checkpoints_utc[1:])):
        raise ValueError("checkpoints must be strictly increasing")
    step = timedelta(minutes=TIMEFRAME_MINUTES[timeframe])
    rows: list[FeatureRow] = []
    for checkpoint in checkpoints_utc:
        point = analyze_as_of(
            {timeframe: bars}, as_of_utc=checkpoint, atr_period=atr_period
        )
        frame = point.frames[0]
        if frame.status != "RESEARCH_ONLY":
            raise ValueError("insufficient or gapped evidence; feature extraction denied")
        visible = [bar for bar in bars if bar.time_utc + step <= checkpoint]
        if len(visible) < 2 or frame.snapshot.atr is None:
            raise ValueError("insufficient closed-bar history")
        close = visible[-1].close
        delta = close - visible[-2].close
        if not all(isfinite(v) for v in (close, delta, frame.snapshot.atr)):
            raise ValueError("non-finite feature")
        rows.append(
            FeatureRow(
                as_of_utc=checkpoint,
                timeframe=timeframe,
                close=close,
                atr=frame.snapshot.atr,
                close_minus_previous=delta,
                bias=frame.snapshot.bias,
            )
        )
    return tuple(rows)


def chronological_split(
    rows: Sequence[FeatureRow],
    *,
    train_count: int,
    validation_count: int,
    embargo: timedelta,
) -> ChronologicalSplit:
    """Disjoint chronological partitions with an explicit time embargo.

    Test is always the untouched suffix. Labels/horizons are out of scope;
    embargo must be selected after a future label horizon is defined.
    """
    if train_count < 1 or validation_count < 1 or len(rows) <= train_count + validation_count:
        raise ValueError("nonempty train, validation and test required")
    if embargo <= timedelta(0):
        raise ValueError("positive embargo required")
    if any(row.execution_allowed for row in rows):
        raise ValueError("execution-enabled rows forbidden")
    if any(b.as_of_utc <= a.as_of_utc for a, b in zip(rows, rows[1:])):
        raise ValueError("feature rows must be strictly chronological")
    if len({row.timeframe for row in rows}) != 1:
        raise ValueError("mixed timeframes require separate splits")
    train = tuple(rows[:train_count])
    validation = tuple(rows[train_count:train_count + validation_count])
    test = tuple(rows[train_count + validation_count:])
    if validation[0].as_of_utc - train[-1].as_of_utc <= embargo:
        raise ValueError("train/validation embargo violated")
    if test[0].as_of_utc - validation[-1].as_of_utc <= embargo:
        raise ValueError("validation/test embargo violated")
    return ChronologicalSplit(train, validation, test, embargo)


@dataclass(frozen=True)
class BaselineEvaluation:
    count: int
    majority_class: str
    accuracy: float


def evaluate_constant_baseline(
    training_labels: Sequence[str], evaluation_labels: Sequence[str]
) -> BaselineEvaluation:
    """Offline reference only; no fitted model, probabilities or trading claims."""
    allowed = {"UP", "DOWN", "FLAT"}
    if not training_labels or not evaluation_labels:
        raise ValueError("nonempty label sets required")
    if any(label not in allowed for label in (*training_labels, *evaluation_labels)):
        raise ValueError("invalid label")
    majority = max(sorted(allowed), key=lambda label: training_labels.count(label))
    accuracy = sum(label == majority for label in evaluation_labels) / len(evaluation_labels)
    return BaselineEvaluation(len(evaluation_labels), majority, accuracy)
