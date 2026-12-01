# Phase 2.1 — Deterministic Technical Baselines (Draft)

This increment adds a **pure, research-only** technical calculation module. It is not a trading strategy, real-data acceptance, database import, AI model, deployed service, or execution authorization.

## Implemented
- `confirmed_pivots`: strict swing highs/lows using configurable left/right closed-bar windows. The pivot is **not available** until its right-side confirmation bar closes. Equal highs/lows are not strict pivots.
- `latest_atr`: simple mean true range (not Wilder-smoothed ATR); requires `period + 1` closed bars, including prior close for each true range.
- `structure_events`: close-only breaks of the most recently confirmed high/low, with one event per pivot. The first break is BOS; a break opposite the last break bias is labeled CHoCH. These are deterministic **price-action proxies**, not verified institutional activity.
- `analyze_closed_bars`: typed immutable snapshot with `RESEARCH_ONLY` or `INSUFFICIENT_DATA`; `execution_allowed` is always false. Unknown bias is not a buy/sell signal.

## Data provenance and limitations
Input is already-validated `app.history_models.Bar` objects, in chronological order, with `closed=True`. This module does not fetch from MT5 or authorize quarantined private history. Synthetic test candles only. It does not validate historical broker session calendars, independently prove UTC epoch conventions, infer broker volume as institutional flow, or assess gap causes. Do not feed quarantined MT5 exports into the module as accepted research evidence without separate review.

Gaps are not interpolated; the pivot windows count observed candles, not elapsed wall-clock time. Production-quality research needs explicit gap/session policies, freshness gates, symbol/timeframe provenance and multi-timeframe confirmation. ATR here is a baseline rather than a calibrated volatility/risk parameter.

## Review and tests
Run from `backend`:

```powershell
python tools/run_tests.py
```

Tests in `tests/test_phase_2_technical_baselines.py` cover synthetic confirmation delay, ties, true range, one-time close breaks, short data, invalid input, and execution-disabled outputs. Passing tests do **not** authorize import, training, live/demo execution, or deployment. CI and operator Windows tests must be inspected before merge.

## Next increment
Add explicit timeframe/session-gap context and chronological replay evidence before connecting this engine to any approved dataset or read-only API. All existing HMAC import approval gates remain unchanged.
