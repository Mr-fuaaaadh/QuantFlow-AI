"""Synthetic dataset quality gates: all reports remain unapproved."""
from datetime import datetime, timedelta, timezone

import pytest

from app.dataset_quality import DatasetProvenance, inspect_dataset
from app.history_models import Bar

T0 = datetime(2026, 1, 5, tzinfo=timezone.utc)


def bar(minutes):
    return Bar(
        time_utc=T0 + timedelta(minutes=minutes),
        open=10, high=11, low=9, close=10,
        tick_volume=1, spread_points=0, real_volume=0, closed=True,
    )


def provenance(**changes):
    fields = dict(
        source="mt5-demo", broker_symbol="XAUUSD", timeframe="M5",
        provider_reference="synthetic-fixture", exported_at_utc=T0 + timedelta(hours=1),
    )
    fields.update(changes)
    return DatasetProvenance(**fields)


def test_default_provenance_blocks():
    result = inspect_dataset([bar(0), bar(5)], provenance(), as_of_utc=T0 + timedelta(hours=1))
    assert "TIMEZONE_UNVERIFIED" in result.flags
    assert "SESSION_UNVERIFIED" in result.flags
    assert "RIGHTS_UNVERIFIED" in result.flags
    assert result.status == "BLOCKED"
    assert not result.training_authorized
    assert not result.database_import_authorized


def test_verified_metadata_still_requires_separate_approval():
    p = provenance(broker_timezone_verified=True, session_calendar_verified=True, rights_verified=True)
    result = inspect_dataset([bar(0), bar(5)], p, as_of_utc=T0 + timedelta(hours=1))
    assert result.flags == ()
    assert result.status == "REVIEW_REQUIRED"
    assert not result.accepted_for_research
    assert not result.training_authorized
    assert not result.execution_allowed


def test_gap_detection_and_no_calendar_guessing():
    result = inspect_dataset([bar(0), bar(10)], provenance(), as_of_utc=T0 + timedelta(hours=1))
    assert result.gap_count == 1
    assert "GAPPED" in result.flags


def test_duplicate_and_unsorted_detected():
    duplicate = inspect_dataset([bar(0), bar(0)], provenance(), as_of_utc=T0 + timedelta(hours=1))
    assert "DUPLICATED" in duplicate.flags
    unordered = inspect_dataset([bar(5), bar(0)], provenance(), as_of_utc=T0 + timedelta(hours=1))
    assert "UNSORTED" in unordered.flags


def test_future_and_unclosed_export():
    p = provenance(exported_at_utc=T0 + timedelta(minutes=2))
    result = inspect_dataset([bar(0)], p, as_of_utc=T0 + timedelta(minutes=3))
    assert "UNCLOSED_AT_EXPORT" in result.flags
    assert "FUTURE_BAR" in result.flags


def test_fingerprint_is_stable_and_sensitive_to_records():
    p = provenance()
    first = inspect_dataset([bar(0)], p, as_of_utc=T0 + timedelta(hours=1))
    second = inspect_dataset([bar(0)], p, as_of_utc=T0 + timedelta(hours=1))
    changed = inspect_dataset([bar(5)], p, as_of_utc=T0 + timedelta(hours=1))
    assert first.fingerprint_sha256 == second.fingerprint_sha256
    assert first.fingerprint_sha256 != changed.fingerprint_sha256


def test_empty_records_fail_closed():
    result = inspect_dataset([], provenance(), as_of_utc=T0 + timedelta(hours=1))
    assert "MISSING" in result.flags
    assert result.record_count == 0


def test_reject_future_export_and_missing_provenance():
    with pytest.raises(ValueError, match="future-dated"):
        inspect_dataset([], provenance(exported_at_utc=T0 + timedelta(hours=2)), as_of_utc=T0)
    with pytest.raises(ValueError, match="provider reference"):
        inspect_dataset([], provenance(provider_reference=" "), as_of_utc=T0 + timedelta(hours=1))


def test_reject_naive_time_and_unknown_timeframe():
    with pytest.raises(ValueError, match="UTC"):
        inspect_dataset([], provenance(), as_of_utc=T0.replace(tzinfo=None))
    with pytest.raises(ValueError, match="unsupported"):
        inspect_dataset([], provenance(timeframe="M2"), as_of_utc=T0 + timedelta(hours=1))
