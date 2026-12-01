"""Phase 2.5 synthetic-only, fail-closed evidence coverage and split checks."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from app.dataset_quality import DatasetProvenance, inspect_dataset
from app.history_models import Bar
from app.provenance_readiness import (
    EvidenceClaim, GapBoundary, OfflineSplitPlan, review_training_readiness,
)

T0 = datetime(2026, 1, 5, tzinfo=timezone.utc)
AS_OF = T0 + timedelta(hours=2)
DIGEST = "a" * 64


def bar(index):
    return Bar(
        time_utc=T0 + timedelta(minutes=5 * index),
        open=10.0, high=11.0, low=9.0, close=10.0,
        tick_volume=1, spread_points=0, real_volume=0, closed=True,
    )


def prov(**changes):
    values = dict(
        source="mt5-demo", broker_symbol="XAUUSD", timeframe="M5",
        provider_reference="synthetic-local-only", exported_at_utc=AS_OF,
        broker_timezone_verified=True, session_calendar_verified=True,
        rights_verified=True,
    )
    values.update(changes)
    return DatasetProvenance(**values)


def fixture():
    bars = [bar(i) for i in range(12)]
    p = prov()
    digest = inspect_dataset(bars, p, as_of_utc=AS_OF).fingerprint_sha256
    plan = OfflineSplitPlan(
        dataset_sha256=digest,
        train_start_utc=T0 + timedelta(minutes=5),
        train_end_utc=T0 + timedelta(minutes=15),
        validation_start_utc=T0 + timedelta(minutes=25),
        validation_end_utc=T0 + timedelta(minutes=30),
        test_start_utc=T0 + timedelta(minutes=40),
        test_end_utc=T0 + timedelta(minutes=55),
        label_horizon=timedelta(minutes=5), embargo=timedelta(minutes=5),
    )
    categories = (
        "BROKER_EPOCH_CONVENTION", "HISTORICAL_DST",
        "HISTORICAL_SYMBOL_SESSIONS", "DATA_RIGHTS", "SOURCE_IDENTITY",
    )
    claims = tuple(
        EvidenceClaim(
            category=category, symbol="XAUUSD", timeframe="M5",
            provider_reference=p.provider_reference, dataset_sha256=digest,
            evidence_sha256=DIGEST, observed_at_utc=T0,
            source_type=("INDEPENDENT_REFERENCE"
                         if category == "BROKER_EPOCH_CONVENTION" else "BROKER_DOCUMENT"),
            state="CLAIMED_CORROBORATED",
        )
        for category in categories
    )
    return bars, p, plan, claims


def review(bars=None, provenance=None, plan=None, claims=None):
    fixture_bars, fixture_provenance, fixture_plan, fixture_claims = fixture()
    return review_training_readiness(
        fixture_bars if bars is None else bars,
        fixture_provenance if provenance is None else provenance,
        as_of_utc=AS_OF,
        split_plan=fixture_plan if plan is None else plan,
        claims=fixture_claims if claims is None else claims,
    )


def test_all_claims_still_require_independent_human_approval():
    result = review()
    assert result.findings == ()
    assert result.status == "HUMAN_REVIEW_REQUIRED"
    assert result.missing_categories == ()
    assert result.undocumented_gaps == ()
    for attr in (
        "accepted_for_research", "database_import_authorized",
        "training_authorized", "execution_allowed",
    ):
        assert getattr(result, attr) is False


def test_missing_evidence_and_split_fail_closed():
    bars, p, _, _ = fixture()
    result = review_training_readiness(bars, p, as_of_utc=AS_OF)
    assert result.status == "BLOCKED"
    assert "EVIDENCE_CATEGORY_MISSING" in result.findings
    assert "SPLIT_PLAN_MISSING" in result.findings
    assert "INDEPENDENT_UTC_REFERENCE_MISSING" in result.findings


@pytest.mark.parametrize("field,value", [
    ("dataset_sha256", "b" * 64),
    ("symbol", "EURUSD"),
    ("timeframe", "H1"),
    ("provider_reference", "another-provider"),
])
def test_claims_bound_to_exact_dataset_and_provider(field, value):
    bars, p, plan, claims = fixture()
    mutated = replace(claims[0], **{field: value})
    result = review_training_readiness(
        bars, p, as_of_utc=AS_OF, split_plan=plan,
        claims=(mutated, *claims[1:]),
    )
    assert "EVIDENCE_DATASET_MISMATCH" in result.findings
    assert "BROKER_EPOCH_CONVENTION" in result.missing_categories
    assert not result.training_authorized


def test_pending_and_conflicting_claims_cannot_pass():
    bars, p, plan, claims = fixture()
    modified = (
        replace(claims[0], state="PENDING"),
        replace(claims[1], state="CONFLICTING"), *claims[2:],
    )
    result = review_training_readiness(
        bars, p, as_of_utc=AS_OF, split_plan=plan, claims=modified,
    )
    assert "EVIDENCE_NOT_CORROBORATED" in result.findings
    assert "EVIDENCE_CONFLICT" in result.findings
    assert result.status == "BLOCKED"


def test_observation_is_not_independent_utc_evidence():
    bars, p, plan, claims = fixture()
    result = review_training_readiness(
        bars, p, as_of_utc=AS_OF, split_plan=plan,
        claims=(replace(claims[0], source_type="OPERATOR_OBSERVATION"), *claims[1:]),
    )
    assert "INDEPENDENT_UTC_REFERENCE_MISSING" in result.findings


def test_gaps_require_exact_boundary_claim_and_still_block_quality():
    bars, p, _, _ = fixture()
    gapped = [b for i, b in enumerate(bars) if i != 4]
    fingerprint = inspect_dataset(gapped, p, as_of_utc=AS_OF).fingerprint_sha256
    missing = review_training_readiness(gapped, p, as_of_utc=AS_OF)
    assert missing.gap_boundaries == (GapBoundary(bar(3).time_utc, bar(5).time_utc),)
    assert missing.undocumented_gaps == missing.gap_boundaries
    claim = EvidenceClaim(
        category="GAP_BOUNDARY_CORROBORATION", symbol=p.broker_symbol,
        timeframe=p.timeframe, provider_reference=p.provider_reference,
        dataset_sha256=fingerprint, evidence_sha256=DIGEST,
        observed_at_utc=T0, source_type="BROKER_DOCUMENT",
        state="CLAIMED_CORROBORATED",
        previous_open_utc=bar(3).time_utc, next_open_utc=bar(5).time_utc,
    )
    with_claim = review_training_readiness(
        gapped, p, as_of_utc=AS_OF, claims=[claim],
    )
    assert with_claim.undocumented_gaps == ()
    assert "QUALITY_GAPPED" in with_claim.findings
    assert with_claim.status == "BLOCKED"


def test_wrong_gap_boundary_fails_to_cover():
    bars, p, _, _ = fixture()
    gapped = [b for i, b in enumerate(bars) if i != 4]
    fingerprint = inspect_dataset(gapped, p, as_of_utc=AS_OF).fingerprint_sha256
    claim = EvidenceClaim(
        category="GAP_BOUNDARY_CORROBORATION", symbol=p.broker_symbol,
        timeframe=p.timeframe, provider_reference=p.provider_reference,
        dataset_sha256=fingerprint, evidence_sha256=DIGEST,
        observed_at_utc=T0, source_type="BROKER_DOCUMENT",
        state="CLAIMED_CORROBORATED",
        previous_open_utc=bar(2).time_utc, next_open_utc=bar(5).time_utc,
    )
    result = review_training_readiness(gapped, p, as_of_utc=AS_OF, claims=[claim])
    assert "GAP_BOUNDARY_MISMATCH" in result.findings
    assert "GAP_EVIDENCE_MISSING" in result.findings


@pytest.mark.parametrize("change,issue", [
    ({"dataset_sha256": "b" * 64}, "SPLIT_DATASET_MISMATCH"),
    ({"embargo": timedelta(minutes=3)}, "LABEL_EMBARGO_INVALID"),
    ({"label_horizon": timedelta(minutes=0)}, "LABEL_EMBARGO_INVALID"),
    ({"validation_start_utc": T0 + timedelta(minutes=20),
      "embargo": timedelta(minutes=5)}, "SPLIT_EMBARGO_VIOLATION"),
    ({"test_end_utc": T0 + timedelta(hours=3)}, "SPLIT_OUTSIDE_OBSERVED_CLOSES"),
    ({"train_end_utc": T0 + timedelta(minutes=4)}, "SPLIT_ORDER_INVALID"),
])
def test_split_plan_negative_cases(change, issue):
    bars, p, plan, claims = fixture()
    result = review_training_readiness(
        bars, p, as_of_utc=AS_OF, claims=claims,
        split_plan=replace(plan, **change),
    )
    assert issue in result.findings
    assert result.status == "BLOCKED"


def test_naive_split_boundary_is_rejected():
    bars, p, plan, claims = fixture()
    with pytest.raises(ValueError, match="UTC"):
        review_training_readiness(
            bars, p, as_of_utc=AS_OF, claims=claims,
            split_plan=replace(plan, test_end_utc=plan.test_end_utc.replace(tzinfo=None)),
        )


@pytest.mark.parametrize("change,error", [
    ({"evidence_sha256": "bad"}, "digest"),
    ({"observed_at_utc": AS_OF + timedelta(minutes=1)}, "future-dated"),
    ({"observed_at_utc": T0.replace(tzinfo=None)}, "UTC"),
    ({"category": "AUTO_APPROVAL"}, "unsupported"),
    ({"previous_open_utc": T0}, "non-gap"),
])
def test_invalid_claim_metadata_is_rejected(change, error):
    bars, p, plan, claims = fixture()
    with pytest.raises(ValueError, match=error):
        review_training_readiness(
            bars, p, as_of_utc=AS_OF, split_plan=plan,
            claims=(replace(claims[0], **change), *claims[1:]),
        )


def test_tampered_quality_and_missing_provenance_never_bypass_gate():
    bars, _, plan, claims = fixture()
    p = prov(rights_verified=False)
    result = review_training_readiness(
        bars, p, as_of_utc=AS_OF, split_plan=plan, claims=claims,
    )
    assert "QUALITY_RIGHTS_UNVERIFIED" in result.findings
    assert result.status == "BLOCKED"
    assert not result.accepted_for_research


def test_split_windows_need_observed_closed_bars():
    bars, p, plan, claims = fixture()
    result = review_training_readiness(
        bars, p, as_of_utc=AS_OF, claims=claims,
        split_plan=replace(plan, validation_start_utc=T0 + timedelta(minutes=28)),
    )
    assert "SPLIT_INSUFFICIENT_OBSERVATIONS" in result.findings
    assert result.status == "BLOCKED"


def test_claimed_non_demo_source_is_rejected():
    bars, _, plan, claims = fixture()
    with pytest.raises(ValueError, match="mt5-demo"):
        review_training_readiness(
            bars, prov(source="unapproved-feed"), as_of_utc=AS_OF,
            claims=claims, split_plan=plan,
        )
