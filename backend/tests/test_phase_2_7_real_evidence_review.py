"""Synthetic-only tests: reporting evidence gaps never verifies or authorizes data."""
from __future__ import annotations

from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json

import pytest

from app.candle_alignment_audit import (
    AlignmentSource, audit_candle_alignment,
)
from app.history_models import Bar
from app.real_evidence_review import (
    INVENTORY_KIND, review_real_evidence,
)
from tools.review_phase_2_7_evidence import main

T0 = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
CATEGORIES = (
    "BROKER_EPOCH_CONVENTION", "HISTORICAL_DST",
    "HISTORICAL_SYMBOL_SESSIONS", "GAP_BOUNDARY_CORROBORATION",
)


def inventory(items=()):
    return {
        "kind": INVENTORY_KIND,
        "schema_version": 1,
        "items": list(items),
        "independent_utc_verified": False,
        "historical_dst_policy_verified": False,
        "broker_session_schedule_verified": False,
        "accepted_for_research": False,
        "database_import_authorized": False,
        "approved_for_trading": False,
        "writes_performed": False,
    }


def claim(category, symbol="EURUSD", matching=True):
    return {
        "category": category,
        "symbol": symbol,
        "digest_matches_claim": matching,
        "status": (
            "UNVERIFIED_SOURCE_AND_CONTENT" if matching else "DIGEST_MISMATCH"
        ),
    }


def closed_bars():
    return [
        Bar(
            time_utc=T0 + timedelta(minutes=i * 5),
            open=1.09, high=1.10, low=1.08, close=1.09,
            tick_volume=1, spread_points=0, real_volume=0, closed=True,
        ) for i in range(4)
    ]


def sample_alignment(*, reference_rights=True):
    timestamp = T0 + timedelta(hours=1)
    mt5 = AlignmentSource(
        kind="MT5_DEMO_CANDIDATE_UTC", symbol="EURUSD",
        provider_reference="private-mt5-source", feed_kind="BROKER_OTC_DEMO",
        captured_at_utc=timestamp, rights_verified=True,
    )
    ref = AlignmentSource(
        kind="REFERENCE_REPORTED_UTC", symbol="EURUSD",
        provider_reference="private-reference-source", feed_kind="INDICATIVE",
        captured_at_utc=timestamp, rights_verified=reference_rights,
        independence_claimed=True,
    )
    return audit_candle_alignment(
        closed_bars(), closed_bars(),
        mt5=mt5, reference=ref, as_of_utc=timestamp,
    )


def test_default_review_has_three_exact_candidate_gaps_and_no_approvals():
    report = review_real_evidence()
    assert report.status == "EVIDENCE_PENDING"
    assert [g.duration_minutes for g in report.gaps] == [215, 3080, 2885]
    assert [g.symbol for g in report.gaps] == ["XAUUSD", "XAUUSD", "EURUSD"]
    assert [s.candidate_gap_count for s in report.symbols] == [1, 2]
    assert all(g.status == "UNRESOLVED" for g in report.gaps)
    assert report.findings
    for flag in (
        "independent_utc_verified", "historical_dst_verified",
        "broker_sessions_verified", "accepted_for_research",
        "database_import_authorized", "training_authorized",
        "execution_allowed", "writes_performed",
    ):
        assert getattr(report, flag) is False


def test_digest_match_cannot_become_source_verification():
    items = [claim(cat, symbol) for symbol in ("EURUSD", "XAUUSD") for cat in CATEGORIES]
    report = review_real_evidence(inventory=inventory(items))
    assert all(
        c.status == "DIGEST_MATCH_ONLY"
        for s in report.symbols for c in s.coverage
    )
    assert report.status == "EVIDENCE_PENDING"
    assert not report.independent_utc_verified
    assert not report.database_import_authorized
    assert all(g.status == "UNRESOLVED" for g in report.gaps)


def test_digest_mismatch_takes_priority_over_matching_claims():
    report = review_real_evidence(
        inventory=inventory([
            claim("HISTORICAL_DST"),
            claim("HISTORICAL_DST", matching=False),
        ])
    )
    eurusd = report.symbols[0]
    assert next(c for c in eurusd.coverage if c.category == "HISTORICAL_DST").status == "DIGEST_MISMATCH"
    assert "EVIDENCE_DIGEST_MISMATCH" in report.findings


def test_source_specific_coverage_does_not_cross_symbols():
    report = review_real_evidence(inventory=inventory([claim("HISTORICAL_DST")]))
    eurusd, xauusd = report.symbols
    assert eurusd.coverage[1].status == "DIGEST_MATCH_ONLY"
    assert xauusd.coverage[1].status == "NOT_SUBMITTED"


def test_clean_candle_alignment_is_comparison_only_not_utc_proof():
    audit = sample_alignment()
    assert audit.status == "HUMAN_REVIEW_REQUIRED"
    report = review_real_evidence(alignments=[audit])
    assert report.symbols[0].reference_comparison == "COMPARISON_ONLY_UNVERIFIED"
    assert report.symbols[1].reference_comparison == "NOT_SUBMITTED"
    assert not report.independent_utc_verified
    assert report.status == "EVIDENCE_PENDING"
    assert "private-reference-source" not in str(asdict(report))


def test_flagged_comparison_remains_flagged():
    flagged = sample_alignment(reference_rights=False)
    report = review_real_evidence(alignments=[flagged])
    assert report.symbols[0].reference_comparison == "COMPARISON_FLAGGED"
    assert "REFERENCE_ALIGNMENT_FLAGS_PRESENT" in report.findings


def test_multiple_comparisons_do_not_silently_choose_favorable_report():
    first = sample_alignment()
    report = review_real_evidence(alignments=[first, first])
    assert "MULTIPLE_ALIGNMENT_REPORTS_NEED_REVIEW" in report.findings
    assert report.symbols[0].reference_comparison == "COMPARISON_FLAGGED"


@pytest.mark.parametrize("field", [
    "independent_utc_verified", "historical_dst_policy_verified",
    "broker_session_schedule_verified", "accepted_for_research",
    "database_import_authorized", "approved_for_trading", "writes_performed",
])
def test_forged_inventory_approvals_rejected(field):
    bad = inventory()
    bad[field] = True
    with pytest.raises(ValueError, match="forbidden"):
        review_real_evidence(inventory=bad)


def test_forged_candle_alignment_approval_rejected():
    audit = replace(sample_alignment(), training_authorized=True)
    with pytest.raises(ValueError, match="cannot authorize"):
        review_real_evidence(alignments=[audit])


@pytest.mark.parametrize("invalid", [
    {"schema_version": True},
    {"kind": "unsupported"},
    {"items": [claim("INVALID")]},
    {"items": [claim("HISTORICAL_DST", symbol="GBPUSD")]},
    {"items": [{**claim("HISTORICAL_DST"), "status": "VERIFIED"}]},
    {"items": [{**claim("HISTORICAL_DST"), "digest_matches_claim": 1}]},
    {"items": [{**claim("HISTORICAL_DST"), "file_path": "/secret"}]},
])
def test_untrusted_inventory_metadata_fails_closed(invalid):
    bad = inventory()
    bad.update(invalid)
    with pytest.raises(ValueError):
        review_real_evidence(inventory=bad)


def test_report_does_not_contain_private_evidence_contents():
    report = review_real_evidence(inventory=inventory([claim("HISTORICAL_DST")]))
    text = json.dumps(asdict(report))
    assert "provider_reference" not in text
    assert "evidence_file" not in text
    assert "account" not in text.lower()


def test_cli_without_manifest_is_read_only_and_redacted(capsys):
    assert main([]) == 0
    captured = capsys.readouterr()
    result = json.loads(captured.out)
    assert result["status"] == "EVIDENCE_PENDING"
    assert len(result["gaps"]) == 3
    assert result["database_import_authorized"] is False
    assert captured.err == ""


def test_cli_with_private_synthetic_manifest_never_exposes_path(tmp_path, capsys):
    content = b"synthetic placeholder only"
    (tmp_path / "private_evidence.txt").write_bytes(content)
    manifest = tmp_path / "private_manifest.json"
    payload = {
        "schema_version": 1,
        "items": [{
            "category": "BROKER_EPOCH_CONVENTION",
            "symbol": "EURUSD",
            "observed_at_utc": T0.isoformat(),
            "source_type": "OPERATOR_OBSERVATION",
            "evidence_file": "private_evidence.txt",
            "claimed_sha256": sha256(content).hexdigest(),
        }],
    }
    manifest.write_text(json.dumps(payload), encoding="utf-8")
    assert main(["--manifest", str(manifest)]) == 0
    out = capsys.readouterr().out
    assert "private_evidence.txt" not in out
    assert str(tmp_path) not in out
    assert "DIGEST_MATCH_ONLY" in out
    assert '"accepted_for_research":false' in out


def test_cli_malformed_private_manifest_is_redacted(tmp_path, capsys):
    path = tmp_path / "super_secret_manifest.json"
    path.write_text("invalid")
    assert main(["--manifest", str(path)]) == 2
    captured = capsys.readouterr()
    assert "EVIDENCE_REVIEW_INPUT_INVALID" in captured.err
    assert "super_secret_manifest" not in captured.err
    assert captured.out == ""
