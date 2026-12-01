# Phase 2.2 — As-of Multi-Timeframe Replay (Draft)

Research-only pure-Python module `backend/app/multi_timeframe_replay.py` adds M5/M15/H1/H4 as-of analysis on separately supplied, already validated closed-bar streams. It reuses Phase 2.1 swing, structure and simple ATR calculations.

## Time correctness
- A bar timestamp is its UTC **open**. A bar is visible only at or after `open + timeframe duration`.
- Every checkpoint independently filters future bars before invoking the technical baseline. Chronological replay checkpoints must be strictly increasing.
- Duplicate, unordered, overlapping, non-UTC and unsupported timeframe inputs are rejected.
- Missing observed bars are flagged as `GAP_REVIEW_REQUIRED` (including legitimate market closures); no silent interpolation, broker-session or DST assumptions.
- Multi-frame consensus is `UP`/`DOWN` only when every requested frame is research-ready and agrees; otherwise `MIXED` or `UNKNOWN`. This is a **description of price-action proxies**, not a signal.
- Execution is always disabled. No imports, DB writes, API routes, broker connections, model training or live orders.

## Scope limitations
This is not a market-data validation approval, a production-grade multi-timeframe strategy, a resampling implementation, or evidence of forecasting performance. The frames must represent a single instrument and coherent provider; provenance validation and exchange/broker calendar review are outside this increment. M15/H1/H4 must be provided explicitly, not synthesized from quarantined M5. A gap may reflect a weekend or holiday and needs independent review.

## Validation
Synthetic negative tests in `backend/tests/test_phase_2_2_multi_timeframe_replay.py` cover future-bar exclusion, higher-timeframe close boundaries, gap veto, insufficient data, ordering and invalid inputs.

On Windows:

```powershell
cd C:\Users\USER\QuantFlow-AI
git fetch origin
git switch feat/phase-2-2-mtf-replay
.venv\Scripts\Activate.ps1
cd backend
python tools/run_tests.py
```

GitHub Actions and local Windows tests are **not yet verified** for this draft. Do not merge until tests and review pass. Real-data acceptance and all execution gates remain unchanged.
