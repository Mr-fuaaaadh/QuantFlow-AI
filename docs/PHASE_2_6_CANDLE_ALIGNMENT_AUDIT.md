# Phase 2.6 — MT5 ↔ Independent-Reference M5 Candle Alignment Audit

**Status: Implemented in draft PR; Windows/CI verification pending until checked.** This is an *offline, read-only, hypothesis-testing* software increment, not a source-truth, real-data acceptance or model-training milestone.

## Purpose and inputs

`app.candle_alignment_audit.audit_candle_alignment` accepts two **caller-supplied, validated, closed** `Bar` sequences for the **same EURUSD or XAUUSD M5 symbol**:

1. **MT5 MetaQuotes-Demo** bars with timestamps *labeled candidate UTC*, e.g. the prior **unverified** EET/EEST normalization trial. These are not independently proven UTC times.
2. **Reference** bars with *operator-reported UTC* open times, reference provider, feed classification (`INDICATIVE`, `EXCHANGE`, etc.), capture timestamp, rights-review and independence-review claims. These are not authenticated by the function.

Each `AlignmentSource` records source role, symbol, `M5`, provider reference, feed kind, UTC capture timestamp and metadata claims. `as_of_utc`, a selected integer `candidate_shift_minutes`, `minimum_pairs` (at least 3), and optional price-unit `price_tolerance` complete the input contract.

**An explicit shift is only a hypothesis** applied to *already UTC-labeled candidate* MT5 open times for comparison: `reference_open = candidate_mt5_open + candidate_shift_minutes`. A -120-minute hypothesis may help inspect an observed +2-hour discrepancy, but it must not be automatically saved as broker timezone policy or applied a second time to previously normalized data. This code **never detects/selects a shift automatically** and does not interpret historical DST.

## Output / evidence

`CandleAlignmentAudit` contains source observation SHA-256 fingerprints (same canonical fields as Phase 2.4), selected shift, exact timestamp-matched pairs, absolute OHLC differences per pair, maximum absolute OHLC difference, unmatched bars by feed, machine-readable findings and a fail-closed review status.

- `BLOCKED` for missing or insufficient overlaps, unmatched timestamps, observed gaps (which may be holidays/weekends), missing data-rights claims, unreviewed independence, matching provider references or operator-configured OHLC tolerance breaches.
- `HUMAN_REVIEW_REQUIRED` when none of those *synthetic code-level findings* remain. Even this status **does not** validate the broker's UTC encoding or independent source authenticity.
- Always `independent_utc_verified=False`, `historical_dst_verified=False`, `broker_sessions_verified=False`, `accepted_for_research=False`, `database_import_authorized=False`, `training_authorized=False`, `execution_allowed=False`.
- A high OHLC difference between different OTC/indicative feeds is not itself evidence of a UTC time mismatch. `price_tolerance` is **optional and provided in raw instrument price units**, never an assumed fixed pip value.

## Failure behavior and safety

Reject missing or mismatched symbol/timeframe, unsupported feed role, naive/non-UTC capture or as-of timestamp, future captures, not-yet-closed candles, misaligned M5 opens, duplicate/out-of-order/overlapping bars, malformed hypotheses and invalid tolerances. Each bar must have fully closed **at source capture**, so a screenshot made at 07:32 UTC cannot validate the still-open 07:30–07:35 UTC candle; instead choose 07:25–07:30 or earlier.

No market data is fetched, scraped, automatically downloaded, stored, transmitted, imported or approved. **Do not scrape TradingView**, rely on screenshots as export rights, commit licensed reference candles, raw broker export bytes, account numbers, credentials or unredacted screenshots. Reference `ICE — Indicative data` observed on a TradingView chart is a different feed, not authoritative MT5 historical OHLC or broker timestamp policy. Source independence and rights remain human-reviewed claims.

No HTTP endpoints, MT5 terminal calls, DB writes, execution wiring, AI model fitting, continuous sampling or deployment. Existing independent risk veto is unchanged and always takes precedence.

## Real evidence required before any future data approval

1. Obtain permitted, documented **closed** M5 candles for the same symbol and time interval from MetaQuotes-Demo and an actually independent source; record original timestamp semantics and source reference privately.
2. Review exact UTC candle **opening instants**, including a separately documented broker-to-UTC interpretation supported by independent timestamped events, over several sessions and historical DST boundaries. The 1 December 2026 screenshots showing approximate +2-hour clocks are useful *preliminary* observations only.
3. Reconcile the previously identified Nov 26–29, 2026 **XAUUSD and EURUSD** candidate gaps against dated **MetaQuotes-Demo** historical session/holiday schedules; a duration resembling a holiday is not confirmation.
4. Independently review source authenticity, timestamp provenance, licensing, expected cross-feed differences and retained evidence before a *separate explicit* research acceptance decision. No acceptance issuer is provided by this increment.

**Existing quarantined 500-M5-candle XAUUSD/EURUSD exports remain unapproved.** This module does not access them.

## Tests and Windows verification

Synthetic tests in `backend/tests/test_phase_2_6_candle_alignment_audit.py` exercise zero/two-hour hypothesis, identical and differing OHLC, incomplete bars, mismatched symbols/timeframe, source rights/independence, gap/unmatched counts, missing reference, stable SHA-256 and invalid inputs. No real-provider performance or historic UTC correctness can be inferred from these tests.

From an activated Windows venv **already in** `C:\\Users\\USER\\QuantFlow-AI\\backend`:

```powershell
git fetch origin
git switch feat/phase-2-6-candle-alignment-audit
python tools/run_tests.py
```

Check [GitHub Actions](../.github/workflows/backend-tests.yml) for this branch and review the draft PR before merging. Do not mistake code merge, a green test suite or a pair of chart images for authorization to train on unverified history.

## Dependencies and reference documentation

- [Phase 2.4 — Dataset Quality](PHASE_2_4_DATASET_QUALITY.md)
- [Phase 2.5 — Provenance Readiness](PHASE_2_5_PROVENANCE_READINESS.md)
- [Phase 1.18 — Broker Timestamp Evidence](PHASE_1_18_MT5_EVIDENCE_REVIEW.md)
- [Phase 1.19 — Independent Evidence Inventory](PHASE_1_19_INDEPENDENT_EVIDENCE.md)
- [Data Governance](DATA_GOVERNANCE.md) and [Testing Guide](TESTING_GUIDE.md)
