"""Deterministic, read-only quality audit for bounded MT5 DEMO history.

Flags are observable evidence, not a claim that markets should be open.
This module has no broker access, database mutations or trade operations.
"""
from datetime import datetime, timedelta, timezone

from pydantic import BaseModel, ConfigDict, Field

from app.history_models import Bar, HistoryBatch, Tick

TIMEFRAME_SECONDS = {"M1": 60, "M5": 300, "M15": 900, "H1": 3600, "H4": 14400, "D1": 86400}


class QualityIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str
    severity: str
    message: str
    record_index: int | None = None


class QualityReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    broker_symbol: str
    timeframe: str
    records_checked: int = Field(ge=0)
    first_observed_at_utc: datetime
    last_observed_at_utc: datetime
    accepted_for_research: bool
    issues: list[QualityIssue]


def assess_batch(
    batch: HistoryBatch, *,
    now: datetime | None = None,
    max_export_age_hours: float = 24,
    max_bar_gap_intervals: int = 3,
    max_tick_spread_fraction: float = 0.02,
) -> QualityReport:
    """Return flags for stale exports, unexpected gaps and spread outliers.

    No calendar assumption: weekends and holidays can produce legitimate gaps.
    Unsafe or suspicious evidence remains visible, but cannot silently be
    approved for research. A separate operator review resolves gap flags.
    """
    current = now or datetime.now(timezone.utc)
    if current.utcoffset() != timedelta(0):
        raise ValueError("now must be timezone-aware UTC")
    if max_export_age_hours <= 0 or max_bar_gap_intervals < 1 or not 0 < max_tick_spread_fraction < 1:
        raise ValueError("invalid audit thresholds")

    issues: list[QualityIssue] = []
    age = current - batch.exported_at_utc
    if age < timedelta(seconds=-2):
        issues.append(QualityIssue(
            code="FUTURE_EXPORT", severity="error",
            message="Batch export time is in the future",
        ))
    elif age > timedelta(hours=max_export_age_hours):
        issues.append(QualityIssue(
            code="STALE_EXPORT", severity="error",
            message="Batch export is older than configured freshness threshold",
        ))

    records = batch.records
    for i, rec in enumerate(records):
        if isinstance(rec, Bar):
            if rec.tick_volume == 0:
                issues.append(QualityIssue(
                    code="ZERO_TICK_VOLUME", severity="warning",
                    message="Broker reports zero bar tick volume", record_index=i,
                ))
        elif isinstance(rec, Tick):
            spread_fraction = (rec.ask - rec.bid) / rec.bid
            if spread_fraction > max_tick_spread_fraction:
                issues.append(QualityIssue(
                    code="LARGE_RELATIVE_SPREAD", severity="warning",
                    message="Tick spread exceeds configured relative threshold",
                    record_index=i,
                ))

        if i == 0:
            continue
        previous = records[i - 1]
        if batch.timeframe != "TICK":
            interval = (rec.time_utc - previous.time_utc).total_seconds()
            expected = TIMEFRAME_SECONDS[batch.timeframe]
            if interval > max_bar_gap_intervals * expected:
                issues.append(QualityIssue(
                    code="BAR_GAP", severity="warning",
                    message="Observed interval exceeds configured bar gap threshold; may be market closure",
                    record_index=i,
                ))
            elif interval % expected != 0:
                issues.append(QualityIssue(
                    code="IRREGULAR_BAR_INTERVAL", severity="warning",
                    message="Unexpected bar interval for timeframe; broker-time alignment requires review",
                    record_index=i,
                ))

    return QualityReport(
        broker_symbol=batch.broker_symbol,
        timeframe=batch.timeframe,
        records_checked=len(records),
        first_observed_at_utc=records[0].time_utc,
        last_observed_at_utc=records[-1].time_utc,
        accepted_for_research=not issues,
        issues=issues,
    )
