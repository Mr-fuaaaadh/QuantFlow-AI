# QuantFlow AI Architecture (Planned)

## System boundary
1. MetaTrader 5 demo terminal: market quotes, symbol metadata, charts and future broker-side protection.
2. Read-only Python API: market-data normalization and testable analytical findings.
3. Fundamental intelligence: official economic releases, central-bank events, point-in-time surprises.
4. Technical / quantitative research: structure, regimes, liquidity proxies, independent baseline models.
5. News/NLP and multi-agent analysis: separate optional later phases; not required for execution or stop protection.
6. Independent deterministic risk guardian: mandatory stop, bounded exposure, expiry checks and position reconciliation.
7. Historical replay / walk-forward / demo forward validation before considering any implementation changes to execution.

## Decision boundary
- Models provide evidence and advisory views, not unreviewed broker order requests.
- All timestamps must be UTC, timezone-aware. Decisions expire; stale => WAIT.
- Each claim is associated with source, observed timestamp and ingestion timestamp where relevant.
- The independent MT5 layer enforces protections even when the backend is unavailable.

## First deliverable
Phase 0 proves project packaging, read-only FastAPI endpoint, schema-level rejection of actionable BUY/SELL and a non-trading MQL5 scaffold. No execution or LLM capability is implemented.
