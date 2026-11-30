"""Synthetic offline evidence inventory tests: never touch real MT5 data."""
from __future__ import annotations

import hashlib
import json

import pytest

from app.independent_evidence import inventory_evidence


def fixture_manifest(tmp_path):
    content = b"synthetic placeholder: not broker evidence"
    (tmp_path / "sample.txt").write_bytes(content)
    item = {
        "category": "BROKER_EPOCH_CONVENTION",
        "symbol": "XAUUSD",
        "observed_at_utc": "2026-11-30T15:20:53+00:00",
        "source_type": "OPERATOR_OBSERVATION",
        "evidence_file": "sample.txt",
        "claimed_sha256": hashlib.sha256(content).hexdigest(),
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"schema_version": 1, "items": [item]}), encoding="utf-8")
    return path, item


def test_matching_digest_is_not_independent_verification(tmp_path):
    manifest, _ = fixture_manifest(tmp_path)
    result = inventory_evidence(manifest)
    assert result["items"][0]["digest_matches_claim"] is True
    assert result["items"][0]["status"] == "UNVERIFIED_SOURCE_AND_CONTENT"
    for flag in ("independent_utc_verified", "historical_dst_policy_verified",
                 "broker_session_schedule_verified", "accepted_for_research",
                 "database_import_authorized", "approved_for_trading", "writes_performed"):
        assert result[flag] is False
    assert len(result["prior_gap_review"]["gaps"]) == 3
    assert "sample.txt" not in json.dumps(result)


def test_modified_file_reports_digest_mismatch(tmp_path):
    manifest, _ = fixture_manifest(tmp_path)
    (tmp_path / "sample.txt").write_bytes(b"changed")
    result = inventory_evidence(manifest)
    assert result["items"][0]["status"] == "DIGEST_MISMATCH"
    assert result["accepted_for_research"] is False


@pytest.mark.parametrize("change", [
    {"observed_at_utc": "2026-11-30T15:20:53"},
    {"observed_at_utc": "2026-11-30T20:50:53+05:30"},
    {"category": "AUTOMATIC_APPROVAL"},
    {"evidence_file": "../outside.txt"},
    {"evidence_file": "/etc/passwd"},
    {"claimed_sha256": "bad"},
    {"source_type": "UNKNOWN"},
    {"symbol": "LIVE_ACCOUNT"},
])
def test_invalid_manifest_fails_closed(tmp_path, change):
    manifest, item = fixture_manifest(tmp_path)
    item.update(change)
    manifest.write_text(json.dumps({"schema_version": 1, "items": [item]}))
    with pytest.raises(ValueError):
        inventory_evidence(manifest)


def test_missing_and_symlink_evidence_rejected(tmp_path):
    manifest, item = fixture_manifest(tmp_path)
    (tmp_path / "sample.txt").unlink()
    with pytest.raises(ValueError):
        inventory_evidence(manifest)
    try:
        (tmp_path / "sample.txt").symlink_to(manifest)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable")
    with pytest.raises(ValueError):
        inventory_evidence(manifest)


def test_invalid_schema_and_oversized_manifest_rejected(tmp_path):
    manifest, _ = fixture_manifest(tmp_path)
    manifest.write_text(json.dumps({"schema_version": True, "items": []}))
    with pytest.raises(ValueError):
        inventory_evidence(manifest)
    manifest.write_bytes(b"x" * 128001)
    with pytest.raises(ValueError):
        inventory_evidence(manifest)
