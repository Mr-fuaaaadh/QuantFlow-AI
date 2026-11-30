"""Pure offline checks: no broker, files, secrets, database or approvals."""
from app.mt5_evidence_review import OBSERVED_GAPS, build_evidence_review


def test_gap_register_matches_observed_boundaries():
    report = build_evidence_review()
    assert len(report["gaps"]) == len(OBSERVED_GAPS) == 3
    assert [(g["symbol"], g["duration_minutes"]) for g in report["gaps"]] == [
        ("XAUUSD", 215), ("XAUUSD", 3080), ("EURUSD", 2885)
    ]
    assert [g["context"]["kind"] for g in report["gaps"]] == [
        "XAUUSD_SESSION_OR_HOLIDAY_REVIEW",
        "WEEKEND_CLOSURE_PLAUSIBLE",
        "WEEKEND_CLOSURE_PLAUSIBLE",
    ]


def test_all_evidence_gates_remain_closed():
    report = build_evidence_review()
    for flag in (
        "independent_utc_verified", "historical_dst_policy_verified",
        "broker_session_schedule_verified", "accepted_for_research",
        "database_import_authorized", "approved_for_trading",
        "writes_performed",
    ):
        assert report[flag] is False
    assert len(report["required_evidence"]) == 4
    for gap in report["gaps"]:
        assert gap["review_status"] == "PENDING"
        assert gap["context"]["verified_broker_calendar"] is False
        assert gap["context"]["requires_manual_review"] is True
        assert gap["broker_historical_session_evidence"] == "MISSING"
        assert gap["independent_timestamp_corroboration"] == "MISSING"


def test_report_is_deterministic_and_contains_no_credentials():
    first = build_evidence_review()
    assert first == build_evidence_review()
    assert "account" not in str(first).lower()
