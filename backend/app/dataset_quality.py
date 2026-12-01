"""Fail-closed dataset quality evidence; never grants research import/training approval.

Pure inspection of validated closed-bar fixtures. Broker session, DST and data
rights require independent operator evidence, never automatic inference.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from typing import Literal, Sequence

from app.history_models import Bar, utc

MINUTES = {"M1": 1, "M5": 5, "M15": 15, "H1": 60, "H4": 240, "D1": 1440}


@dataclass(frozen=True)
class DatasetProvenance:
    source: Literal["mt5-demo"]
    broker_symbol: str
    timeframe: str
    provider_reference: str
    exported_at_utc: datetime
    broker_timezone_verified: bool = False
    session_calendar_verified: bool = False
    rights_verified: bool = False


@dataclass(frozen=True)
class DatasetQualityReport:
    record_count: int
    first_open_utc: datetime | None
    last_open_utc: datetime | None
    fingerprint_sha256: str
    gap_count: int
    flags: tuple[str, ...]
    status: Literal["BLOCKED", "REVIEW_REQUIRED"]
    accepted_for_research: bool = False
    database_import_authorized: bool = False
    training_authorized: bool = False
    execution_allowed: bool = False


def inspect_dataset(
    bars: Sequence[Bar], provenance: DatasetProvenance, *, as_of_utc: datetime
) -> DatasetQualityReport:
    """Inspect synthetic or locally supplied records without reading/writing files.

    The report cannot approve any dataset, even when flags are empty. A missing
    trading-session calendar means gaps cannot be classified as market closures.
    """
    if not utc(as_of_utc) or not utc(provenance.exported_at_utc):
        raise ValueError("as-of and export timestamps must be UTC")
    if provenance.timeframe not in MINUTES:
        raise ValueError("unsupported timeframe")
    if not provenance.broker_symbol.strip() or not provenance.provider_reference.strip():
        raise ValueError("broker symbol and provider reference required")
    if provenance.exported_at_utc > as_of_utc:
        raise ValueError("export timestamp cannot be future-dated")
    if any(not isinstance(bar, Bar) or bar.closed is not True for bar in bars):
        raise ValueError("only validated closed bars supported")
    step = timedelta(minutes=MINUTES[provenance.timeframe])
    flags: set[str] = set()
    if not bars:
        flags.add("MISSING")
    if not provenance.broker_timezone_verified:
        flags.add("TIMEZONE_UNVERIFIED")
    if not provenance.session_calendar_verified:
        flags.add("SESSION_UNVERIFIED")
    if not provenance.rights_verified:
        flags.add("RIGHTS_UNVERIFIED")
    gap_count = 0
    for i, bar in enumerate(bars):
        if not utc(bar.time_utc):
            raise ValueError("bar time must be UTC")
        if bar.time_utc + step > provenance.exported_at_utc:
            flags.add("UNCLOSED_AT_EXPORT")
        if bar.time_utc + step > as_of_utc:
            flags.add("FUTURE_BAR")
        if provenance.timeframe in ("M1", "M5", "M15"):
            if int(bar.time_utc.timestamp()) % int(step.total_seconds()):
                flags.add("MISALIGNED_OPEN")
        if i:
            delta = bar.time_utc - bars[i - 1].time_utc
            if delta <= timedelta(0):
                flags.add("DUPLICATED" if delta == timedelta(0) else "UNSORTED")
            elif delta < step:
                flags.add("OVERLAPPING")
            elif delta > step:
                gap_count += 1
                flags.add("GAPPED")
    # Stable canonical digest of observation fields, no provider secrets included.
    payload = "\n".join(
        "|".join((
            bar.time_utc.isoformat(), repr(bar.open), repr(bar.high),
            repr(bar.low), repr(bar.close), str(bar.tick_volume),
            str(bar.spread_points), str(bar.real_volume),
        ))
        for bar in bars
    )
    digest = sha256(payload.encode("utf-8")).hexdigest()
    return DatasetQualityReport(
        record_count=len(bars),
        first_open_utc=bars[0].time_utc if bars else None,
        last_open_utc=bars[-1].time_utc if bars else None,
        fingerprint_sha256=digest,
        gap_count=gap_count,
        flags=tuple(sorted(flags)),
        status="BLOCKED" if flags else "REVIEW_REQUIRED",
    )
