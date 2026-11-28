# API Contracts and Data Schemas

## Contract status
**Implemented in Phase 0**
- `GET /health` → `{"status":"ok","execution":"disabled"}`.
- `GET /api/v1/decision/example` → validated, advisory WAIT result with `execution_allowed=false` and `risk_approved=false`.

**Not implemented / proposed**
- MT5 market snapshot ingestion, calendar, fundamental and news endpoints, trade planner, position/portfolio views, trained model inference, agents and dashboard. Do not claim connectivity or realtime data.

## Existing decision schema
`TradingDecision` in `backend/app/schemas.py`:
- `symbol`: nonempty string.
- `decision`: enum BUY / SELL / WAIT / HOLD / EXIT; Phase 0 rejects BUY and SELL.
- `reasoning`: nonempty string.
- `data_timestamp`, `expires_at`: optional datetime.
- `entry_price`, `stop_loss`, `take_profit`: optional positive floats.
- `execution_allowed`, `risk_approved`: always false; schema rejects true.

This is a foundation contract, not a full production signal protocol. Future proposal: use Decimal/tick-based conversions and strict UTC-aware timestamps to avoid financial rounding issues.

## Future event envelope proposal
```json
{
  "schema_version": "1.0",
  "event_id": "example-only",
  "source": "demo-data",
  "symbol": "XAUUSD",
  "event_time_utc": "2026-11-28T10:00:00Z",
  "ingested_at_utc": "2026-11-28T10:00:01Z",
  "available_as_of_utc": "2026-11-28T10:00:01Z",
  "quality_flags": [],
  "payload": {}
}
```
All example values are fictitious. Require source ID, provider rights, quality flags, immutable snapshot/reference ID, version and ingestion trace in actual implementation.

## Future decision proposal
A complete advisory decision adds `decision_id`, `evidence[]`, `opposing_evidence[]`, `signal_expiry`, `market_regime`, `news_risk`, `model_version`, `policy_version`, `proposed_sl_anchor`, `proposed_targets[]`, `risk_veto_reasons[]`, and `simulation_only=true`. No raw model text becomes an order instruction.

## Temporal guarantees
All inputs must include UTC event/publication/ingestion times; economic release vintage matters. An as-of query cannot return future values. Reject stale snapshots, unknown broker symbol metadata, inconsistent currency conversions and unsupported payload versions.

## Security boundaries
Backend may offer advisory evidence but cannot authorize broker execution. Any future order interface requires a separate approved design, authenticated local bridge, replay protection, idempotency, risk guardian and demo restriction. See [ENGINEERING_TESTING_PLAN](ENGINEERING_TESTING_PLAN.md).
