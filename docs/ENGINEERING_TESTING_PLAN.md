# QuantFlow AI — Engineering Architecture, APIs, Testing and Delivery Plan

> Documentation-only technical blueprint. The below services are proposed and are not implied to exist in code today.

## 1. Engineering priorities
1. Reliable, explainable data and hard risk protection over sophisticated model claims.
2. Small independently testable modules over a monolithic Forex AI.
3. Historical replay and point-in-time controls from day one.
4. Demo-only, explicit opt-in gate for future order execution.
5. Measured usefulness: adding an agent, indicator or data source must improve a baseline on unseen data.

## 2. Target deployment topology
```text
Windows MT5 DEMO terminal
  ├── MQL5 chart research EA (read-only at first)
  ├── terminal data / symbol metadata
  └── (future) local demo-risk guardian and order manager
                 |
                 | controlled local IPC / authenticated bridge
                 v
Python bridge (read-only first, no trading permissions)
                 |
           authenticated transport
                 v
FastAPI research services
  ├── market-data normalization and data quality
  ├── macro/calendar/revisions and central-bank research
  ├── news/NLP with citation and license checks
  ├── technical / liquidity / regimes / intermarket
  ├── model inference and optional agent orchestration
  ├── advisory decision journal and explainability
  └── tests / historical replay
                 |
         PostgreSQL + optional TimescaleDB
         optional Redis message bus
         optional model registry / pgvector
```

Never expose an unauthenticated bridge to the public Internet. To avoid interference with existing production workloads, deploy separate Docker services, resource limits, namespaced ports/networks/secrets and backups only in a later approved milestone.

## 3. Proposed repository ownership
- `mt5/Experts/`: chart-facing EA, lifecycle hooks; no Python interpreter embedded.
- `mt5/Include/`: reusable indicator, structure, demo safety and symbol specification utilities.
- `backend/app/api/`: versioned read-only query endpoints and eventually authenticated bridges.
- `backend/app/data/`: collectors, normalization, validation, scheduling.
- `backend/app/fundamental/`: economic events, revisions and currency economics.
- `backend/app/technical/`: closed-candle features and regime identification.
- `backend/app/institutional/`: *proxies*, COT, optionally licensed futures.
- `backend/app/news/`: ingestion, provenance, deduplication, event tagging.
- `backend/app/models/`: inference adapters, feature/version registry.
- `backend/app/agents/`: optional structured multi-agent research.
- `backend/app/risk/`: simulation and independent policy evaluation, **not a substitute for MT5 broker-side guard**.
- `backend/tests/`, `mt5/Tests/`: repeatable quality gates.
- `docs/`: specifications, decisions, API contracts, runbooks, threat model.
- `datasets/` excluded from Git for licensed/private data; publish schemas and samples with permission.

Directories beyond existing Phase 0 files are a plan, not a commitment that they are present.

## 4. APIs and event contracts (proposal)

### GET /health
Returns status and execution state; no account secrets.

### GET /api/v1/market/snapshot?symbol=...
Proposed response:
```json
{
  "symbol": "XAUUSD",
  "as_of_utc": "2026-11-28T10:00:00Z",
  "feed_source": "mt5-demo",
  "broker_symbol": "XAUUSD",
  "bid": 2500.0,
  "ask": 2500.2,
  "spread_points": 20,
  "is_fresh": true
}
```
**All values above are examples, not actual market quotes.**

### GET /api/v1/calendar?currency=USD&as_of=...
Returns point-in-time events with exact release, publisher and vintage metadata. Any privileged query must authenticate.

### POST /api/v1/research/evaluate
Accepts immutable snapshot ID and permitted model version, not an arbitrary untrusted instruction to trade. Returns:
```json
{
  "decision_id": "example-not-real",
  "symbol": "XAUUSD",
  "as_of_utc": "2026-11-28T10:00:00Z",
  "expires_at_utc": "2026-11-28T10:00:30Z",
  "decision": "WAIT",
  "market_regime": "UNKNOWN",
  "fundamental_bias": "UNCERTAIN",
  "technical_bias": "UNCERTAIN",
  "news_risk": "UNKNOWN",
  "entry_price": null,
  "stop_loss": null,
  "take_profit": null,
  "execution_allowed": false,
  "risk_approved": false,
  "evidence": [],
  "reasons": ["Example only: no live validated feed"]
}
```
**This proposed future schema is not the current Phase 0 endpoint contract.** Phase 0 currently exposes `/api/v1/decision/example` which always returns WAIT.

### Data quality fields
All downstream records need `schema_version`, `source`, `event_time_utc`, `ingested_at_utc`, `quality_flags`, and immutable `content_hash` where feasible. Decision objects must reference snapshot IDs, evidence IDs, model versions and policy versions.

## 5. Database model (proposed)
| Table | Purpose | Index/retention consideration |
|---|---|---|
| instruments | Broker symbol mapping, contract specs | unique broker+symbol+valid interval |
| market_ticks | Bid/ask/time/quality | symbol+UTC time partitions, retention |
| market_bars | OHLC/volumes/closed flag | symbol+timeframe+open UTC |
| economic_events | Canonical indicator identity | event id+currency |
| economic_vintages | forecast/actual/revised over time | event id+available_from UTC |
| central_bank_documents | Dated statements, changes, source URL | publisher+publication timestamp |
| news_events | Licensed source abstracts and metadata | hash+publication timestamp |
| technical_features | Versioned feature vectors | snapshot+feature code version |
| hypotheses | Proposed setups, stops and targets | hypothesis id+model/policy version |
| risk_evaluations | Veto results and explicit reasons | hypothesis id+time |
| demo_orders | Future authorized demo orders only | client idempotency key |
| demo_fills | Actual fills and all-in costs | broker deal ID |
| experiments | Dataset vintage, code hash, splits | experiment ID |
| model_registry | Approval status and inference version | model id+version |
| audit_events | Immutable system/decision events | actor+time+action |

Sensitive account references should be pseudonymized, encrypted where needed, tightly access-controlled, and excluded from logs/exports.

## 6. Threat model and operational controls
- Compromised or hallucinating agent: advisory role only, strict schema validation and guardian veto.
- Stale feeds: explicit freshness threshold, fail-closed.
- Spoofed HTTP response / command injection: authentication, allowlist, TLS/secure local IPC, never parse model prose as executable commands.
- Repository secrets: secret scanning, .gitignore, environment-bound credentials, never print keys.
- Duplicate network retries: idempotency and reconciliation before any future demo order.
- Broker disconnect: broker-side protective SL independent of Python; alert/reconciliation.
- Data license breach: source registry, permitted storage/use conditions, deletion requirements.
- Time travel leakage: release-vintage snapshot queries and replay test.
- Market gap: acknowledge fills may exceed initial stop price; enforce account-level caps where broker permits, monitor realized loss.
- Service overload on existing server: resource limits and isolated compose stack.

## 7. Test strategy and gates
### Phase 0
- Python package installs from clean 3.11 environment.
- `pytest` green; decision schema rejects actionable BUY/SELL and `execution_allowed=true`.
- GitHub Actions reports green for current commit.
- MQL5 scaffold compiled manually in MetaEditor and screenshot/log captured before claiming it compiles.

### Phase 1
- Verify terminal is DEMO; reject real accounts.
- Snapshot freshness, bid<=ask, positive ticks, broker symbol metadata, varying timezones, missing weekends, DST.
- Historical candle alignment, duplicate removal, gaps, closed-bar status and correct tick-volume semantics.

### Phase 2
- Golden fixture tests for each BOS/CHoCH/sweep/FVG and market regime.
- No indicators leaking future pivot confirmation.
- Compare on alternate broker feeds and spread regimes.

### Phase 3–4
- Economic release as-of replay and revisions.
- Dated official source citations, correct calendar currency mappings, NLP source grounding.
- Partial/provider outage and disputed sentiment pathways result in uncertainty not false certainty.

### Phase 5
- Structurally valid SL, TP target candidates, correct stop directions and tick precision.
- Account-currency conversion and lot step, margin, worst-case slippage, aggregate exposure.
- Risk lock persists restart; fail closed with network/backend outage; no duplicate action.

### Phase 6–7
- Train/test separation with chronological and purged splits when appropriate.
- Leakage checks, probability calibration, model stability, drift tests, comparison against baselines.
- LLM response cannot authorize execution; prompt injection in news/document context has no effect on policy.

### Phase 8
- Multi-period/backtest with spread, commissions, swaps, slippage and delayed release data.
- Walk-forward, parameter sensitivity, Monte Carlo reorderings with caveats, high-volatility and gap stress.
- Demo forward results with real broker fills, manual sign-off.

## 8. Metrics
System: API latency, ingestion lag, coverage, stale-data fraction, uptime and error budget.
Models: confusion matrix by regime, calibration, precision/recall, abstention and drift.
Research: average adverse/favorable excursion, false setup rate, news event reaction quality.
Trading (future demo): net expectancy after costs, drawdown, tail risk, win/loss distribution, exposure, slippage, breach count. Report uncertainty and sample sizes.

## 9. Delivery gates and PR standards
Each PR must include scope, changed files, constraints, implementation notes, testing evidence, known limitations, risk evaluation, and rollout/rollback plan. PRs should be narrowly scoped: documentation; market data; technical engine; fundamentals; strategies; risk; AI. Merge only on explicit approval. Keep `main` stable, protect branches and require automated CI.

## 10. Execution milestones
1. **Documentation (current):** vision, requirements, technical rules, data rights, architecture and acceptance criteria.
2. **Read-only data MVP:** MT5 demo terminal to Python reliable market snapshots.
3. **Reproducible technical research:** deterministic closed-bar features with fixtures.
4. **Point-in-time fundamentals:** event feed and official source-based briefing.
5. **Advisory trade planner:** adaptive proposed SL/TP, actual risk calculation and vetoes; no execution.
6. **Optional controlled demo execution:** separate approval, explicit environment isolation, terminal and broker protections.
7. **Optional ML & agent research:** only once baseline comparisons show improvement.

## 11. Research/model lifecycle
Collect → check quality → freeze timestamped dataset → train baseline → tune on validation → assess untouched test → transaction-cost and robustness tests → review/approve → version → shadow-run on demo → monitor drift → retrain with new offline approval. Never automatically update live policy or remove safety limits.

## 12. Engineering definition of done
- Source and dependency inventories exist.
- User-visible claims correspond to actual implemented modules.
- Tests pass; known blind spots documented.
- Security/compliance concerns reviewed.
- Observability and rollback are defined.
- No unexplained performance claims or direct institutional-order assertions.

## 13. Extended architecture for advanced intelligence features

The new [Advanced Intelligence Features](ADVANCED_INTELLIGENCE_FEATURES.md) specification adds explicit subsystem boundaries:

- `market_memory`: point-in-time comparable episodes, similarity retrieval, outcome labels separate from input states.
- `economic_expectations`: release-vintage storage, forecast surprise, policy-path context, observed post-event reaction.
- `scenarios`: evidence-bounded bullish, bearish and neutral conditional pathways; never broker controls.
- `strategy_lab`: chronological test datasets, fee models, market regime splits, reproducible experiment registry.
- `decision_explanations`: evidence IDs, observed/derived/inferred/unknown classifications, source timing and guardian vetoes.
- `dashboard`: Next.js read-only research UI with stale/delayed/simulated labels; secured API and no order bypass.
- `model_governance`: approved versions, offline retraining, drift monitoring and rollback capability.

**Architecture invariant:** verifiable inputs/calculations → advisory quantitative/AI interpretation → independent deterministic risk checks and future demo-only MT5 execution. The first two layers cannot grant themselves execution permissions. Database tables and API payloads must carry as-of UTC, source/vintage IDs and policy/model versions. Implementation shall be added incrementally in separate PRs, with tests and proof of actual behavior rather than presumed functionality.
