# Architecture Decision Records (ADR Index)

Record significant decisions with status, date, alternatives, consequences and review owner. These are historical product decisions and proposals; they are **not** proof of implemented modules.

## ADR-001 — Read-only / demo-first foundation
**Status:** Accepted design policy.  
**Decision:** MT5 is the terminal and future execution boundary. Phase 0 is read-only. Any order-placement functionality is a separate reviewed milestone with an independent guardian.  
**Rationale:** Prevent financial risk while data quality and testing are immature.  
**Consequence:** FastAPI model opinions never imply an executable permission.

## ADR-002 — Market-based SL, TP and R:R
**Status:** Accepted design policy; not yet implemented.  
**Decision:** Stop placement derives from setup invalidation with volatility/broker constraints; profit targets derive from observed structure/liquidity. RR results from levels and costs, never from fixed pips/multiples. Lot size responds to monetary risk cap.  
**Consequence:** Some attractive-looking signals must be rejected because actual net opportunity is insufficient.

## ADR-003 — Point-in-time fundamental/news storage
**Status:** Accepted design policy; not yet implemented.  
**Decision:** Store release dates, forecast/actual/prior/revised vintages and source provenance; replay only data available at each historical instant.  
**Consequence:** More data storage and engineering complexity, but prevents hindsight leakage.

## ADR-004 — AI advisory, deterministic risk policy
**Status:** Accepted design policy; not yet implemented.  
**Decision:** Separate verified calculations from ML/LLM interpretation and risk enforcement. No LLM can change account mode, trade risk, protective stops or permissions.  
**Consequence:** AI disagreement produces transparent uncertainty and often WAIT.

## ADR-005 — Institutional data claims
**Status:** Accepted research policy.  
**Decision:** OTC FX broker tick volume and SMC patterns are proxies; CFTC futures reports are delayed. Do not claim direct interbank visibility.  
**Consequence:** Features and dashboard use explicit OBSERVED/DERIVED/INFERRED/UNKNOWN labels.

## ADR-006 — Research-first dashboard
**Status:** Proposed.  
**Decision:** Prefer explainable source-linked research UI and strategy laboratory before a trading control panel.  
**Consequence:** No order-control widgets in the initial dashboard.

## ADR-007 — Multi-agent and MiroFish-inspired scenarios
**Status:** Proposed.  
**Decision:** Optional later-stage research and simulation after measurable baseline improvements.  
**Consequence:** Not a prerequisite for Phase 1 market data.

## Open decisions
Initial broker/symbol, source licensing, infrastructure resource allocations, loss cap configuration, regulatory eligibility, deployment location, whether to require optional ONNX and initial dashboard ownership. Resolve through separate reviewable PRs.
