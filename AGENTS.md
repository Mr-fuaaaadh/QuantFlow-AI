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
Phase 0 and Phase 1 read-only snapshot + historical export/import code are merged. Windows MT5 demo integration, automated transport, PostgreSQL deployment, model inference, dashboard, and any trading execution remain unverified or unimplemented. All trading execution disabled. See [Complete Architecture Blueprint](docs/ARCHITECTURE_BLUEPRINT.md) and [README Audit](docs/README_AUDIT.md).

## Agent handbook and authoritative references
- All changes must respect **this root policy**, followed by relevant nested instructions: [backend/AGENTS.md](backend/AGENTS.md), [mt5/AGENTS.md](mt5/AGENTS.md), [docs/AGENTS.md](docs/AGENTS.md).
- Use the [Documentation Index](docs/DOCUMENTATION_INDEX.md) to locate product requirements, implementation guidance, API contracts, testing, data/model governance, operations and security policies.
- [CONTRIBUTING.md](CONTRIBUTING.md) and [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md) define PR review and test evidence. [SECURITY.md](SECURITY.md) is the security policy.
- Features described in specs are **not automatically implemented**; verify code and tests before claiming behavior.
- Documentation and PR approval do not grant authorization for demo order execution, live trading, automatic deployment or increasing trading risk.
