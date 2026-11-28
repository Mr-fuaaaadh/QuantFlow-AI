# Phase 1 Increment 3 — Offline Data Quality Preflight

This increment adds a **non-trading, read-only quality report** for validated MT5 demo historical batches. This is **not** Phase 1 completion, continuous Windows–Ubuntu synchronization, or broker-tested integration.

## Capabilities
- Validate the existing bounded JSON export with the Phase 1 Pydantic contract.
- Flag **stale or future** exports (operator-configurable age; default 24 hours).
- Flag large gaps between closed OHLC bars and irregular intervals.
- Flag zero tick-volume bars and unusually large relative bid/ask spreads on ticks.
- Display an explicit `accepted_for_research` status and issue codes with row indices.

Gaps can be normal on weekends/holidays or because broker history is incomplete. A gap flag is **not evidence of a missing market candle**. The auditor does not incorporate a broker holiday calendar. Zero tick volume is not necessarily wrong; it requires review.

## Local use (never run as a public API)
```bash
cd backend
python -m pip install -e ".[test]"
python tools/audit_history.py /private/path/xau_m5.json
python -m pytest -q
```

Exit codes: `0` clean, `2` flags for review, `1` structurally invalid input. It does not send orders, change files, initialize a database, or contact a broker.

## Trust and known limitations
- Source `mt5-demo` is validated as a literal, but a file can still be forged. Cryptographic source attestation is not implemented.
- No session/holiday calendar, spread normalization by broker tick size, volume anomaly baselines, raw tick retention guarantees, or PostgreSQL integration tests yet.
- **The existing `import_history.py` is independent of this preflight**. This tool does not enforce a mandatory import veto; import safety gating and audit persistence remain future work.
- No automatic scheduler/retry mechanism or monitored Windows↔Ubuntu ingest process has been created.
- The local snapshot endpoint remains unauthenticated. Keep the API bound to localhost.

## Next engineering gates
1. Manual real Windows MT5 DEMO export and symbol metadata verification.
2. Separate PostgreSQL test database and migrations, with isolated backups.
3. Secure and authenticated continuous transfer with replay checks and bounded retries.
4. Feed-specific market-session calendars, provenance identity and gap reconciliation.
5. Reviewed quantitative/AI development only after reliable market data.
