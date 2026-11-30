"""Phase 1.11 local file checks: read-only, fail-closed, no broker dependencies."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json

import pytest

from app.local_acceptance import inspect_local_batch, inspect_local_files


NOW = datetime(2026, 11, 30, 4, 30, tzinfo=timezone.utc)


def fixtures(tmp_path: Path, *, gap: bool = False):
    # Valid M5 OHLC and strict source timestamps (simulated November +2h).
    stamps = [datetime(2026, 11, 27, 21, 55, tzinfo=timezone.utc),
              datetime(2026, 11, 29, 22, 0, tzinfo=timezone.utc)] if gap else [
              datetime(2026, 11, 30, 3, 40, tzinfo=timezone.utc),
              datetime(2026, 11, 30, 3, 45, tzinfo=timezone.utc)]
    rows = [{"time_utc": t.isoformat(), "open": 2500.0, "high": 2502.0,
             "low": 2499.0, "close": 2501.0, "tick_volume": 5,
             "spread_points": 10, "real_volume": 0, "closed": True}
            for t in stamps]
    file = tmp_path / "xauusd.json"
    file.write_text(json.dumps({
        "schema_version": "1.0", "source": "mt5-demo", "broker_symbol": "XAUUSD",
        "timeframe": "M5", "exported_at_utc": NOW.isoformat(), "records": rows,
    }), encoding="utf-8")
    sidecar = file.with_name(file.name + ".timestamp-audit.json")
    sidecar.write_text(json.dumps({
        "policy": "explicit-eet-eest-wall-clock",
        "records": [{
            "raw_time_utc_interpretation": (t + timedelta(hours=2)).isoformat(),
            "normalized_time_utc": t.isoformat(),
            "assumed_offset_hours": 2,
        } for t in stamps],
    }), encoding="utf-8")
    return file, sidecar


def test_valid_evidence_still_requires_external_utc_confirmation(tmp_path):
    file, _ = fixtures(tmp_path)
    result = inspect_local_files([file], now=NOW)
    assert result["ready_for_operator_evidence_review"] is True
    assert result["accepted_for_research"] is False
    assert result["database_import_authorized"] is False
    assert result["approved_for_trading"] is False
    assert result["files"][0]["audit_ok"] is True
    assert result["files"][0]["records"] == 2


def test_weekend_gap_visible_and_not_whitelisted(tmp_path):
    file, _ = fixtures(tmp_path, gap=True)
    result = inspect_local_batch(file, now=NOW)
    assert len(result["gaps"]) == 1
    assert result["gaps"][0]["duration_minutes"] == 2885
    assert result["gaps"][0]["classification"] == "REQUIRES_BROKER_SESSION_EVIDENCE"
    assert result["accepted_for_research"] is False
    assert result["quality_issues"][0]["code"] == "BAR_GAP"


@pytest.mark.parametrize("tamper", ["drop", "offset", "timestamp", "policy"])
def test_tampered_sidecar_fails_closed(tmp_path, tamper):
    file, sidecar = fixtures(tmp_path)
    obj = json.loads(sidecar.read_text())
    if tamper == "drop":
        obj["records"].pop()
    elif tamper == "offset":
        obj["records"][0]["assumed_offset_hours"] = 7
    elif tamper == "timestamp":
        obj["records"][0]["normalized_time_utc"] = "2026-11-30T02:40:00+00:00"
    else:
        obj["policy"] = "utc"
    sidecar.write_text(json.dumps(obj))
    result = inspect_local_batch(file, now=NOW)
    assert result["candidate_for_manual_review"] is False
    assert result["accepted_for_research"] is False
    assert result["reason"] == "INVALID_BATCH_OR_AUDIT"


def test_missing_sidecar_fails_closed(tmp_path):
    file, sidecar = fixtures(tmp_path)
    sidecar.unlink()
    assert inspect_local_batch(file, now=NOW)["audit_ok"] is False


def test_bad_history_ohlc_fails_closed(tmp_path):
    file, _ = fixtures(tmp_path)
    obj = json.loads(file.read_text())
    obj["records"][0]["low"] = 3000
    file.write_text(json.dumps(obj))
    assert inspect_local_batch(file, now=NOW)["schema_ok"] is False


def test_no_files_or_too_many_fails(tmp_path):
    with pytest.raises(ValueError):
        inspect_local_files([], now=NOW)
    with pytest.raises(ValueError):
        inspect_local_files([tmp_path / "missing.json"] * 11, now=NOW)
