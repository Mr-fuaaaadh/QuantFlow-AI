# Phase 1.18 — MT5 Timestamp and Historical Session Evidence Review

**Status: EVIDENCE PENDING.** Read-only offline evidence register and regression tests. No real batch approved, no automatic timezone conversion, no database writes, no training, no trade operations.

## Source and limitation

The candidate boundaries below are copied from prior local 500-bar MT5 DEMO M5 observations. They are *candidate normalized UTC* timestamps derived under an unverified EET/EEST wall-clock assumption. This repository cannot establish their independent UTC correctness by restating them.

| Symbol | Candidate gap start UTC | Candidate gap end UTC | Duration | Context only |
|---|---|---|---:|---|
| XAUUSD | 2026-11-26 19:25 | 2026-11-26 23:00 | 215 min | Possible session/holiday; **not verified** |
| XAUUSD | 2026-11-27 19:40 | 2026-11-29 23:00 | 3080 min | Weekend closure plausible; **not verified** |
| EURUSD | 2026-11-27 21:55 | 2026-11-29 22:00 | 2885 min | Weekend closure plausible; **not verified** |

Regular MT5 symbol specification screenshots are *not* a historical holiday calendar. The observed raw +7200-second tick difference from NTP-disciplined Windows UTC is not independent proof of the epoch encoding or DST rules.

## Required independent evidence

1. Dated, broker-specific confirmation of how MetaQuotes-Demo tick epoch seconds and M5 bar timestamps are encoded relative to UTC, ideally corroborated by an independent timestamped market event. Do not infer encoding solely from the current offset.
2. Historical timezone and DST rules covering the observation period and transitions; a current +2-hour observation is insufficient to establish historical behavior.
3. Historical MetaQuotes-Demo XAUUSD and EURUSD quote/trading sessions for November 26–29, 2026, including holiday and early-close exceptions; confirm actual timezone of the schedule.
4. Evidence linking each candidate gap start/end to a genuine broker closure rather than missing bars, stale feed or mistaken normalization.

For each item, record source identity, observation date, original timezone/offset, affected symbol, original evidence reference, and any disagreement. Do not commit broker account IDs, credentials, private MT5 exports, or screenshots containing secrets. Contradictions must be escalated for operator review; missing evidence remains MISSING.

## Implemented

- `backend/app/mt5_evidence_review.py`: static, deterministic, offline evidence checklist for the three previously observed gaps; all acceptance/import/trading flags are false.
- `backend/tests/test_phase_1_18_evidence_review.py`: asserts durations, conservative gap categories and fail-closed flags.
- No change to import approval, local acceptance, session classifier, MT5 access, live systems, migrations, or dependency versions.

## Validation and release boundary

From `backend` on Windows: `python tools/run_tests.py`. CI is required before merging; new tests have not been independently run at authoring time. Passing tests only validate checklist logic, **not independent broker evidence**. Any future research acceptance requires separate operator review and explicit authorization. No import, deployment, training, trading, or automatic approval in Phase 1.18.
