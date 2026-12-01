"""Phase 2.7: read-only, redacted register of outstanding real MT5 evidence.

Combines EXISTING Phase 1.18 known trial gaps, the Phase 1.19 hash inventory,
and optional Phase 2.6 synthetic-alignment report metadata. None can attest
broker UTC, source authenticity, licensed rights or historical DST. No approvals.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Mapping, Sequence

from app.candle_alignment_audit import CandleAlignmentAudit
from app.mt5_evidence_review import OBSERVED_GAPS

CATEGORIES = (
    "BROKER_EPOCH_CONVENTION",
    "HISTORICAL_DST",
    "HISTORICAL_SYMBOL_SESSIONS",
    "GAP_BOUNDARY_CORROBORATION",
)
SYMBOLS = ("EURUSD", "XAUUSD")
INVENTORY_KIND = "quantflow.phase_1_19_independent_evidence_inventory"


@dataclass(frozen=True)
class EvidenceCoverage:
    category: str
    status: Literal["NOT_SUBMITTED", "DIGEST_MATCH_ONLY", "DIGEST_MISMATCH"]


@dataclass(frozen=True)
class GapEvidence:
    symbol: str
    start_candidate_utc: str
    end_candidate_utc: str
    duration_minutes: int
    status: Literal["UNRESOLVED"] = "UNRESOLVED"


@dataclass(frozen=True)
class SymbolEvidence:
    symbol: str
    coverage: tuple[EvidenceCoverage, ...]
    reference_comparison: Literal[
        "NOT_SUBMITTED", "COMPARISON_ONLY_UNVERIFIED", "COMPARISON_FLAGGED"
    ]
    candidate_gap_count: int
    next_actions: tuple[str, ...]


@dataclass(frozen=True)
class RealEvidenceReview:
    kind: Literal["quantflow.phase_2_7_real_evidence_review"]
    symbols: tuple[SymbolEvidence, ...]
    gaps: tuple[GapEvidence, ...]
    findings: tuple[str, ...]
    status: Literal["EVIDENCE_PENDING"] = "EVIDENCE_PENDING"
    independent_utc_verified: bool = False
    historical_dst_verified: bool = False
    broker_sessions_verified: bool = False
    accepted_for_research: bool = False
    database_import_authorized: bool = False
    training_authorized: bool = False
    execution_allowed: bool = False
    writes_performed: bool = False


def _validate_inventory(inventory: Mapping[str, object]) -> list[dict]:
    """A Phase 1.19 digest inventory is a claim, not evidence verification."""
    if not isinstance(inventory, Mapping):
        raise ValueError("invalid inventory type")
    if inventory.get("kind") != INVENTORY_KIND or type(inventory.get("schema_version")) is not int or inventory.get("schema_version") != 1:
        raise ValueError("unsupported inventory report")
    for key in (
        "independent_utc_verified",
        "historical_dst_policy_verified",
        "broker_session_schedule_verified",
        "accepted_for_research",
        "database_import_authorized",
        "approved_for_trading",
        "writes_performed",
    ):
        if inventory.get(key) is not False:
            raise ValueError("inventory authorization/verification claims forbidden")
    items = inventory.get("items")
    if not isinstance(items, list) or len(items) > 20:
        raise ValueError("invalid inventory items")
    checked: list[dict] = []
    for item in items:
        if not isinstance(item, dict) or set(item) != {
            "category", "symbol", "digest_matches_claim", "status"
        }:
            raise ValueError("invalid inventory evidence item")
        if item["symbol"] not in SYMBOLS or item["category"] not in CATEGORIES:
            raise ValueError("unsupported evidence symbol/category")
        if type(item["digest_matches_claim"]) is not bool:
            raise ValueError("invalid digest match flag")
        expected = (
            "UNVERIFIED_SOURCE_AND_CONTENT"
            if item["digest_matches_claim"] else "DIGEST_MISMATCH"
        )
        if item["status"] != expected:
            raise ValueError("inconsistent evidence item status")
        checked.append(item)
    return checked


def _validate_alignment(audit: CandleAlignmentAudit) -> None:
    if not isinstance(audit, CandleAlignmentAudit) or audit.symbol not in SYMBOLS:
        raise ValueError("invalid candle alignment report")
    if audit.timeframe != "M5":
        raise ValueError("unsupported alignment timeframe")
    for key in (
        "independent_utc_verified", "historical_dst_verified",
        "broker_sessions_verified", "accepted_for_research",
        "database_import_authorized", "training_authorized", "execution_allowed",
    ):
        if getattr(audit, key) is not False:
            raise ValueError("alignment report cannot authorize data or trading")
    if (
        audit.matched_candle_count < 0
        or audit.unmatched_mt5_count < 0 or audit.unmatched_reference_count < 0
        or audit.matched_candle_count + audit.unmatched_mt5_count != audit.mt5_candle_count
        or audit.matched_candle_count + audit.unmatched_reference_count != audit.reference_candle_count
        or len(audit.matched) != audit.matched_candle_count
        or audit.status not in ("BLOCKED", "HUMAN_REVIEW_REQUIRED")
    ):
        raise ValueError("inconsistent alignment report counts")


def review_real_evidence(
    *,
    inventory: Mapping[str, object] | None = None,
    alignments: Sequence[CandleAlignmentAudit] = (),
) -> RealEvidenceReview:
    """Generate next-actions from supplied sanitized summaries ONLY.

    Never auto-accepts digest matches, screenshots, comparison pairs or gaps.
    Unavailable real broker evidence remains outstanding even with clean inputs.
    """
    items = [] if inventory is None else _validate_inventory(inventory)
    if isinstance(alignments, (str, bytes)) or len(alignments) > 8:
        raise ValueError("invalid alignment collection")
    audits: dict[str, list[CandleAlignmentAudit]] = {s: [] for s in SYMBOLS}
    for audit in alignments:
        _validate_alignment(audit)
        audits[audit.symbol].append(audit)
    gap_items = tuple(
        GapEvidence(symbol, start, end, minutes)
        for symbol, start, end, minutes in OBSERVED_GAPS
    )
    result: list[SymbolEvidence] = []
    findings: set[str] = {
        "INDEPENDENT_BROKER_UTC_UNVERIFIED",
        "HISTORICAL_DST_UNVERIFIED",
        "HISTORICAL_BROKER_SESSIONS_UNVERIFIED",
        "CANDIDATE_GAPS_UNRESOLVED",
        "DATA_RIGHTS_NOT_INDEPENDENTLY_REVIEWED",
    }
    for symbol in SYMBOLS:
        coverage: list[EvidenceCoverage] = []
        for category in CATEGORIES:
            matching = [
                item for item in items
                if item["symbol"] == symbol and item["category"] == category
            ]
            if any(not item["digest_matches_claim"] for item in matching):
                status = "DIGEST_MISMATCH"
                findings.add("EVIDENCE_DIGEST_MISMATCH")
            elif matching:
                status = "DIGEST_MATCH_ONLY"
            else:
                status = "NOT_SUBMITTED"
            coverage.append(EvidenceCoverage(category, status))
        for audit in audits[symbol]:
            if audit.findings or audit.status == "BLOCKED":
                findings.add("REFERENCE_ALIGNMENT_FLAGS_PRESENT")
        if len(audits[symbol]) > 1:
            findings.add("MULTIPLE_ALIGNMENT_REPORTS_NEED_REVIEW")
        reference_status: Literal[
            "NOT_SUBMITTED", "COMPARISON_ONLY_UNVERIFIED", "COMPARISON_FLAGGED"
        ]
        if not audits[symbol]:
            reference_status = "NOT_SUBMITTED"
        elif len(audits[symbol]) > 1 or any(
            audit.status == "BLOCKED" or audit.findings for audit in audits[symbol]
        ):
            reference_status = "COMPARISON_FLAGGED"
        else:
            reference_status = "COMPARISON_ONLY_UNVERIFIED"
        next_actions: list[str] = []
        if any(c.status != "DIGEST_MATCH_ONLY" for c in coverage):
            next_actions.append("Obtain and privately inventory missing/mismatched dated evidence")
        next_actions.extend((
            "Independently establish MetaQuotes-Demo tick/bar UTC convention and historical DST",
            "Obtain broker-specific historical sessions and holiday exceptions",
            "Corroborate every observed candidate M5 gap boundary",
        ))
        if reference_status != "COMPARISON_ONLY_UNVERIFIED":
            next_actions.append("Review permitted closed M5 independent-reference comparisons")
        next_actions.append("Human review source authenticity, independence and data rights")
        result.append(SymbolEvidence(
            symbol=symbol,
            coverage=tuple(coverage),
            reference_comparison=reference_status,
            candidate_gap_count=sum(g.symbol == symbol for g in gap_items),
            next_actions=tuple(next_actions),
        ))
    return RealEvidenceReview(
        kind="quantflow.phase_2_7_real_evidence_review",
        symbols=tuple(result),
        gaps=gap_items,
        findings=tuple(sorted(findings)),
    )
