# QuantFlow AI — Advanced Intelligence Features and Product Improvements

> **Status:** Proposed design requirements; none of these new capabilities is implemented by this documentation PR. All AI/ML outputs are advisory, demo-only, and subject to independent deterministic safety controls.  
> **Scope:** These improvements expand the product beyond an indicator-based MT5 EA into an auditable Forex research platform.

## 1. Feature index and priority

| ID | Capability | Purpose | Priority / suggested phase |
|---|---|---|---|
| INT-01 | Historical Market Memory | Retrieve time-correct analog market situations and outcomes | P1 / after reliable data history |
| INT-02 | Economic Expectations & Surprise Engine | Compare forecast, actual, revisions, market-implied expectations and reactions | P1 / fundamentals |
| INT-03 | Multi-Scenario Market Simulator | Build bullish, bearish and neutral conditional pathways, MiroFish-inspired | P2 / after research baselines |
| INT-04 | Strategy Laboratory | Test regime-specific strategies under realistic costs and leakage controls | P1 / with technical research |
| INT-05 | Explainable AI Decision Reports | Audit what evidence supported/contradicted a proposal and why it was rejected | P1 / from first analysis MVP |
| INT-06 | Market Intelligence Dashboard | Surface multi-source analysis, event alerts and risk vetoes in one UI | P2 / after stable research API |
| INT-07 | Three-Layer Research & Safety Architecture | Separate verified calculations, ML interpretation and independent risk controls | P0 / architectural requirement |
| INT-08 | Decision Feedback & Controlled Model Improvement | Journal realized outcomes and retrain offline only after evaluation | P2 / after replay tests |

**Priority definitions:** P0 = foundational architecture; P1 = essential differentiated research; P2 = advanced research experience. No feature implies broker execution authorization.

## 2. INT-01 — Historical Market Memory

### Purpose
Research historically similar **situations** rather than pretend that the market must repeat itself. Compare prior economic surprises, central-bank shifts, time-of-day, liquidity regimes, trend/volatility and technical context using only information available at that historical decision time.

### Data schema
- `market_state_id`, `symbol`, `broker_feed`, `timestamp_utc`, `session`, `regime`, `feature_version`.
- `macro_vintage_ids`, `event_ids`, `technical_feature_ids`, `instrument_spec_version`.
- Future outcomes stored **separately** from input states: net return, MFE, MAE, duration, costs, simulated/actual source, and censored cases.
- `source_refs`, `data_quality_flags`, `model_version`, `selection_method`.

### Retrieval
1. Validate symbol, date/time and input completeness; refuse analogy if critical factors are missing.
2. Retrieve comparisons from a **time-filtered** feature store; use transparent numerical distance or approved embedding retrieval with a known cutoff.
3. Filter by regime, volatility and data confidence. Show analog sample count, observed dispersion and differences from present context.
4. Do not give future outcomes of analogous episodes as inputs to a backtest decision. Outcomes may be used only to calculate retrospective, out-of-sample statistics.

### Output
`similar_cases[]` with timestamps, matched factors, unmatched factors, source references, forward-outcome distribution, caveats and confidence in **similarity**, not automatic win probability.

### Acceptance
- Historical replay at time T retrieves no records or news published after T.
- Dissimilar regimes or too few analogs produce `INSUFFICIENT_EVIDENCE`.
- Revisions and broker timezone conversions preserve as-of behavior.
- Display sample sizes and uncertainty; do not claim that analog performance guarantees current returns.

## 3. INT-02 — Economic Expectations Engine

### Purpose
Evaluate what matters to markets: **actual versus expected** releases, their corrections, changes in central-bank expectations and whether market prices already reflect the information.

### Inputs
`indicator`, `region`, `currency`, `published_at`, `scheduled_at`, `forecast`, `actual`, `previous`, `revised_previous`, `units`, `release_vintage`, `provider`, `source_url`.
Optional *licensed/observed* market expectations: short-term rate futures, yields, forward curves, related positioning and consensus forecasts. Never invent price-in estimates when unavailable.

### Method
1. Verify official event data against provider reporting and arrival times.
2. Normalize units/direction (e.g. CPI vs unemployment).
3. Calculate raw surprise `actual - forecast`; standardized surprise only if sufficient historical forecast-error distribution.
4. Distinguish headline surprise, revision surprise and policy guidance surprise.
5. Observe related market response across documented post-release windows *after* release; do not use reaction as an input to pre-release prediction.
6. Compare monetary-policy implications between base and quote currencies; highlight multi-causal/ambiguous implications and risk-off shocks.

### Outputs
`event_impact`, `surprise`, `surprise_z_or_null`, `policy_path_shift_or_unknown`, `priced_in_evidence`, `post_release_market_reaction`, `uncertainty`, `do_not_trade_event_window` (policy-driven).

### Example (hypothetical; not live data)
US CPI previous 3.0%, forecast 2.8%, actual 2.6%; deviation = -0.2 percentage points. This could increase dovish policy expectations, but does **not** mechanically mean USD down or gold up. Check revisions, component composition, yields, market positioning and timing.

### Acceptance
- Unknown forecast → no numeric surprise.
- Revised values cannot appear before revision publication timestamp.
- Different statistical units cannot be subtracted without normalization.
- Incorrect/late release or corrupted data → explicit UNKNOWN and risk warning.
- Narrative must cite primary data and separate observations from causal conjecture.

## 4. INT-03 — Scenario Simulator (MiroFish-inspired)

### Purpose
Create competing **conditional** scenarios rather than a single unconditional directional forecast. The tool supports human research and optional multi-agent analysis, **not** order execution.

### Scenario contract
- Bullish path: triggers, validating evidence, key levels, invalidation, event dependencies.
- Bearish path: triggers, validating evidence, key levels, invalidation, event dependencies.
- Neutral/abstain path: uncertainty, conflicting factors, range conditions, data limitations.
- Each scenario logs as-of state, source links, horizon, assumptions, structural levels, conflicts and expiry.

### Method
1. Deterministic research service constructs dated market snapshot.
2. Optional agents propose different plausible narratives constrained to available evidence.
3. Adversarial critic checks unsupported claims, hidden assumptions and contradictory timing.
4. Simulated outcome tree uses explicit, testable transition rules; never label fabricated market paths as observed forecasts.
5. Decision coordinator publishes alternatives, **without assigning fake probabilities**. Probabilities may be added only after out-of-sample calibration.

### Acceptance
- Reports all three scenarios or explains when one is impossible to characterize.
- Disagreement remains visible; majority voting cannot override data or risk vetoes.
- News prompt injection never changes permissions or executes actions.
- Scenario engine provides `WAIT` when evidence is weak or event risk dominates.
- No route from simulation engine to broker order API.

## 5. INT-04 — Strategy Laboratory

### Purpose
Quantify strategy suitability by **market regime**, broker conditions, instrument, session and all-in costs, instead of selecting the most recently profitable strategy.

### Core strategies
Liquidity sweep reversal; BOS + order-block retest; breakout/retest; trend continuation; range mean reversion; later policy-divergence swing. Each strategy has explicit trigger, stop invalidation, target mapping, expected costs, expiry and known failure modes.

### Experiment configuration
- Symbol/broker, UTC interval, OHLC/ticks available, bar-close semantics, data vintage, strategy code SHA, parameter set, portfolio/risk version.
- Spread/commission/swap/slippage and execution model; gap sensitivity; survivorship/lookahead safeguards.
- Chronological train/validation/untouched test, walk-forward folds and optional embargo for overlapping labels.
- Baseline strategies, sampling uncertainty and pre-registered selection objective.

### Evaluation
Regime-specific trade count, net expectancy, drawdown, tail loss, R-multiple distribution, cost sensitivity, confidence intervals, slippage, MFE/MAE, out-of-sample robustness, trade rejection fraction and latency.

### Acceptance
- Repeatable run with fixed data and configuration yields same results.
- An apparently good strategy failing robust unseen tests is **not** promoted.
- Using the best historical strategy after seeing the test set is labeled leakage.
- Missing realistic cost feed invalidates any execution-grade performance claim.
- Strategy switch and ensemble must be compared against fixed strategy baseline including switch costs.

## 6. INT-05 — Explainable Decision Report

### Purpose
Every hypothesis and abstention produces a versioned, audit-ready explanation of **why**, **why now**, **what could go wrong**, and **why this particular SL/TP/risk level**.

### Required report fields
- ID, symbol, timeframe, signal as-of UTC, expiration UTC, policy/model versions.
- Current source freshness and quality; market regime and upcoming news lock.
- Fundamental: supporting and opposing facts with citations and publication times.
- Technical: closed-bar structures, liquidity zones, setup trigger, invalidation.
- Institutional: only data-supported proxies; COT data shown as delayed.
- Intermarket context and known changing correlations.
- Proposed strategy and alternative rejected strategies with reasons.
- SL: invalidation anchor, buffer calculation, broker stop restrictions.
- TP: ranked actual target candidates, costs, resulting actual R:R **without force-fitting**.
- Lot size: expected equity risk and aggregate portfolio risk; calculations from symbol metadata.
- Independent guardian veto, warning codes, missing evidence, action `WAIT/BUY/SELL/HOLD/EXIT`.
- Distinguish `OBSERVED`, `DERIVED`, `MODEL_INFERRED` and `UNKNOWN` assertions.

### Acceptance
- Every number is traceable to immutable snapshot and calculation version.
- A WAIT report has specific conditions for reconsideration, not generic optimism.
- AI cannot invent unobserved trades, macro events or institutional executions.
- Stop reasoning always maps to market invalidation and risk parameters.
- Reports are reproducible from frozen inputs.

## 7. INT-06 — Market Intelligence Dashboard

### Purpose
Next.js-based **research interface**; not a replacement for MT5 and no direct browser-to-broker trading authority.

### Proposed pages and panels
1. Overview: global instruments, market state, freshness indicators, session clock, data quality.
2. Currency intelligence: relative fundamentals, policy spreads, strength ranking and confidence limitations.
3. Macro calendar: expected/actual/revisions, affected currencies, official source links, event risk.
4. News intelligence: licensed headlines, deduplication, impact and AI source-grounded summaries.
5. Technical research: multi-timeframe structure, regime, liquidity zones and historical observations.
6. Institutional proxy research: COT, futures data when licensed, delayed/proxy source labels.
7. Scenarios: bullish/bearish/neutral trees with trigger, invalidation, contradictions and abstain conditions.
8. Strategy lab: experiment definitions, out-of-sample statistics, cost stress, model registry.
9. Decision report: explainable evidence, rejected candidates, guardian veto and dynamic risk plan.
10. Journal: hypothetical and later demo outcomes, MAE/MFE, fees, replay and annotations.
11. Operations: feed health, stale-data alerts, connectors, secrets status, demo-only execution flags.
12. Admin: access roles, approval audit, system isolation and data-retention policy.

### UX requirements
- Accessible, mobile-responsive interface; clear UTC and local timezone context.
- Clearly distinguish `LIVE VERIFIED`, `DELAYED`, `SIMULATED` and `UNAVAILABLE`; no deceptive real-time claims.
- Evidence links and exact event times; keyboard-accessible controls.
- No trading buttons until independently approved, and never a shortcut around guardian checks.

### Acceptance
- Snapshot timestamps match API evidence; disconnected feed shows stale state immediately.
- Browser cannot set execution policy or bypass guardian through request tampering.
- Charts exclude future candles in historical replay mode.
- Screen consistently distinguishes simulated examples from actual results.

## 8. INT-07 — Verified Data, ML Interpretation and Risk Layers

```text
Layer 1: VERIFIABLE DATA AND CALCULATIONS
Broker ticks/bars, dated economic releases, macro surprises,
closed-bar technical structure, volatility, costs and provenance
                       |
                       v
Layer 2: ADVISORY QUANTITATIVE AND AI RESEARCH
Regime and setup models, event NLP, analogous histories,
scenario deliberation, explainability, optional multiple agents
                       |
                       v
Layer 3: DETERMINISTIC INDEPENDENT SAFETY & MT5
Risk checks, hard limits, symbol rules, protected stops,
stale-signal rejection, audit and future demo-only execution
```

**Strict boundary:** Layer 2 cannot approve execution, widen stops to increase risk, override drawdown caps or change account mode. Layer 3 must be testable without any LLM or external research backend. These controls are design targets for later implementation, not currently active execution features.

## 9. INT-08 — Controlled Learning and Monitoring

Keep an immutable observation/decision/trade journal with source snapshots. Assess recent outcomes and feature drift **offline**. A new model is trained against point-in-time datasets, calibrated on validation and evaluated on untouched historical periods, transaction costs and stress tests. Deploy only after signed review, version pinning and measured incremental improvement. No automatic mutation of live rules, risk caps, stop levels or trading permissions based on losses.

## 10. Recommended product delivery sequence

1. Foundation: data lineage, fail-closed decisions, independent risk architecture (P0).
2. MT5 read-only market dataset and deterministic closed-bar technical research (P1).
3. Point-in-time macro data plus **Economic Expectations Engine** (P1).
4. **Explainable Decision Reports** and a compact read-only research interface (P1).
5. Adaptive SL/TP proposal and no-execution guardian simulation, with Strategy Laboratory replay (P1).
6. **Historical Market Memory** using only point-in-time states (P1).
7. Expanded **Market Intelligence Dashboard**, scenario evaluation and licensed news (P2).
8. ML/NLP baselines, optional agents and MiroFish-inspired Scenario Simulator only if verifiable incremental benefit (P2).
9. Walk-forward, transaction-cost, stress and demo-only forward tests (all phases).

The order of research improvements may be refined after feasibility tests; demo execution is a **separate future approval gate**.

## 11. Feature interactions and conflict resolution

Example: A US CPI downside surprise may support dovish policy expectations while M15 price structure is bearish. The coordinator must document both, evaluate actual Treasury/dollar reaction and event risk, and may output WAIT. A bullish analogy retrieval or majority of agents **never** automatically negates a bearish structural invalidation or hard risk veto.

## 12. Definition of done for these improvements

Each delivered feature must have:
- versioned specification, source rights, data-quality and as-of semantics;
- typed output contract, missing/unknown/failure states, source references;
- deterministic unit and integration tests plus adversarial/edge cases;
- reproducible historical replay without lookahead;
- security review preventing model-to-execution privilege escalation;
- measured usefulness versus relevant baseline, and documented limitations.

> **Note:** This document is a specification only. It does not activate AI models, connect data providers, backtest any strategy or enable automatic trading.
