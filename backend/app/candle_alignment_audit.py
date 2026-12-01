"""Read-only, offline M5 cross-feed candle alignment *hypothesis* audit.

Never infers the broker's true UTC mapping, independently verifies a reference
provider, approves real data, imports to a database, or initiates training.
Inputs are caller-supplied validated closed candles; no network or file I/O.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from math import isfinite
from numbers import Real
from typing import Literal, Sequence

from app.history_models import Bar, utc

M5 = timedelta(minutes=5)
SYMBOLS = frozenset({"EURUSD", "XAUUSD"})
FEEDS = frozenset({"BROKER_OTC_DEMO", "INDICATIVE", "EXCHANGE", "OTHER"})


@dataclass(frozen=True)
class AlignmentSource:
    """Caller assertions only; no source authenticity or rights are inferred."""

    kind: Literal["MT5_DEMO_CANDIDATE_UTC", "REFERENCE_REPORTED_UTC"]
    symbol: str
    provider_reference: str
    feed_kind: Literal["BROKER_OTC_DEMO", "INDICATIVE", "EXCHANGE", "OTHER"]
    captured_at_utc: datetime
    timeframe: Literal["M5"] = "M5"
    rights_verified: bool = False
    independence_claimed: bool = False


@dataclass(frozen=True)
class MatchedCandle:
    """One hypothesis-aligned pair. Prices from different feeds may differ."""

    mt5_candidate_open_utc: datetime
    reference_reported_open_utc: datetime
    absolute_ohlc_difference: tuple[float, float, float, float]


@dataclass(frozen=True)
class CandleAlignmentAudit:
    symbol: str
    timeframe: Literal["M5"]
    candidate_shift_minutes: int
    mt5_fingerprint_sha256: str
    reference_fingerprint_sha256: str
    mt5_candle_count: int
    reference_candle_count: int
    matched_candle_count: int
    unmatched_mt5_count: int
    unmatched_reference_count: int
    matched: tuple[MatchedCandle, ...]
    maximum_absolute_ohlc_difference: float | None
    findings: tuple[str, ...]
    status: Literal["BLOCKED", "HUMAN_REVIEW_REQUIRED"]
    independent_utc_verified: bool = False
    historical_dst_verified: bool = False
    broker_sessions_verified: bool = False
    accepted_for_research: bool = False
    database_import_authorized: bool = False
    training_authorized: bool = False
    execution_allowed: bool = False


def _validate_source(
    metadata: AlignmentSource, *, expected_kind: str, as_of_utc: datetime
) -> None:
    if not isinstance(metadata, AlignmentSource):
        raise ValueError("alignment source metadata is required")
    if metadata.kind != expected_kind:
        raise ValueError("source roles must be MT5 candidate versus reference")
    if metadata.symbol not in SYMBOLS or metadata.timeframe != "M5":
        raise ValueError("only EURUSD/XAUUSD M5 supported")
    if (
        not isinstance(metadata.provider_reference, str)
        or not metadata.provider_reference.strip()
        or len(metadata.provider_reference) > 128
    ):
        raise ValueError("nonempty bounded provider reference required")
    if metadata.feed_kind not in FEEDS:
        raise ValueError("invalid feed kind")
    if expected_kind == "MT5_DEMO_CANDIDATE_UTC" and metadata.feed_kind != "BROKER_OTC_DEMO":
        raise ValueError("MT5 input requires demo broker feed")
    if not isinstance(metadata.captured_at_utc, datetime) or not utc(metadata.captured_at_utc):
        raise ValueError("capture timestamps must use explicit UTC")
    if metadata.captured_at_utc > as_of_utc:
        raise ValueError("source capture is future-dated")
    if type(metadata.rights_verified) is not bool or type(metadata.independence_claimed) is not bool:
        raise ValueError("source review flags must be booleans")


def _validate_bars(bars: Sequence[Bar], *, captured_at_utc: datetime) -> int:
    """Reject malformed, unordered, overlapping, misaligned or unclosed candles."""
    gaps = 0
    previous: datetime | None = None
    for bar in bars:
        if not isinstance(bar, Bar) or bar.closed is not True or not utc(bar.time_utc):
            raise ValueError("closed UTC-labeled Bar objects required")
        if int(bar.time_utc.timestamp()) % 300:
            raise ValueError("M5 candle open must align to five-minute boundary")
        if bar.time_utc + M5 > captured_at_utc:
            raise ValueError("future or not-yet-closed candle at source capture")
        if previous is not None:
            delta = bar.time_utc - previous
            if delta <= timedelta(0):
                raise ValueError("duplicate or unordered candle opens")
            if delta < M5:
                raise ValueError("overlapping candle opens")
            if delta > M5:
                gaps += 1
        previous = bar.time_utc
    return gaps


def _fingerprint(bars: Sequence[Bar]) -> str:
    """Canonical observation fields, matching Phase 2.4 fingerprint convention."""
    payload = "\n".join(
        "|".join((
            bar.time_utc.isoformat(), repr(bar.open), repr(bar.high),
            repr(bar.low), repr(bar.close), str(bar.tick_volume),
            str(bar.spread_points), str(bar.real_volume),
        ))
        for bar in bars
    )
    return sha256(payload.encode("utf-8")).hexdigest()


def audit_candle_alignment(
    mt5_bars: Sequence[Bar],
    reference_bars: Sequence[Bar],
    *,
    mt5: AlignmentSource,
    reference: AlignmentSource,
    as_of_utc: datetime,
    candidate_shift_minutes: int = 0,
    minimum_pairs: int = 3,
    price_tolerance: float | None = None,
) -> CandleAlignmentAudit:
    """Compare exact M5 *open* timestamps under an explicitly selected shift.

    A shift is an unverified counterfactual on UTC-*labeled candidate* MT5
    observations, not a conversion policy. No shift is inferred or selected
    automatically. Reference 'UTC' and independence remain operator claims.
    """
    if not isinstance(as_of_utc, datetime) or not utc(as_of_utc):
        raise ValueError("as_of_utc must have an explicit UTC offset")
    if (type(candidate_shift_minutes) is not int
            or abs(candidate_shift_minutes) > 14 * 60
            or candidate_shift_minutes % 5):
        raise ValueError("candidate shift must be whole five-minute steps within 14 hours")
    if type(minimum_pairs) is not int or minimum_pairs < 3:
        raise ValueError("minimum_pairs must be at least three")
    if price_tolerance is not None:
        if (isinstance(price_tolerance, bool)
                or not isinstance(price_tolerance, Real)
                or not isfinite(price_tolerance)
                or price_tolerance < 0):
            raise ValueError("price tolerance must be a finite nonnegative price amount")

    _validate_source(mt5, expected_kind="MT5_DEMO_CANDIDATE_UTC", as_of_utc=as_of_utc)
    _validate_source(reference, expected_kind="REFERENCE_REPORTED_UTC", as_of_utc=as_of_utc)
    if mt5.symbol != reference.symbol or mt5.timeframe != reference.timeframe:
        raise ValueError("symbol and timeframe must match exactly")

    mt5_gaps = _validate_bars(mt5_bars, captured_at_utc=mt5.captured_at_utc)
    reference_gaps = _validate_bars(reference_bars, captured_at_utc=reference.captured_at_utc)
    shift = timedelta(minutes=candidate_shift_minutes)
    reference_by_time = {bar.time_utc: bar for bar in reference_bars}
    matched: list[MatchedCandle] = []
    for bar in mt5_bars:
        reported_time = bar.time_utc + shift
        counterpart = reference_by_time.get(reported_time)
        if counterpart is None:
            continue
        differences = (
            abs(bar.open - counterpart.open),
            abs(bar.high - counterpart.high),
            abs(bar.low - counterpart.low),
            abs(bar.close - counterpart.close),
        )
        matched.append(MatchedCandle(bar.time_utc, reported_time, differences))

    findings: set[str] = set()
    if not mt5_bars or not reference_bars:
        findings.add("MISSING_CANDLES")
    if mt5_gaps:
        findings.add("MT5_UNCLASSIFIED_GAPS")
    if reference_gaps:
        findings.add("REFERENCE_UNCLASSIFIED_GAPS")
    if not mt5.rights_verified or not reference.rights_verified:
        findings.add("SOURCE_RIGHTS_UNVERIFIED")
    if mt5.provider_reference == reference.provider_reference or not reference.independence_claimed:
        findings.add("REFERENCE_INDEPENDENCE_UNREVIEWED")
    if len(matched) < minimum_pairs:
        findings.add("INSUFFICIENT_MATCHED_CANDLES")
    unmatched_mt5 = len(mt5_bars) - len(matched)
    unmatched_reference = len(reference_bars) - len(matched)
    if unmatched_mt5 or unmatched_reference:
        findings.add("UNMATCHED_CANDLE_TIMES")
    maximum_difference = (
        max(max(row.absolute_ohlc_difference) for row in matched)
        if matched else None
    )
    if (price_tolerance is not None and maximum_difference is not None
            and maximum_difference > price_tolerance):
        findings.add("OHLC_DIVERGENCE_REVIEW_REQUIRED")

    return CandleAlignmentAudit(
        symbol=mt5.symbol,
        timeframe="M5",
        candidate_shift_minutes=candidate_shift_minutes,
        mt5_fingerprint_sha256=_fingerprint(mt5_bars),
        reference_fingerprint_sha256=_fingerprint(reference_bars),
        mt5_candle_count=len(mt5_bars),
        reference_candle_count=len(reference_bars),
        matched_candle_count=len(matched),
        unmatched_mt5_count=unmatched_mt5,
        unmatched_reference_count=unmatched_reference,
        matched=tuple(matched),
        maximum_absolute_ohlc_difference=maximum_difference,
        findings=tuple(sorted(findings)),
        status="BLOCKED" if findings else "HUMAN_REVIEW_REQUIRED",
    )
