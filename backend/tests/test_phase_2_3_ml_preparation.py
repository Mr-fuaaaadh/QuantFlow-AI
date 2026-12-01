"""Phase 2.3 synthetic-only ML preparation regression tests."""
from datetime import datetime, timedelta, timezone

import pytest

from app.history_models import Bar
from app.ml_preparation import (
    FeatureRow, build_feature_rows, chronological_split, evaluate_constant_baseline,
)

T0 = datetime(2026, 1, 5, tzinfo=timezone.utc)


def candle(i, close=None):
    price = float(10 + i if close is None else close)
    return Bar(
        time_utc=T0 + timedelta(minutes=5 * i),
        open=price, high=price + 1, low=price - 1, close=price,
        tick_volume=1, spread_points=0, real_volume=0, closed=True,
    )


def row(i):
    return FeatureRow(T0 + timedelta(hours=i), "M5", 10.0, 2.0, 1.0, "UNKNOWN")


def test_feature_rows_use_only_closed_history():
    bars = [candle(i) for i in range(6)]
    at_15 = T0 + timedelta(minutes=15)
    before = build_feature_rows(bars[:3], [at_15], atr_period=1)
    after = build_feature_rows(bars, [at_15], atr_period=1)
    assert before == after
    assert before[0].close == 12
    assert before[0].close_minus_previous == 1
    assert not before[0].execution_allowed


def test_gaps_and_warmup_fail_closed():
    with pytest.raises(ValueError, match="insufficient"):
        build_feature_rows([candle(0)], [T0 + timedelta(minutes=5)], atr_period=1)
    with pytest.raises(ValueError, match="gapped"):
        build_feature_rows([candle(0), candle(2)], [T0 + timedelta(minutes=15)], atr_period=1)


def test_reject_duplicate_checkpoints():
    bars = [candle(i) for i in range(4)]
    checkpoint = T0 + timedelta(minutes=20)
    with pytest.raises(ValueError, match="strictly increasing"):
        build_feature_rows(bars, [checkpoint, checkpoint], atr_period=1)


def test_chronological_split_with_embargo():
    rows = [row(i) for i in (0, 1, 4, 5, 8, 9)]
    result = chronological_split(rows, train_count=2, validation_count=2, embargo=timedelta(hours=2))
    assert len(result.train) == len(result.validation) == len(result.test) == 2
    assert result.test[0].as_of_utc == T0 + timedelta(hours=8)


def test_split_rejects_embargo_violation():
    with pytest.raises(ValueError, match="embargo violated"):
        chronological_split([row(i) for i in range(6)], train_count=2, validation_count=2, embargo=timedelta(hours=1))


def test_split_rejects_unsorted_and_empty_partition():
    with pytest.raises(ValueError, match="chronological"):
        chronological_split([row(2), row(1), row(4)], train_count=1, validation_count=1, embargo=timedelta(minutes=1))
    with pytest.raises(ValueError, match="nonempty"):
        chronological_split([row(0), row(1)], train_count=1, validation_count=1, embargo=timedelta(minutes=1))


def test_baseline_only_learns_training_majority():
    score = evaluate_constant_baseline(["UP", "UP", "DOWN"], ["DOWN", "UP"])
    assert score.majority_class == "UP"
    assert score.count == 2
    assert score.accuracy == 0.5


def test_baseline_rejects_unknown_labels():
    with pytest.raises(ValueError, match="invalid label"):
        evaluate_constant_baseline(["UP"], ["BUY"])
