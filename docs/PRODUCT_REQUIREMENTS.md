# QuantFlow AI — Detailed Product Requirements and Acceptance Criteria

> This is the authoritative planning checklist. **Planned** does not mean **implemented**.

## 1. Product principles
1. Explain the market before issuing a trade hypothesis.
2. Technical + fundamental + event intelligence, with explicit conflict and uncertainty.
3. Market-condition-based initial SL/TP; actual R:R emerges from structure and target, never artificially set.
4. The account risk budget and broker safety constraints are strict even if SL/TP move with market evidence.
5. A non-trade is acceptable and often preferable.
6. Deterministic controls own execution; AI owns research recommendations only.
7. Only historically available information may influence a backtest decision.
8. Instruments, data rights and trading legality must be checked per jurisdiction.

## 2. User-visible features
| ID | Feature | Required behavior | MVP? |
|---|---|---|---|
| UX01 | Market overview | Instrument, sessions, freshness, macro and technical bias with caveats | Yes |
| UX02 | Daily briefing | Dated, evidence-linked macro, key events, scenarios and risk windows | Yes |
| UX03 | Symbol drilldown | Multi-timeframe structure, zones and invalidation points | Yes |
| UX04 | Economic calendar | Event time UTC/local, impact, values, revisions and affected FX | Yes |
| UX05 | News | Source, publication time, linked event and uncertainty | Later |
| UX06 | Currency ranking | Relative currency strength with explanatory factors | Later |
| UX07 | Intermarket map | Rolling correlations, regime warning, dated market data | Later |
| UX08 | Institutional positioning | Clearly labeled COT/futures or price-derived proxy | Later |
| UX09 | Proposed trade plan | Trigger, invalidation SL, liquidity TP, costs, size, actual RR | Yes |
| UX10 | WAIT report | Explicit veto reasons, missing data and next validation trigger | Yes |
| UX11 | Journal | Decision + evidence + simulated/demonstrated outcome | Yes |
| UX12 | Experiment registry | Dataset/model/strategy versions, metrics and replay | Later |
| UX13 | Multi-agent research | Summaries and dissent linked to genuine input sources | Later |
| UX14 | Permission controls | Research/demo/live gates with conservative defaults | Yes |

## 3. Nonfunctional requirements
- **Correctness:** quote/volume/contract precision from broker symbol info, not hardcoded pip assumptions.
- **Availability:** research feeds can degrade gracefully; unsafe order actions cannot.
- **Reproducibility:** immutable snapshots and as-of data retrieval.
- **Explainability:** evidence ID, source and temporal context for each hypothesis.
- **Performance:** define and measure source-specific update delays before setting service-level targets.
- **Security:** no credentials in repo, least privilege, isolated endpoints, audit trail.
- **Maintainability:** typed interfaces, fixture tests, small packages and dependency review.
- **Compliance:** data licensing and exchange/broker legality review before deployment.

## 4. Explicit exclusions
- Guarantee of profit or deterministic AI prediction.
- Access to private interbank order books.
- Automatically increasing risk after losses.
- A fixed minimum/maximum reward multiple hardwired into the risk engine.
- Production execution from unverified LLM text.
- Using post-event actual values in pre-event historical signals.
- MiroFish swarm results as standalone order triggers.

## 5. Acceptance examples

**Scenario A — rate announcement:** If an official high-impact event is imminent and no approved strategy demonstrates safe handling, proposal is WAIT with event name and timing.

**Scenario B — conflicting biases:** Bullish technical evidence but bearish policy divergence causes a documented conflict; do not manufacture a unified bullish probability.

**Scenario C — invalid SL:** No trustworthy structural invalidation point or broker constraint disallows it → reject; do not replace with an arbitrary fixed 30-pip stop.

**Scenario D — distant stop:** If volatility increases structural stop distance, proposed position size decreases so capital at risk remains within budget; if broker min lot exceeds budget → WAIT.

**Scenario E — attractive target but poor liquidity:** Do not infer executable liquidity at a price from chart labels alone; show a hypothesis and cost uncertainty.

**Scenario F — stale economic release:** If only revised CPI appears in historical dataset, block backtest feature or retrieve correct prior vintage.

**Scenario G — agent disagreement:** News and technical agents conflict; Chief Research reports disagreement and the deterministic guardian remains able to veto.

**Scenario H — infrastructure outage:** Python unavailable → no new proposals or orders; broker-side existing SL must remain unaffected.

**Scenario I — absent financial news license:** Source not used until terms, API access and retention permissions verified.

**Scenario J — no demonstrated model improvement:** Keep deterministic baseline; do not deploy additional agents for appearance alone.

## 6. Release criteria
- Documentation approved.
- Python and MQL5 compilation/testing evidence separately captured.
- Each data provider documented with freshness, license, ingestion rules and backfill limits.
- Full reproducible set of regression tests for hard risk constraints.
- Offline and chronological evaluation reported honestly with trading costs.
- Demo run and operator sign-off for any future execution feature.

## 7. Approval/change control
Requirement changes must be documented with rationale, effect on existing contracts, compatibility risks and tests. Any widening of risk caps or change from demo-only is a separate high-risk request requiring deliberate approval and regulatory review.

## 8. Additional research and product requirements

The following requirements extend UX01–UX14; full behavior, data contracts, failure modes and acceptance details are in [Advanced Intelligence Features](ADVANCED_INTELLIGENCE_FEATURES.md).

| ID | User-facing requirement | Acceptance summary | Planned priority |
|---|---|---|---|
| UX15 | Historical Market Memory | Show dated similar situations, sample size and differences; never retrieve future records during replay | P1 |
| UX16 | Economic Expectations | Forecast/actual/revisions and surprise analysis, unknown on missing forecasts | P1 |
| UX17 | Bullish/Bearish/Neutral Scenarios | Conditional triggers/invalidation, contradictory evidence and no fabricated probabilities | P2 |
| UX18 | Strategy Laboratory | Reproducible cost-aware regime backtest with untouched test period | P1 |
| UX19 | Explainable Decision Report | Observed/derived/inferred fields, source refs, rationale, dynamic SL/TP and veto | P1 |
| UX20 | Market Intelligence Dashboard | Read-only overview, economic calendar, news, structure, risk and replay freshness | P2 |
| UX21 | Layer Separation & Fail-Closed Risk | AI research never approves or directly sends broker orders | P0 |
| UX22 | Controlled Learning | Journal and versioned offline retraining with human approval; no online risk escalation | P2 |

**Cross-cutting acceptance:** each feature must expose stale/unknown states, publication and as-of UTC times, evidence provenance and reproducible audit IDs. No feature is complete until its tests and deployment evidence exist; documentation is not implementation.
