# MT5 / MQL5 Agent Instructions

This document supplements [root AGENTS.md](../AGENTS.md). **MT5 remains demo-only**, and the current `QuantFlowResearchEA.mq5` must remain read-only.

## Non-negotiable execution invariants
- No real-account orders. No execution-enabled defaults; never bypass the demo-account check in any future executor.
- Do not add order-placement calls in the research-only milestone.
- A separately approved demo position must have a broker-side protective stop on entry; never move that stop away to raise original accepted risk.
- Strict independent risk limits on equity exposure, concurrent positions, realized losses, drawdown, spread, staleness and margin. AI cannot change these.
- Market-derived SL uses confirmed structure invalidation and valid volatility/spread buffer. TP uses identified market levels; actual RR is calculated, not forced to a multiple.
- Resolve symbol aliases, min/max/step lot, contract size, tick size/tick value, stop/freeze levels and fill modes through broker metadata.
- Fail closed on invalid account mode, missing symbol metadata, stale quotes, unavailable news constraints or inconsistent analysis.
- Prevent duplicate actions with stable idempotency identifiers and reconciliation (future executor only).
- No martingale, grids, averaging down, future-looking candles or indicator repainting.

## MQL5 development
- Use `#property strict`, clear lifecycle handling, closed-bar logic for trade decisions, and bounded lookback windows.
- Validate handles, history readiness, stop direction, volume steps, symbol digits, spread and terminal errors.
- Log reason codes without credentials. Avoid print-flooding on every tick.
- Clearly differentiate tick count volume from centralized traded volume or real order flow.
- Maintain broker-side protections when Python, network or AI services are down.

## Tests and proof
Use MetaEditor to compile on the target MT5 version; capture compiler output (0 errors required). Use Strategy Tester or deterministic MQL5 test fixtures when a strategy exists. Never claim compilation or backtesting without real output. See [TESTING_GUIDE](../docs/TESTING_GUIDE.md).

## Scope boundary
External Python bridge integration and any demo execution are separate future reviewed PRs; an AI decision by itself must never place an order.
