# Phase 1.12 — MT5 DEMO-only timestamp provenance observation

This milestone intentionally **does not** validate historical broker UTC or DST. It adds a repeatable clock observation against the operator's Windows clock, already shown synchronized to NTP on November 30, 2026. It does not use Twelve Data, Dukascopy, any independent price feed, account credentials, prices, orders, network services, or PostgreSQL.

## Windows operator commands (CMD; from project root)

```cmd
python mt5\tools\observe_demo_clock.py --symbols XAUUSD EURUSD
```

The script is intentionally read-only: `initialize`, `account_info`, `symbol_info`, `symbol_info_tick`, and `shutdown` only. It does not create files, log accounts, change MT5 settings, call `symbol_select`, or place orders. It requires a DEMO account and always shuts down an initialized connection.

The printed report includes raw tick-as-UTC, a Windows UTC timestamp at each read, their difference in seconds, and a *candidate* tick age for raw (0h), +2h and +3h interpretations. Candidate freshness is a **diagnostic**, not a selection: market closures, delayed tick feeds, DST and other feed conventions can produce false correlations. On a normal trading weekday, a roughly +7200s discrepancy for fresh ticks may be consistent with an EET winter wall-clock encoding, but **does not prove** historical timestamps or exact MetaQuotes-Demo time policy.

## Operator evidence needed before acceptance

1. Record the redacted terminal output and independently confirm Windows W32Time remains synchronized using `w32tm /query /status`. The tool does **not** check NTP itself.
2. Compare a particular live M5 bar's displayed broker chart label and corresponding UTC time against an independently timestamped reference, or obtain broker-issued documentation of actual time conventions, not merely local tick differences.
3. Verify DST convention with evidence from another season. Without this, the EET/EEST hypothesis remains provisional.
4. Obtain MetaQuotes-Demo's own XAUUSD and EURUSD historical session/holiday calendars for November 26–30, 2026, resolving each of the three already flagged gaps.

Do not clear `BAR_GAP` warnings or import the existing 500+500 M5 candles until the independent UTC/session evidence has been reviewed. The report always sets `independent_utc_verified=false`, `historical_dst_policy_verified=false`, `accepted_for_research=false`, `database_import_authorized=false`, and `approved_for_trading=false`.

This is research-only and DEMO-only. No trading, AI training, deployment, merge or database write is authorized.
