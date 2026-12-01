"""Offline evidence-coverage review for research-only dataset readiness.

This inspects metadata claims and Phase 2.4 quality results; it never verifies
source authenticity, resolves broker UTC/DST, approves data or trains a model.
No filesystem, MT5, network, database or execution interactions.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal, Sequence

from app.dataset_quality import MINUTES, DatasetProvenance, inspect_dataset
from app.history_models import Bar, utc

EvidenceCategory = Literal[
    "BROKER_EPOCH_CONVENTION", "HISTORICAL_DST",
    "HISTORICAL_SYMBOL_SESSIONS", "GAP_BOUNDARY_CORROBORATION",
    "DATA_RIGHTS", "SOURCE_IDENTITY",
]
SourceType = Literal["BROKER_DOCUMENT", "INDEPENDENT_REFERENCE", "OPERATOR_OBSERVATION"]
ClaimState = Literal["PENDING", "CLAIMED_CORROBORATED", "CONFLICTING"]

_REQUIRED = frozenset({
    "BROKER_EPOCH_CONVENTION", "HISTORICAL_DST",
    "HISTORICAL_SYMBOL_SESSIONS", "DATA_RIGHTS", "SOURCE_IDENTITY",
})
_CATEGORIES = _REQUIRED | {"GAP_BOUNDARY_CORROBORATION"}
_SOURCES = frozenset({"BROKER_DOCUMENT", "INDEPENDENT_REFERENCE", "OPERATOR_OBSERVATION"})
_STATES = frozenset({"PENDING", "CLAIMED_CORROBORATED", "CONFLICTING"})


@dataclass(frozen=True)
class EvidenceClaim:
    """Operator-supplied metadata claim, NOT proof of authenticity or approval."""

    category: EvidenceCategory
    symbol: str
    timeframe: str
    provider_reference: str
    dataset_sha256: str
    evidence_sha256: str
    observed_at_utc: datetime
    source_type: SourceType
    state: ClaimState = "PENDING"
    previous_open_utc: datetime | None = None
    next_open_utc: datetime | None = None


@dataclass(frozen=True)
class GapBoundary:
    """Unclassified gap; previous/next are the observed candle OPEN times."""

    previous_open_utc: datetime
    next_open_utc: datetime


@dataclass(frozen=True)
class OfflineSplitPlan:
    """Planning metadata only: not actual labels, split rows or model training."""

    dataset_sha256: str
    train_start_utc: datetime
    train_end_utc: datetime
    validation_start_utc: datetime
    validation_end_utc: datetime
    test_start_utc: datetime
    test_end_utc: datetime
    label_horizon: timedelta
    embargo: timedelta


@dataclass(frozen=True)
class EvidenceReview:
    dataset_sha256: str
    gap_boundaries: tuple[GapBoundary, ...]
    undocumented_gaps: tuple[GapBoundary, ...]
    missing_categories: tuple[str, ...]
    findings: tuple[str, ...]
    status: Literal["BLOCKED", "HUMAN_REVIEW_REQUIRED"]
    accepted_for_research: bool = False
    database_import_authorized: bool = False
    training_authorized: bool = False
    execution_allowed: bool = False


def _digest(value: str) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(
        c in "0123456789abcdef" for c in value
    )


def _validate_claim(claim: EvidenceClaim, as_of_utc: datetime) -> None:
    if not isinstance(claim, EvidenceClaim):
        raise ValueError("evidence claims must use the defined metadata contract")
    if claim.category not in _CATEGORIES or claim.source_type not in _SOURCES or claim.state not in _STATES:
        raise ValueError("unsupported evidence category/source/state")
    if not _digest(claim.dataset_sha256) or not _digest(claim.evidence_sha256):
        raise ValueError("invalid evidence digest")
    if not isinstance(claim.observed_at_utc, datetime) or not utc(claim.observed_at_utc):
        raise ValueError("evidence observation must be UTC")
    if claim.observed_at_utc > as_of_utc:
        raise ValueError("future-dated evidence")
    if claim.category == "GAP_BOUNDARY_CORROBORATION":
        if not all(
            isinstance(v, datetime) and utc(v)
            for v in (claim.previous_open_utc, claim.next_open_utc)
        ):
            raise ValueError("gap evidence requires UTC boundary pair")
        if claim.next_open_utc <= claim.previous_open_utc:
            raise ValueError("invalid gap boundary order")
    elif claim.previous_open_utc is not None or claim.next_open_utc is not None:
        raise ValueError("non-gap evidence cannot claim gap boundaries")


def _split_findings(
    plan: OfflineSplitPlan | None,
    *,
    dataset_sha256: str,
    first_close: datetime | None,
    last_close: datetime | None,
    bars: Sequence[Bar],
    step: timedelta,
) -> set[str]:
    if plan is None:
        return {"SPLIT_PLAN_MISSING"}
    if not isinstance(plan, OfflineSplitPlan):
        raise ValueError("invalid split plan contract")
    issues: set[str] = set()
    if plan.dataset_sha256 != dataset_sha256:
        issues.add("SPLIT_DATASET_MISMATCH")
    times = (
        plan.train_start_utc, plan.train_end_utc, plan.validation_start_utc,
        plan.validation_end_utc, plan.test_start_utc, plan.test_end_utc,
    )
    if any(not isinstance(t, datetime) or not utc(t) for t in times):
        raise ValueError("split plan requires UTC timestamps")
    if not all(a < b for a, b in zip(times, times[1:])):
        issues.add("SPLIT_ORDER_INVALID")
    if not isinstance(plan.label_horizon, timedelta) or not isinstance(plan.embargo, timedelta):
        raise ValueError("split horizon and embargo must be timedeltas")
    if plan.label_horizon <= timedelta(0) or plan.embargo < plan.label_horizon:
        issues.add("LABEL_EMBARGO_INVALID")
    # Require a STRICT gap > embargo, consistent with Phase 2.3 split semantics.
    if (plan.validation_start_utc - plan.train_end_utc <= plan.embargo
            or plan.test_start_utc - plan.validation_end_utc <= plan.embargo):
        issues.add("SPLIT_EMBARGO_VIOLATION")
    if first_close is None or last_close is None or times[0] < first_close or times[-1] > last_close:
        issues.add("SPLIT_OUTSIDE_OBSERVED_CLOSES")
    # Two observations per window is only a structural check, not ML sufficiency.
    ranges = ((times[0], times[1]), (times[2], times[3]), (times[4], times[5]))
    if any(
        sum(start <= bar.time_utc + step <= end for bar in bars) < 2
        for start, end in ranges
    ):
        issues.add("SPLIT_INSUFFICIENT_OBSERVATIONS")
    return issues


def review_training_readiness(
    bars: Sequence[Bar],
    provenance: DatasetProvenance,
    *,
    as_of_utc: datetime,
    claims: Sequence[EvidenceClaim] = (),
    split_plan: OfflineSplitPlan | None = None,
) -> EvidenceReview:
    """Summarize *missing* evidence without granting any dataset permission.

    Corroborated is only an input CLAIM, not independently established truth.
    A gap receipt must match the exact observed boundary and dataset fingerprint.
    """
    if provenance.source != "mt5-demo":
        raise ValueError("only mt5-demo source is supported")
    quality = inspect_dataset(bars, provenance, as_of_utc=as_of_utc)
    step = timedelta(minutes=MINUTES[provenance.timeframe])
    gaps = tuple(
        GapBoundary(prev.time_utc, curr.time_utc)
        for prev, curr in zip(bars, bars[1:])
        if curr.time_utc - prev.time_utc > step
    )
    findings: set[str] = {f"QUALITY_{flag}" for flag in quality.flags}
    valid: list[EvidenceClaim] = []
    for claim in claims:
        _validate_claim(claim, as_of_utc)
        if (
            claim.symbol != provenance.broker_symbol
            or claim.timeframe != provenance.timeframe
            or claim.provider_reference != provenance.provider_reference
            or claim.dataset_sha256 != quality.fingerprint_sha256
        ):
            findings.add("EVIDENCE_DATASET_MISMATCH")
            continue
        if claim.state == "CONFLICTING":
            findings.add("EVIDENCE_CONFLICT")
        elif claim.state == "PENDING":
            findings.add("EVIDENCE_NOT_CORROBORATED")
        valid.append(claim)
    covered = {
        claim.category for claim in valid
        if claim.state == "CLAIMED_CORROBORATED"
    }
    missing = set(_REQUIRED - covered)
    if not any(
        c.category == "BROKER_EPOCH_CONVENTION"
        and c.source_type == "INDEPENDENT_REFERENCE"
        and c.state == "CLAIMED_CORROBORATED"
        for c in valid
    ):
        findings.add("INDEPENDENT_UTC_REFERENCE_MISSING")
    gap_claims = {
        GapBoundary(c.previous_open_utc, c.next_open_utc)
        for c in valid
        if c.category == "GAP_BOUNDARY_CORROBORATION"
        and c.state == "CLAIMED_CORROBORATED"
    }
    undocumented = tuple(g for g in gaps if g not in gap_claims)
    if undocumented:
        findings.add("GAP_EVIDENCE_MISSING")
    if any(
        c.category == "GAP_BOUNDARY_CORROBORATION"
        and GapBoundary(c.previous_open_utc, c.next_open_utc) not in gaps
        for c in valid
    ):
        findings.add("GAP_BOUNDARY_MISMATCH")
    if missing:
        findings.add("EVIDENCE_CATEGORY_MISSING")
    first_close = bars[0].time_utc + step if bars else None
    last_close = bars[-1].time_utc + step if bars else None
    findings.update(_split_findings(
        split_plan,
        dataset_sha256=quality.fingerprint_sha256,
        first_close=first_close,
        last_close=last_close,
        bars=bars,
        step=step,
    ))
    return EvidenceReview(
        dataset_sha256=quality.fingerprint_sha256,
        gap_boundaries=gaps,
        undocumented_gaps=undocumented,
        missing_categories=tuple(sorted(missing)),
        findings=tuple(sorted(findings)),
        status="BLOCKED" if findings else "HUMAN_REVIEW_REQUIRED",
    )
