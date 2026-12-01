"""Synthetic Phase 2.6 tests: time hypotheses never become data approval."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from app.candle_alignment_audit import AlignmentSource, audit_candle_alignment
from app.dataset_quality import DatasetProvenance, inspect_dataset
from app.history_models import Bar

START = datetime(2026, 1, 5, tzinfo=timezone.utc)
CAPTURED = START + timedelta(hours=6)


def candle(minute, *, shift_price=0.0):
    mid = 1.09 + shift_price
    return Bar(
        time_utc=START + timedelta(minutes=minute),
        open=mid, high=mid + 0.0002, low=mid - 0.0002,
        close=mid + 0.0001, tick_volume=10, spread_points=2,
        real_volume=0, closed=True,
    )


def candles(start=0, count=4, shift_price=0.0):
    return [candle(start + 5 * i, shift_price=shift_price) for i in range(count)]


def source(role, **updates):
    props = dict(
        kind=("MT5_DEMO_CANDIDATE_UTC" if role == "mt5"
              else "REFERENCE_REPORTED_UTC"),
        symbol="EURUSD",
        provider_reference=("metaquotes-demo" if role == "mt5" else "ice-indicative"),
        feed_kind=("BROKER_OTC_DEMO" if role == "mt5" else "INDICATIVE"),
        captured_at_utc=CAPTURED,
        rights_verified=True,
        independence_claimed=(role == "reference"),
    )
    props.update(updates)
    return AlignmentSource(**props)


def audit(mt5_bars=None, reference_bars=None, **kwargs):
    return audit_candle_alignment(
        candles() if mt5_bars is None else mt5_bars,
        candles() if reference_bars is None else reference_bars,
        mt5=kwargs.pop("mt5", source("mt5")),
        reference=kwargs.pop("reference", source("reference")),
        as_of_utc=kwargs.pop("as_of_utc", CAPTURED),
        **kwargs,
    )


def test_perfect_synthetic_alignment_still_requires_human_review():
    report = audit()
    assert report.matched_candle_count == 4
    assert report.unmatched_mt5_count == report.unmatched_reference_count == 0
    assert report.maximum_absolute_ohlc_difference == 0
    assert report.findings == ()
    assert report.status == "HUMAN_REVIEW_REQUIRED"
    for name in (
        "independent_utc_verified", "historical_dst_verified",
        "broker_sessions_verified", "accepted_for_research",
        "database_import_authorized", "training_authorized",
        "execution_allowed",
    ):
        assert getattr(report, name) is False


def test_two_hour_shift_is_only_an_explicit_hypothesis():
    broker = candles(start=120)
    reference = candles()
    without_shift = audit(broker, reference)
    assert without_shift.matched_candle_count == 0
    assert "INSUFFICIENT_MATCHED_CANDLES" in without_shift.findings
    report = audit(broker, reference, candidate_shift_minutes=-120)
    assert report.candidate_shift_minutes == -120
    assert report.matched_candle_count == 4
    assert report.matched[0].mt5_candidate_open_utc == START + timedelta(hours=2)
    assert report.matched[0].reference_reported_open_utc == START
    assert report.status == "HUMAN_REVIEW_REQUIRED"
    assert not report.independent_utc_verified


def test_price_difference_and_user_supplied_tolerance():
    report = audit(reference_bars=candles(shift_price=0.002))
    assert report.matched_candle_count == 4
    assert report.findings == ()
    assert report.maximum_absolute_ohlc_difference == pytest.approx(0.002)
    flagged = audit(reference_bars=candles(shift_price=0.002), price_tolerance=0.001)
    assert "OHLC_DIVERGENCE_REVIEW_REQUIRED" in flagged.findings
    assert flagged.status == "BLOCKED"


def test_partial_overlap_counts_unmatched_candles_without_inventing_matches():
    report = audit(reference_bars=candles(count=3))
    assert report.matched_candle_count == 3
    assert report.unmatched_mt5_count == 1
    assert report.unmatched_reference_count == 0
    assert "UNMATCHED_CANDLE_TIMES" in report.findings


def test_reference_and_broker_gaps_require_review():
    broker = [candle(0), candle(5), candle(15)]
    reference = [candle(0), candle(5), candle(15)]
    report = audit(broker, reference)
    assert "MT5_UNCLASSIFIED_GAPS" in report.findings
    assert "REFERENCE_UNCLASSIFIED_GAPS" in report.findings
    assert report.status == "BLOCKED"


def test_unverified_rights_and_independence_block():
    report = audit(
        mt5=source("mt5", rights_verified=False),
        reference=source("reference", independence_claimed=False),
    )
    assert "SOURCE_RIGHTS_UNVERIFIED" in report.findings
    assert "REFERENCE_INDEPENDENCE_UNREVIEWED" in report.findings
    assert not report.training_authorized


def test_same_provider_label_not_accepted_as_independent():
    report = audit(reference=source("reference", provider_reference="metaquotes-demo"))
    assert "REFERENCE_INDEPENDENCE_UNREVIEWED" in report.findings


def test_empty_reference_and_minimum_pairs_block():
    empty = audit(reference_bars=[])
    assert "MISSING_CANDLES" in empty.findings
    assert "INSUFFICIENT_MATCHED_CANDLES" in empty.findings
    assert empty.maximum_absolute_ohlc_difference is None
    sparse = audit(mt5_bars=candles(count=2), reference_bars=candles(count=2))
    assert sparse.matched_candle_count == 2
    assert "INSUFFICIENT_MATCHED_CANDLES" in sparse.findings


@pytest.mark.parametrize("bad_source", [
    source("reference", symbol="XAUUSD"),
    source("mt5"),
    source("reference", timeframe="H1"),
])
def test_invalid_reference_identity_or_role_rejected(bad_source):
    with pytest.raises(ValueError, match="symbol|source roles|M5"):
        audit(reference=bad_source)


def test_mt5_requires_demo_feed_role():
    with pytest.raises(ValueError, match="demo broker"):
        audit(mt5=source("mt5", feed_kind="INDICATIVE"))


def test_bars_must_be_unique_chronological_and_m5_aligned():
    for bad in ([candle(0), candle(0)], [candle(5), candle(0)]):
        with pytest.raises(ValueError, match="duplicate or unordered"):
            audit(mt5_bars=bad)
    with pytest.raises(ValueError, match="five-minute"):
        audit(reference_bars=[candle(1)])


def test_unclosed_or_future_candles_are_rejected():
    with pytest.raises(ValueError, match="not-yet-closed"):
        audit(reference=source("reference", captured_at_utc=START + timedelta(minutes=2)))
    with pytest.raises(ValueError, match="future-dated"):
        audit(reference=source("reference", captured_at_utc=CAPTURED + timedelta(minutes=1)))
    with pytest.raises(ValueError, match="explicit UTC"):
        audit(as_of_utc=CAPTURED.replace(tzinfo=None))


@pytest.mark.parametrize("params,match", [
    ({"candidate_shift_minutes": 121}, "five-minute"),
    ({"candidate_shift_minutes": 845}, "five-minute"),
    ({"candidate_shift_minutes": True}, "five-minute"),
    ({"minimum_pairs": 2}, "at least three"),
    ({"minimum_pairs": True}, "at least three"),
    ({"price_tolerance": -1}, "nonnegative"),
    ({"price_tolerance": float("nan")}, "nonnegative"),
    ({"price_tolerance": True}, "nonnegative"),
])
def test_parameter_validation_rejects_unsafe_hypotheses(params, match):
    with pytest.raises(ValueError, match=match):
        audit(**params)


def test_dataset_fingerprint_matches_phase_2_4_convention():
    bars = candles()
    report = audit(mt5_bars=bars)
    quality = inspect_dataset(
        bars,
        DatasetProvenance(
            source="mt5-demo", broker_symbol="EURUSD",
            timeframe="M5", provider_reference="synthetic",
            exported_at_utc=CAPTURED,
        ),
        as_of_utc=CAPTURED,
    )
    assert report.mt5_fingerprint_sha256 == quality.fingerprint_sha256
    changed = audit(mt5_bars=candles(shift_price=0.0001))
    assert changed.mt5_fingerprint_sha256 != report.mt5_fingerprint_sha256


def test_no_reference_provider_or_naive_capture_is_rejected():
    with pytest.raises(ValueError, match="provider reference"):
        audit(reference=source("reference", provider_reference=" "))
    with pytest.raises(ValueError, match="explicit UTC"):
        audit(mt5=source("mt5", captured_at_utc=CAPTURED.replace(tzinfo=None)))
