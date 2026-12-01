# Phase 2.4 — Dataset Quality and Training Readiness Gates

**Status: implemented in draft PR; validation unverified.** Pure `backend/app/dataset_quality.py` inspection and synthetic tests. No broker data was accessed, imported or trained on.

## Purpose and contracts
Input: explicitly supplied validated closed `Bar` objects, `DatasetProvenance` (source, broker symbol, timeframe, provider reference, UTC export time and operator-verification booleans) and UTC as-of timestamp. Output: immutable `DatasetQualityReport` with record count, first/last UTC open, deterministic SHA-256 observation fingerprint, detected gap count, flags and review status.

## Provenance and failure behavior
- Flags missing broker-timezone verification, session-calendar verification and data-rights verification; none are inferred from the candle timestamps.
- Detects empty records, duplicate or unordered opens, overlapping bars, gaps, M1/M5/M15 misalignment, bars unclosed at export, future bars and future-dated exports.
- A gap can be a valid weekend or holiday; no session/calendar or DST classification is attempted. H4/D1 broker opens are **not** assumed to align with UTC midnight.
- Non-UTC as-of/export timestamps, unknown timeframe and absent source reference are rejected.
- SHA-256 fingerprints the canonical observation fields, not proof of origin or licensing. Operator must independently retain private source evidence outside Git.
- `BLOCKED` on flags; `REVIEW_REQUIRED` even when clean. Every report hardcodes `accepted_for_research=False`, `database_import_authorized=False`, `training_authorized=False`, `execution_allowed=False`.

## Security, non-goals and dependencies
No files, DB, HTTP routes, broker connections, model training, orders, credential storage or deployment. Does not certify broker clock correctness, feed continuity, symbol identity, cross-broker comparability, data licensing or economic point-in-time availability. Separate evidence review and explicit approval are required before any real-data research use. Existing independent risk veto remains unchanged.

## Acceptance
Synthetic tests cover clean-but-unapproved, missing provenance, gap, duplicate, out-of-order, future/unclosed bars, stable fingerprints and invalid timestamps/timeframes. Test/CI evidence has **not** been verified.

In activated Windows venv from `QuantFlow-AI\\backend`:

```powershell
python tools/run_tests.py
```

Review PR and GitHub Actions before merging. See [Data Governance](DATA_GOVERNANCE.md) and [Testing Guide](TESTING_GUIDE.md).
