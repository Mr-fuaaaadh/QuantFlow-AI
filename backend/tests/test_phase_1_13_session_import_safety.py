"""Phase 1.13 conservative classification and import quarantine tests."""
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.import_safety import reject_unverified_timestamp_sidecar
from app.session_context import classify_gap


def utc(s: str) -> datetime:
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


@pytest.mark.parametrize("symbol,start,end,kind", [
    ("EURUSD", "2026-11-27T21:55:00", "2026-11-29T22:00:00", "WEEKEND_CLOSURE_PLAUSIBLE"),
    ("XAUUSD", "2026-11-27T19:40:00", "2026-11-29T23:00:00", "WEEKEND_CLOSURE_PLAUSIBLE"),
    ("XAUUSD", "2026-11-26T19:25:00", "2026-11-26T23:00:00", "XAUUSD_SESSION_OR_HOLIDAY_REVIEW"),
    ("EURUSD", "2026-11-26T19:25:00", "2026-11-26T23:00:00", "UNEXPLAINED_WEEKDAY_GAP"),
])
def test_session_context_does_not_approve(symbol, start, end, kind):
    result = classify_gap(symbol, utc(start), utc(end))
    assert result["kind"] == kind
    assert result["verified_broker_calendar"] is False
    assert result["requires_manual_review"] is True


def test_unknown_symbol_never_assumes_session():
    assert classify_gap("EURUSD.fake", utc("2026-11-27T20:00:00"), utc("2026-11-29T22:00:00"))["kind"] == "UNKNOWN_SYMBOL"


def test_invalid_timestamp_rejected():
    with pytest.raises(ValueError):
        classify_gap("EURUSD", datetime(2026, 11, 27), utc("2026-11-29T22:00:00"))
    with pytest.raises(ValueError):
        classify_gap("EURUSD", utc("2026-11-29T22:00:00"), utc("2026-11-27T20:00:00"))


def test_large_gap_is_bounded():
    assert classify_gap("EURUSD", utc("2020-01-01T00:00:00"), utc("2026-11-30T00:00:00"))["kind"] == "WEEKEND_CLOSURE_PLAUSIBLE"


def test_timestamp_sidecar_is_quarantined(tmp_path: Path):
    batch = tmp_path / "trial.json"
    batch.write_text("{}")
    sidecar = tmp_path / "trial.json.timestamp-audit.json"
    sidecar.write_text("{}")
    with pytest.raises(ValueError, match="quarantined"):
        reject_unverified_timestamp_sidecar(batch)
    sidecar.unlink()
    reject_unverified_timestamp_sidecar(batch)


def test_symlinked_batch_rejected(tmp_path: Path):
    real = tmp_path / "real.json"
    real.write_text("{}")
    link = tmp_path / "link.json"
    try:
        link.symlink_to(real)
    except (OSError, NotImplementedError):
        pytest.skip("symlink unavailable")
    with pytest.raises(ValueError, match="Symlinked"):
        reject_unverified_timestamp_sidecar(link)
