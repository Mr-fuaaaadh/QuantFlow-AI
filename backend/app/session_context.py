"""Conservative broker-session context for manual review, not a market calendar.

These are weekday/weekend observations, NOT verified MetaQuotes-Demo holiday
or DST evidence. Never grants research acceptance or suppresses BAR_GAP.
"""
from __future__ import annotations

from datetime import datetime, timedelta


def classify_gap(symbol: str, start: datetime, end: datetime) -> dict:
    """Return descriptive context for a pair of consecutive UTC bar opens.

    Requires explicit UTC timestamps. Does not assume that a broker's published
    session clock is UTC; does not turn a closure into import authorization.
    """
    if start.tzinfo is None or end.tzinfo is None or start.utcoffset() != timedelta(0) or end.utcoffset() != timedelta(0):
        raise ValueError("explicit UTC timestamps required")
    if end <= start:
        raise ValueError("gap must advance")
    if symbol not in ("XAUUSD", "EURUSD"):
        return {"kind": "UNKNOWN_SYMBOL", "verified_broker_calendar": False,
                "requires_manual_review": True}
    # A Friday-to-Sunday/Monday span is consistent with the regular OTC
    # trading week, but the precise opening and holiday exception are unknown.
    days = (end.date() - start.date()).days
    crosses_weekend = days >= 7 or any(
        (start + timedelta(days=i)).weekday() >= 5
        for i in range(days + 1)
    )
    if crosses_weekend:
        kind = "WEEKEND_CLOSURE_PLAUSIBLE"
    elif symbol == "XAUUSD":
        kind = "XAUUSD_SESSION_OR_HOLIDAY_REVIEW"
    else:
        kind = "UNEXPLAINED_WEEKDAY_GAP"
    return {"kind": kind, "verified_broker_calendar": False,
            "requires_manual_review": True}
