# QuantFlow AI Agent Instructions

## Mission and safety
Build an evidence-driven Forex research and MT5 **demo-only** execution system. Do not claim profitability, institutional intent, or verified model performance without evidence.

## Repository workflow
- Work only in feature branches; open a pull request for review. Never merge without explicit approval.
- Do not place broker credentials, personal account IDs, API keys, news-feed licenses, or raw private trading history in Git.
- No external deployments or live orders.
- Tests and reproducible data-provenance evidence are required for functional changes.

## Architecture constraints
- MQL5 and MetaTrader 5 own the execution and protective stop state.
- Python backend supplies advisory, timestamped analytical evidence; it must not bypass the MQL5 risk guardian.
- Failed, missing, expired, or inconsistent AI signals default to WAIT. No new orders.
- Mandatory initial protective SL for any future demo execution. Never widen an open-position SL to increase original risk.
- Market-derived SL/TP use technical invalidation, liquidity, volatility, spread and broker constraints. No required fixed pip distances or fixed R:R.
- No martingale, grid averaging, recovery escalation, hindsight features, repainting, or lookahead bias.
- Enforce independent configurable per-trade risk, combined exposure, daily loss and maximum drawdown limits.
- OTC broker tick volume is not consolidated institutional order flow. Label footprint estimates as proxies.

## Research quality
- Use point-in-time macroeconomic releases and revisions; mark source, publication and ingestion timestamps.
- Separate historical training, validation and forward-testing periods. Account for spread, commission, slippage and swaps.
- Prefer deterministic baseline strategies before introducing ML, NLP or multi-agent systems.

## Current milestone
Phase 0 repository foundation only. All trading execution disabled.
