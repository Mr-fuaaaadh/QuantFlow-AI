# Phase 1.19 — Independent MT5 Evidence Verification Workflow

**Implemented:** read-only, offline evidence inventory and synthetic regression tests. **Not implemented:** independent broker verification, UTC/DST policy selection, historical holiday calendar acceptance, import approvals or trading.

## Inputs and provenance

Operator maintains a private directory **outside the repository** containing original evidence files and a JSON manifest. Sources may be broker statements, independent references, or operator observations. Source labels are *claims*, not proof. The inventory hashes supplied bytes to detect changes and reports only the category, symbol and digest-match result. It never reads MT5, a database, or a network service; never exports file contents or paths.

Example synthetic-only `manifest.json` (replace the digest with the actual SHA-256 of the local evidence file; never commit either file):

```json
{
  "schema_version": 1,
  "items": [{
    "category": "BROKER_EPOCH_CONVENTION",
    "symbol": "XAUUSD",
    "observed_at_utc": "2026-11-30T15:20:53+00:00",
    "source_type": "OPERATOR_OBSERVATION",
    "evidence_file": "sample.txt",
    "claimed_sha256": "0000000000000000000000000000000000000000000000000000000000000000"
  }]
}
```

Categories: `BROKER_EPOCH_CONVENTION`, `HISTORICAL_DST`, `HISTORICAL_SYMBOL_SESSIONS`, `GAP_BOUNDARY_CORROBORATION`. Source types: `BROKER_DOCUMENT`, `INDEPENDENT_REFERENCE`, `OPERATOR_OBSERVATION`. Supported symbols: `XAUUSD`, `EURUSD`. Dates require explicit UTC offsets.

Run from `backend` in a configured Python environment:

```powershell
python tools/review_independent_evidence.py C:\\private-evidence\\manifest.json
python tools/run_tests.py
```

A digest match only means the local file bytes match the manifest's claimed hash. It does **not** establish the source's authenticity, independent corroboration, broker timezone, historical DST or closure. A mismatched hash exits with code 2. Invalid, missing, symlinked, oversized, path-traversing or malformed inputs fail closed with a redacted error and code 2. The tool does not write evidence files. It cannot determine whether private content contains secrets; never publish it.

## Independent review required

1. Broker-specific timestamp epoch convention, independently corroborated (current +2h MT5 observation and NTP Windows sync are insufficient).
2. Dated historical broker timezone/DST evidence including transitions.
3. November 26–29, 2026 MetaQuotes-Demo XAUUSD/EURUSD historical sessions and holiday exceptions, with stated timezone.
4. Independent corroboration for each of the three candidate M5 gaps in [Phase 1.18](PHASE_1_18_MT5_EVIDENCE_REVIEW.md).

Human review must establish authenticity, source independence, timezone, symbol, date coverage and contradictions; record references privately. Unavailable or contradictory evidence remains **PENDING**. Hashes alone cannot resolve it.

## Safety, outputs, acceptance tests and dependencies

`backend/app/independent_evidence.py` returns an offline inventory with all verification, research acceptance, import and trading flags hardcoded false. It includes the previous Phase 1.18 gap review unchanged. No changes to `import_approval.py`, import paths, broker access, production DB, live accounts, deployment or model training. `backend/tests/test_phase_1_19_independent_evidence.py` covers matching and changed hashes, malformed metadata, UTC enforcement, traversal, missing files, symlinks, oversized manifests and fail-closed flags. Tests are synthetic and **must be run in CI and Windows before merge**; do not interpret passing tests as independent evidence.

Future research acceptance requires a separately reviewed evidence decision and explicit operator authorization; this phase does not issue approval receipts. No automatic policy selection, import, training, deployment or trading.
