# Phase 1.11 — Local history evidence and acceptance gate

**Scope:** operator-approved code/tests/documentation only. No merge/deploy, automatic acceptance, database import, broker orders or account access.

## Verified on the user's Windows MetaQuotes-Demo terminal (2026-11-30)

- Python backend: 95 tests passed, one skipped before this PR.
- Windows Time service successfully synced with `time.windows.com` (Leap Indicator 0, Stratum 5).
- XAUUSD and EURUSD MT5 ticks still reported approximately +7200 seconds relative to synced UTC. This isolates a reproducible **feed/terminal timestamp interpretation discrepancy**; it does **not** independently prove what the historical epoch means.
- The operator used the opt-in EET/EEST wall-clock hypothesis to export 500 M5 candles per symbol. Strict history schema validation passed; raw timestamp sidecars contained 500 audit records each.
- Audit flagged three gaps requiring source trading-session evidence:
  - EURUSD 2026-11-27 21:55 → 2026-11-29 22:00 UTC (2885 minutes)
  - XAUUSD 2026-11-26 19:25 → 2026-11-26 23:00 UTC (215 minutes)
  - XAUUSD 2026-11-27 19:40 → 2026-11-29 23:00 UTC (3080 minutes)
- Thanksgiving/weekend closures are **plausible**; MetaQuotes-Demo's exact session schedule is **not proven**.

## Local-only read-only report

From project root on Windows (with the project's virtual environment active):

```cmd
cd backend
python tools\local_data_acceptance.py --file ..\data\xauusd_m5_eet_trial_001.json --file ..\data\eurusd_m5_eet_trial_001.json
cd ..
```

The script reads the existing private normalized batch JSON files and corresponding `<filename>.timestamp-audit.json`. It checks strict Pydantic history shape, timestamp audit count/policy/exact raw→normalized relationships, data-quality issues and exact >3-interval gaps. It prints only file basenames and diagnostics, without credentials, private paths or account identifiers. It does not connect to MT5, the network or PostgreSQL.

**Interpretation:** `ready_for_operator_evidence_review=true` means local evidence is structurally consistent. `accepted_for_research`, `independent_utc_verified` and `database_import_authorized` remain **false** by design, regardless of the exit code. Exit 0 means only that local evidence is readable and consistent.

## Outstanding independent verification

1. Obtain a **time-stamped independent UTC price/event reference** for the same underlying instrument and the precise instant in question (not simply a broker name or guessed UTC offset). Record source and evidence privately; do not upload credentials, personal account details or proprietary tick files.
2. Verify MetaQuotes-Demo bar/tick chronology and compare uncorrected source stamps to the independent reference across multiple sessions, including DST transitions if available. Explain and resolve apparent timezone/epoch conventions.
3. Obtain authoritative **MetaQuotes-Demo** XAUUSD/EURUSD trading-session/holiday hours covering 26–30 November 2026; reconcile each observed gap, not just the generic US holiday schedule.
4. Run the local report and retain sidecars as quarantined evidence. Only after documented human review should the operator separately approve a controlled, isolated ingestion test. The current report is not an ingestion authorization.

**Stop conditions:** mismatch, ambiguous DST hour, raw audit missing, invalid OHLC, future date, unexplained gaps or missing independent evidence → no research acceptance. Do not suppress `BAR_GAP` findings or relabel data as verified.

Future PostgreSQL integration remains a separately authorized operator operation in an isolated database, never the user's existing client project databases. No server deployment occurs in this milestone.
