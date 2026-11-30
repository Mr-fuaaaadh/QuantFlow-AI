"""Offline evidence register for the observed November 2026 MT5 DEMO gaps.

Descriptive only: never interprets broker wall time as independently verified UTC,
never signs import approvals, reads private data or accesses MT5 / a database.
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.session_context import classify_gap


OBSERVED_GAPS = (
    ("XAUUSD", "2026-11-26T19:25:00+00:00", "2026-11-26T23:00:00+00:00", 215),
    ("XAUUSD", "2026-11-27T19:40:00+00:00", "2026-11-29T23:00:00+00:00", 3080),
    ("EURUSD", "2026-11-27T21:55:00+00:00", "2026-11-29T22:00:00+00:00", 2885),
)


def build_evidence_review() -> dict:
    """Return a static checklist, not an approval decision."""
    gaps = []
    for symbol, start_text, end_text, expected_minutes in OBSERVED_GAPS:
        start = datetime.fromisoformat(start_text)
        end = datetime.fromisoformat(end_text)
        duration = int((end - start).total_seconds() // 60)
        if duration != expected_minutes:
            raise ValueError("observed gap duration changed")
        gaps.append({
            "symbol": symbol,
            "start_candidate_utc": start.astimezone(timezone.utc).isoformat(),
            "end_candidate_utc": end.astimezone(timezone.utc).isoformat(),
            "duration_minutes": duration,
            "context": classify_gap(symbol, start, end),
            "broker_historical_session_evidence": "MISSING",
            "independent_timestamp_corroboration": "MISSING",
            "review_status": "PENDING",
        })
    return {
        "kind": "quantflow.phase_1_18_evidence_review",
        "schema_version": 1,
        "source": "previously observed local MT5 DEMO M5 trial; not independently verified",
        "gaps": gaps,
        "required_evidence": [
            "independent broker statement of MT5 tick and M5 epoch encoding",
            "dated evidence of broker timezone and historical DST transition rules",
            "historical MetaQuotes-Demo symbol-specific sessions, including holiday exceptions",
            "independent corroboration for all three candidate UTC gap boundaries",
        ],
        "independent_utc_verified": False,
        "historical_dst_policy_verified": False,
        "broker_session_schedule_verified": False,
        "accepted_for_research": False,
        "database_import_authorized": False,
        "approved_for_trading": False,
        "writes_performed": False,
    }
