# Phase 1: Read-only MT5 Market Data — Increment 1

## Status
Implemented in this PR: **one-shot Windows MT5 demo quote export**, a strict Pydantic schema, private local-file read with 30-second data expiry, and tests. This is a partial Phase 1 increment; it is **not** automatic Windows→Ubuntu transport, continuous collection, candle/tick storage or validated MT5 live integration.

## Data flow
```text
Windows MT5 DEMO terminal
  -> Windows-only Python MetaTrader5 client (no order calls)
  -> one-shot JSONL export
  -> operator-managed private file transfer (not implemented)
  -> Ubuntu FastAPI reads configured local private file
  -> GET /api/v1/market/snapshot?symbol=XAUUSD
```

## Windows prerequisite and export
Requires Windows with MT5 terminal logged into a **DEMO** account and Python `MetaTrader5` package installed separately.

```powershell
python -m pip install MetaTrader5
python mt5/tools/export_demo_snapshot.py --symbol XAUUSD --output C:\quantflow\snapshots.jsonl
```

The export does not log the account ID or credentials. It explicitly rejects real accounts. For a broker symbol with a suffix, pass the exact broker symbol. The script makes no trade requests and runs once when invoked.

## Ubuntu/backend
Copy JSONL to a **private** server path through your own authenticated file-transfer process (transport is **not** supplied by this PR). Exported JSONL should never be committed or placed in a public webroot.

```bash
export QUANTFLOW_MARKET_SNAPSHOT_FILE=/path/to/private/snapshots.jsonl
cd backend
python -m pip install -e ".[test]"
python -m pytest -q
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

`GET /api/v1/market/snapshot?symbol=XAUUSD` returns latest validated snapshot only if the file exists and the broker quote is at most 30 seconds old. Otherwise it returns HTTP 503 (unavailable), not fabricated fallback price. This endpoint is **unauthenticated**, so **do not expose the backend beyond localhost** before API authentication is implemented. It does not read broker credentials or provide order operations.

## Validation
- Demo-account guard in the collector; no use of trading API.
- Reject missing/invalid symbols, non-UTC or reversed dates, negative/NaN quotes, invalid tick/lot metadata, inconsistent spread, wrong symbol, future/stale quotes, corrupted latest JSONL record.
- Demo mode is checked by the local exporter; the backend checks the exported source tag. A source string is not cryptographic proof of a demo account. Secure authentication/attestation is deferred.
- Market prices, fees, session rules and instrument specification must not be assumed consistent across brokers.

## Remaining Phase 1 tasks
1. Validate exporter manually on actual Windows MT5 demo terminal; capture sanitized evidence.
2. Read-only candles and ticks with correct timezone, history availability, closed-bar and gap semantics.
3. Secure authenticated Windows–Ubuntu transfer, replay protection and idempotent ingestion.
4. Database migrations, retention, duplicate handling, multi-symbol support and data-quality observability.
5. Only then consider continuous synchronization. **No trading code**.
