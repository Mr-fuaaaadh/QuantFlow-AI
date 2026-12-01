# Phase 2.5 — Dataset Provenance Review & Offline Training Readiness

**Status:** code and synthetic tests proposed in a draft PR. No Windows/CI validation is claimed until results are inspected. **No real-data authorization, AI training, imports or orders.**

## Purpose and relationship to prior controls

Pure in-memory function `app.provenance_readiness.review_training_readiness` composes the Phase 2.4 `inspect_dataset` report with *operator-supplied evidence claims* and a planned chronological experiment split. It reports missing, inconsistent and pending evidence. It **cannot** authenticate broker data, independently verify claimed evidence, resolve a historical calendar or grant permission.

Phase 1.19's [private evidence inventory](PHASE_1_19_INDEPENDENT_EVIDENCE.md) checks evidence-file digest integrity but does not establish authenticity. A matching SHA-256 or a `CLAIMED_CORROBORATED` claim is **not** independent verification. This phase does **not** consume the Phase 1.19 manifest automatically or modify Phase 1.14 import approval.

## Inputs / provenance

- A sequence of validated, closed `Bar` records, Phase 2.4 `DatasetProvenance` and explicit UTC as-of timestamp.
- Optional `EvidenceClaim` metadata: evidence category, exact symbol/timeframe/provider reference, current dataset fingerprint, a lowercase evidence-file SHA-256, UTC observation timestamp, source type and claim state (`PENDING`, `CLAIMED_CORROBORATED`, or `CONFLICTING`). The original evidence stays in a private directory **outside Git**.
- Categories: `BROKER_EPOCH_CONVENTION`, `HISTORICAL_DST`, `HISTORICAL_SYMBOL_SESSIONS`, `DATA_RIGHTS`, `SOURCE_IDENTITY`; each detected candle gap also needs a `GAP_BOUNDARY_CORROBORATION` claim bound to its exact previous/next candle **open** UTC pair. At least one epoch/UTC claim must label an `INDEPENDENT_REFERENCE`; the code cannot establish that the source is truly independent.
- Optional `OfflineSplitPlan`: dataset fingerprint, chronological training/validation/untouched-test UTC windows, proposed label horizon and embargo. For this metadata preflight, each window must contain at least two observed closed candles, windows must be ordered and separated by **strictly more than** the embargo, and embargo must cover the proposed label horizon. This is not a labels, fees, walk-forward or sufficiency check.

## Outputs and fail-closed behavior

`EvidenceReview` returns the dataset fingerprint, unclassified gap pairs, undocumented gaps, missing evidence categories, machine-readable findings and `BLOCKED` or `HUMAN_REVIEW_REQUIRED`.

- Any Phase 2.4 quality flag remains a blocker, **including `GAPPED` even if a matching gap claim is present**. Evidence claims do not waive quality findings.
- Mismatched dataset/provider/symbol/timeframe, conflicting or pending claims, missing independent-reference label, insufficient evidence coverage, wrong gap boundaries, missing/invalid split plan or label-horizon/embargo errors remain blockers.
- Invalid claim metadata, naive/non-UTC timestamps, future observations, malformed digests or a claimed non-demo data source are rejected.
- No machine report returns `READY` or `APPROVED`. Even with no reported findings the status is `HUMAN_REVIEW_REQUIRED` and `accepted_for_research=False`, `database_import_authorized=False`, `training_authorized=False`, `execution_allowed=False`.

**Unresolved historical evidence:** the earlier Windows MetaQuotes-Demo XAUUSD/EURUSD 500-M5-candle trials remain quarantined. The +7200-second feed/UTC discrepancy, historical timezone and DST policy, broker-specific November 2026 holiday/session schedule and three candidate candle gaps are **not verified** by this PR. They must be independently reviewed by a human with dated source evidence. Never reclassify a weekend/holiday gap solely from its duration.

## Security, independent risk veto and non-goals

No reading private files, evidence manifest paths, credentials, account IDs, database access, MT5 connection, training dependencies, new API, order endpoints, deployment, or modifying the independent risk guardian. `provider_reference` should be an opaque private reference, not credentials or a full sensitive path. Keep evidence and dataset bytes outside Git, and do not copy private evidence into issues or test logs.

A review claim does not prove publication timing, historical broker timestamp policy, data rights, macro release vintage, unadjusted spread/slippage or out-of-sample performance. No AI model is trained, fitted, promoted or deployed.

## Acceptance and verification

Synthetic tests in `backend/tests/test_phase_2_5_provenance_readiness.py` assert clean-but-unapproved findings, missing and contradictory evidence, cross-dataset digest/identity mismatch, exact gap boundary match, unsupported provenance, naive/future timestamps, chronological split ordering, label embargo and minimum observation coverage.

With the virtual environment active from `QuantFlow-AI\\backend`:

```powershell
git fetch origin
git switch feat/phase-2-5-provenance-review-readiness
python tools/run_tests.py
```

Inspect CI and request review before merging. Test success validates only the **synthetic software controls**; it does not grant G1/G2 approvals, authorize real-data import or start Phase 6 AI training.

Dependencies: [Phase 2.4 dataset quality](PHASE_2_4_DATASET_QUALITY.md), [Phase 2.3 synthetic ML preparation](PHASE_2_3_ML_PREPARATION.md), [Phase 1.19 evidence workflow](PHASE_1_19_INDEPENDENT_EVIDENCE.md), [Data Governance](DATA_GOVERNANCE.md), [Model Governance](MODEL_GOVERNANCE.md).
