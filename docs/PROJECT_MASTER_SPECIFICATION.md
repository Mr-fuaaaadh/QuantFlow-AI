# QuantFlow AI — Complete Project Master Specification

> **Status:** Proposed product specification, not a statement of implemented or validated functionality.  
> **Platform:** MetaTrader 5 / MQL5 + optional Python research services.  
> **Current delivery policy:** research and **demo-only** execution; all order execution disabled until separately implemented, reviewed, tested and expressly authorized.  
> **Repository:** https://github.com/Mr-fuaaaadh/QuantFlow-AI  
> **Last revised:** 2026-11-28

## 1. Executive summary

QuantFlow AI is an evidence-driven Forex and gold market intelligence platform combining technical analysis, macroeconomics, central-bank policy, economic calendars, licensed financial news, market microstructure proxies, quantitative models, and explainable multi-agent research. Its purpose is to help analyze **what to trade, when to trade, why, when not to trade, and how to manage bounded risk**. MetaTrader 5 is the intended terminal and demo trade manager. An external Python service may later supply research, time-series data and ML inference; it must never bypass broker-side safety controls.

This is not a guaranteed-profit bot, not direct access to bank order books, not high-frequency institutional infrastructure and not an autonomous, unrestricted trading agent. Safe **WAIT / NO TRADE** is a first-class decision.

## 2. Product goals and non-goals

### Goals
1. Analyze major FX pairs and XAUUSD independently, respecting differing contract specifications and session behavior.
2. Produce auditable macro/fundamental currency outlooks from point-in-time releases and policy.
3. Produce non-repainting technical and liquidity observations from closed candles and reliable broker metadata.
4. Interpret news with source provenance, publication times, impact and uncertainty.
5. Rank multiple trade hypotheses, distinguish factual indicators from model inferences, and explain conflicts.
6. Select appropriate regimes and **optional** strategies; abstain when evidence or safety is insufficient.
7. Derive SL from market invalidation, structure, spreads, minimum stop levels, and volatility; TP from viable liquidity/structure targets. **Never force fixed SL/TP pips or fixed R:R.**
8. Size positions by validated monetary risk, not by constant lot size. Enforce per-position, aggregate, daily and drawdown limits independently.
9. Reproduce historical decisions using only evidence available as of the original decision timestamp, including economic revisions.
10. Support progressive validation: unit tests → deterministic replay → out-of-sample → walk-forward → demo forward test.

### Non-goals for initial releases
- Live-money deployment, unauthorized FX access, guaranteed win rate, 100% institutional detection.
- MiroFish simulations driving broker orders; agents proposing unchecked executable text.
- Selling or scraping unlicensed market/news data.
- Broker-neutral lot calculations without reading symbol tick size/value, margin rules and trading constraints.
- Reinforcement learning or continuous online weight changes before strong benchmarks exist.

## 3. Users and use cases

- Research operator: view currency fundamentals, major events, technical zones, conflicting evidence and reasoning.
- Quant developer: replay historical data, develop features, train on point-in-time data and measure drift.
- Demo trader: evaluate research-generated hypothetical setups under deterministic risk limits.
- Administrator: configure allowable instruments, account mode, hard caps, kill switches, model approvals and audit log.

Use cases: daily market briefing; upcoming-event risk dashboard; multi-timeframe chart interpretation; regime/strategy fit; market-conditioned trade plan; historical postmortem; correlation-aware exposure check.

## 4. Instrument universe and scope

**Initial:** XAUUSD (gold, not itself a currency pair), EURUSD, GBPUSD, USDJPY, with one symbol deployed to demo first. **Future:** AUDUSD, NZDUSD, USDCAD, USDCHF, crosses and selected exchange-traded FX products subject to licensing and regulation. Broker suffixes such as XAUUSDm must be discovered from terminal symbol data, never assumed. Trading day/week and sessions are calculated from broker/server time with explicit DST conversion.

## 5. Core workflows

### A. Daily pre-session analysis
1. Confirm infrastructure, broker, UTC clock, feed freshness and symbol metadata.
2. Fetch the official economic calendar and event schedule, highlighting potential release surprises, central-bank events and market closures.
3. Update point-in-time macro factors, policy expectations and currency differentials.
4. Update multi-timeframe structure, regime, prior session/day/week levels, volatility and tradable sessions.
5. Map upcoming event risk and plausible technical scenarios with levels, triggers and invalidation.
6. Publish a dated **market briefing** with confidence limitations and sources.

### B. Hypothesis → decision
1. Determine fundamental direction and uncertainty **per base and quote currency**.
2. Analyze cross-asset and speculative positioning as supporting evidence.
3. Assess H4/H1 context, M15 setup and M5 closed-candle trigger (configurable by strategy).
4. Find market structure invalidation and next credible liquidity/structure targets.
5. Calculate spread, margin, minimum stop constraints, risk in account currency, expected costs and net reward.
6. Reject any setup with unsafe exposure, unavailable stop, stale data, event lock, invalid execution environment or insufficient expected net opportunity.
7. Produce **WAIT / BUY / SELL / HOLD / EXIT** plus human-readable rationale and evidence references. BUY/SELL proposals are advisory until the demo execution policy separately authorizes them.

### C. Position management — future demo-only
- Re-evaluate structure, volatility, opposing evidence, unfilled orders, exposure and protective stop state.
- Consider partial exits, break-even, structure/ATR trailing and trend extensions under explicit strategy criteria.
- Never widen a stop to raise accepted initial risk; preserve protective stop when Python or AI services fail.
- Journal actual broker fills, fees, slippage, unrealized excursion and exit reason.

## 6. Functional capability areas

| ID | Domain | Required outcome | Delivery order |
|---|---|---|---|
| F01 | MT5 terminal connectivity | Demo-only metadata, quotes and timestamps | 1 |
| F02 | Historical market data | Rate/tick collection, provenance, gap handling | 1 |
| F03 | Technical structure | BOS, CHoCH/MSS, swing levels, retests on closed bars | 2 |
| F04 | Liquidity & SMC | Equal highs/lows, sweeps, FVG, OB proxies with invalidation | 2 |
| F05 | Regime | Trend, range, high/low volatility and uncertainty | 2 |
| F06 | Volatility & costs | ATR, spread, tick value, swaps, commissions and slippage estimates | 2 |
| F07 | Macro calendar | Forecast/actual/revision-aware event interpretation | 3 |
| F08 | Central bank intelligence | Rates, guidance, speeches, minutes, policy divergence | 3 |
| F09 | News intelligence | Licensed retrieval, de-dup, provenance, time-aware NLP | 4 |
| F10 | Intermarket | DXY, rates, yield differentials, VIX, energy, equities, XAU | 4 |
| F11 | Institutional proxies | CFTC futures positioning, optional futures OI / volume | 4–5 |
| F12 | Currency strength | Relative macro/price strength with regime warnings | 4 |
| F13 | Dynamic planning | Structure invalidation SL and target-based TP, no fixed R:R | 5 |
| F14 | Independent risk guardian | Deterministic veto, position sizing, exposure and kill switches | 5 |
| F15 | Strategy selection | Tradable regime and setup eligibility, fallback WAIT | 5 |
| F16 | Research ML | Regime, setup quality, anomaly benchmarks, calibration | 6 |
| F17 | Multi-agent | Structured debate with citations, disagreement, abstention | 7 |
| F18 | Dashboard | Evidence-linked briefing, event risks, decision trace | 7 |
| F19 | Testing platform | Historical replay, fees, walk-forward, stress, demo | All phases |
| F20 | Governance | Audit, secrets, approvals, licensing and compliance | All phases |

Each capability must have documented definition, data source, failure behavior, owner, acceptance tests and measurable evaluation metric before it is marked complete.

## 7. Market and economic interpretation

Interpretation must be **relative and conditional**. Rising inflation can increase hawkish pricing yet weaken currency if it is below expectations or drives a risk shock. Yield differentials, policy expectations, growth outlook, liquidity demand and already-priced events matter. For XAUUSD explicitly track USD, real US yields, risk appetite, physical demand, ETF flows and geopolitics where licensed/current data exists; do not assert a deterministic inverse relationship.

## 8. Machine-learning and multi-agent design

- Establish deterministic baselines first; measure simple trend and regime rules against learned models.
- Candidate ML: LightGBM/XGBoost for setup scoring; HMM or probabilistic regime estimation; anomaly detection; NLP such as FinBERT for dated news.
- Separate training from inference. Freeze models and feature versions for reproducibility; apply purged/embargoed time-series validation where relevant.
- LLM agents can synthesize and challenge **cited** evidence, but cannot place orders, change risk parameters or fabricate unavailable indicators.
- Candidate agents: macro, central bank, news, technical, institutional-proxy, quantitative, intermarket, regime, strategy critic and risk auditor. The risk auditor is deterministic, not an LLM vote.
- MiroFish-like scenario simulation is a late-stage experimental research tool, not a trading oracle.
- Outputs must include evidence, disagreement, confidence methodology, as-of timestamp, expiry, model version and abstention reason.

## 9. Dynamic risk and execution invariants

The **risk budget is fixed in policy** while SL/TP are adaptive. For research defaults, propose at most 0.5% equity risk per trade, 1.5% aggregate open-risk, 2% internal daily loss lock, with configurable static total drawdown and broker/challenge constraints; these are **proposal defaults, not implemented or universally safe**.

For a BUY, initial SL must be below a defensible setup invalidation point plus liquidity/volatility/spread consideration. For SELL, symmetric above. TP selects next viable levels from opposing liquidity, previous day/week levels and higher-timeframe targets, adjusted for costs and probability of reach. Compute actual net reward/risk; there is no forced 1:2, 1:3 or hardcoded 20-pip stop. Reject setups where structural stop/target makes return potential unacceptable, or broker min stop/volume requirements cannot meet risk limits. Stop distance influences lot size; lot size never dictates an unjustified SL.

Independent risk module must verify demo mode, allowed symbol, price/volume rounding, account leverage/margin, broker freeze/stop levels, spread, quote freshness, pre-trade exposure, correlation concentration, loss locks, transaction idempotency and existing position reconciliation. Emergency flatten/kill switches are future controlled features with failure testing.

## 10. Quality, operational and ethical requirements

- Market timestamps UTC; preserve source timezone and broker server clock; use monotonic sequence IDs for ordered events.
- Source provenance required for every news/macro claim; retain actual/forecast/prior/revised and publication/ingestion times.
- New trades must be blocked by loss of model/backend/network without blocking broker-native SL.
- Structured logs must avoid secrets and account identifiers.
- Metrics: feed freshness, missing-bar rate, news latency, false alert frequency, decision coverage, veto rate, realized slippage, drawdown and net risk-adjusted performance.
- Security: least privilege, no public MT5 bridge endpoints, mTLS/VPN or local-only binding, rotation, authentication, rate limiting, audit logs.
- Explicit human sign-off at every transition; no live execution without separate legal and technical review.
- Validate applicability of RBI/FEMA rules, authorized venues, broker and instrument permissions for the operator's jurisdiction.

## 11. System components

See [Architecture](ARCHITECTURE.md), [Data & Fundamentals](DATA_FUNDAMENTALS_NEWS.md), [Technical & Risk Design](TECHNICAL_STRATEGY_RISK.md), [Engineering and Delivery](ENGINEERING_TESTING_PLAN.md) and [Roadmap](ROADMAP.md).

Planned components: MQL5 EA and risk guardian; local MT5 read-only bridge; FastAPI data and research services; Postgres/TimescaleDB or equivalent time-series storage; optional Redis queues; research models and artifact registry; source-aware document store; dashboard later. The initial foundation does not yet instantiate most of these services.

## 12. Acceptance philosophy

A feature is complete only when code, tests, reproducible evidence, error paths, documentation and CI are satisfied. A paper win rate is not a proof of profitability. Every historical run must record data vintage, feed, symbols, costs, broker environment, model/strategy commit, date range, embargo rules and random seed as applicable.

## 13. Open design decisions

- Exact priority instruments and demo broker symbol contracts.
- Licensed news/futures provider selection, rate limits and historical availability.
- Which economic-calendar functions work reliably in the selected broker/tester version.
- Minimum commercially relevant net opportunity criteria, calibrated only through tests.
- Whether to use local ONNX versus remote server inference for each particular model.
- Risk lock parameters and precise loss reset timezone; approval required.
- UI scope and deployment environment after read-only MVP.
- Geographic regulatory and data license restrictions.

## 14. Definition of the MVP

A credible initial MVP means: a read-only MT5 → validated backend dataset; dated daily research report; measurable closed-bar technical signals; official calendar awareness; adaptive hypothetical entry/SL/TP plan; explicit WAIT; tests proving fail-closed behavior; no automatic execution. Only after that should demo execution be separately proposed.

## 15. Roadmap and release gates

**G0:** documentation and contract reviewed; CI backend tests green.  
**G1:** live demo terminal read-only ingest is reliable and reproducible.  
**G2:** technical baseline passes closed-candle deterministic replay.  
**G3:** fundamental data is point-in-time and sourced.  
**G4:** adaptive planning and guardian pass boundary/fault tests.  
**G5:** walk-forward evaluation survives all-in costs and realistic stress conditions.  
**G6:** supervised demo trading only after explicit new authorization.  
**G7:** ML/multi-agent justified by measurable incremental benefit beyond baselines.

No dates or promised returns are implied by these gates.

## 16. Advanced intelligence enhancements (proposed)

The product's next research differentiators are formally specified in [Advanced Intelligence Features](ADVANCED_INTELLIGENCE_FEATURES.md). They expand the roadmap with versioned requirements and testable acceptance criteria:

| Feature ID | Capability | Value |
|---|---|---|
| INT-01 | Historical Market Memory | Time-correct analog situations with outcomes kept out of historical inputs |
| INT-02 | Economic Expectations Engine | Release surprise, revisions, market pricing and event response |
| INT-03 | Multi-Scenario Simulator | Conditional bullish/bearish/neutral paths and evidence-based abstention |
| INT-04 | Strategy Laboratory | Regime-aware out-of-sample comparison with costs and uncertainty |
| INT-05 | Explainable Decision Reports | Fully traceable rationale, contradictions, adaptive levels and risk vetoes |
| INT-06 | Market Intelligence Dashboard | Source-linked research overview, calendar, scenarios and lab |
| INT-07 | Three-Layer Safety Architecture | Verifiable calculations → advisory AI → independent risk and MT5 |
| INT-08 | Controlled Learning | Versioned journaling and offline retraining after approval |

These features are **planned**, not delivered. In particular, speculative scenarios and institutional footprint proxies must not be shown as actual order flow or calibrated future-event probabilities without measurement. No AI module can bypass deterministic safety or turn on trading. The implementation sequence remains evidence-first: read-only prices → technical/fundamental research → explanation and lab → optional trained models/agents → separately approved demo execution.
