# QuantFlow AI — API Contracts and Data Schemas

> **Verified repository code status (2026-11-28):** These are the routes in `backend/app/main.py`. There are no deployed, broker-tested, authenticated trading services.

## Actual current read-only routes

| Route | Response | Failure / safety behavior |
|---|---|---|
| `GET /health` | `{"status":"ok","execution":"disabled"}` | Process health, not broker health |
| `GET /api/v1/decision/example` | `TradingDecision` with `decision: WAIT`, `execution_allowed: false`, `risk_approved: false` | Pydantic rejects BUY/SELL and execution approval in Phase 0 contract |
| `GET /api/v1/market/snapshot?symbol=XAUUSD` | `MarketSnapshot` read from local private JSONL export | Returns HTTP 503 if missing/stale/wrong symbol/malformed; HTTP 422 on invalid query input |

**Security:** Snapshot endpoint is currently **unauthenticated**. Bind the backend to `127.0.0.1` only. Do not publish it through any existing reverse proxy.

## Implemented data contracts

**`TradingDecision`** in `backend/app/schemas.py`: nonempty symbol and reasoning, WAIT/HOLD/EXIT supported; BUY/SELL prohibited. Optional entry/stop/take-profit are descriptive only; `execution_allowed` and `risk_approved` must be false.

**`MarketSnapshot`** in `backend/app/market_data.py`: schema version `1.0`, source `mt5-demo`, broker symbol, UTC observation and collection timestamps, bid/ask, digits, point, spread, tick size and volume constraints. Validated by `read_latest_snapshot`, which rejects data older than 30 seconds and malformed exports.

**`Bar`, `Tick`, `HistoryBatch`** in `backend/app/history_models.py`: UTC OHLC/tick records, positive finite quotes, strict ascending timestamps, no duplicate row keys, bounded record counts, latest export timestamp and closed-bar flag. Historical batch import is an **operator-run file-to-database CLI**, not an HTTP endpoint.

**SQL history store** in `backend/app/history_store.py`: explicit `mt5_history_imports`, `mt5_history_bars`, `mt5_history_ticks`. Duplicate batches or overlapping rows are skipped. Existing tick key `symbol + millisecond` may discard distinct same-millisecond quotes, and broker provenance is not stored as a uniqueness dimension. Keep brokers isolated.

## Proposed, NOT implemented API families

- Authenticated historical candles/ticks and instrument metadata query.
- Point-in-time economic releases, expectations and policy snapshots.
- Deterministic technical structure, regime and risk explanations.
- Versioned model evaluations and source-grounded research reports.
- Read-only dashboard endpoints, strategy experiments and audit views.
- Secure continuous synchronization and ingestion protocol.

No order execution endpoint, live broker controller or real-money automation is approved.

## Proposed future evidence envelope (not an existing schema)

```json
{
  "schema_version": "future",
  "source_id": "provider-id",
  "event_id": "unique-source-event",
  "event_time_utc": "2026-11-28T10:00:00Z",
  "published_at_utc": "2026-11-28T10:00:01Z",
  "ingested_at_utc": "2026-11-28T10:00:02Z",
  "available_as_of_utc": "2026-11-28T10:00:02Z",
  "quality_flags": [],
  "payload": {}
}
```

Actual future contracts must enforce as-of joins, source lineage, schema version, immutable raw digests, input freshness, and licensing rights. AI output must not directly become an MT5 action. See [Complete Architecture Blueprint](ARCHITECTURE_BLUEPRINT.md), [Data Governance](DATA_GOVERNANCE.md), [Model Governance](MODEL_GOVERNANCE.md).
