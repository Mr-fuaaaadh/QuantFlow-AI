# QuantFlow AI — Complete Architecture Blueprint

> **Status (2026-11-28):** Versioned target architecture and implementation map, not proof of end-to-end integration. QuantFlow AI is a **single-user, private, research-first, demo-only** MT5 platform running partly on a Windows MT5 terminal and optionally on an existing Ubuntu GPU server. No execution capability is approved or enabled. Documentation is architecture, not trading advice.

## 1. Design goals and invariants

1. Research is **read-only by default**; AI never has broker credentials or permission to place orders.
2. The deterministic, independently tested **risk guardian** is a future gate, not an AI sub-agent. No order paths presently exist.
3. Market data is **broker-specific**. OTC tick volume, liquidity sweeps and institutional behavior are proxies, not consolidated bank order flow.
4. **UTC-aware timestamps, source/version/availability as-of, and provenance** accompany evidence. No lookahead, retroactive fundamental revisions or uncalibrated claims.
5. Missing/stale/inconsistent input → `WAIT` / `UNKNOWN`; never invent prices or forecasts.
6. Build a **modular Python monolith**, not premature microservices. Personal-use deployment uses isolated Docker Compose and a private dashboard **only after approval**.
7. Existing Ubuntu projects, Docker networks, Apache vhosts, ports, firewall and databases must not be changed without a separate approved deployment plan.
8. Costs, latency and risk are bounded; optional LLM is scheduled/on-demand on RTX 3060 and must not impact existing projects.
9. Development via feature branches and PRs; no assistant auto-merge or auto-deploy.

## 2. End-to-end logical architecture

```mermaid
flowchart TB
    subgraph Windows["Windows / MT5 workstation · implemented exporters"]
        MT5["MT5 DEMO terminal"]
        Export["Read-only Python exporters<br/>quote · closed OHLC bars · tick samples"]
        EA["MQL5 read-only EA scaffold"]
        MT5 --> Export
        MT5 --> EA
    end
    subgraph Transport["Private transport boundary"]
        SSH["Operator-run SCP helper<br/>strict host-key verification"]
        Validate["Pydantic contracts<br/>UTC · OHLC · spread · ordering"]
    end
    subgraph Ubuntu["Ubuntu dedicated server · target / not deployed"]
        subgraph Inputs["Verified data layer"]
            API["FastAPI read-only API"]
            Import["Operator-run history import CLI"]
            DB[("Isolated PostgreSQL<br/>SQLAlchemy schema")]
            Macro["Official macro + calendar<br/>proposed"]
            News["Licensed news + sentiment<br/>proposed"]
        end
        subgraph Research["Advisory research layer · proposed"]
            TA["Technical / regime / liquidity proxies"]
            ML["LightGBM · HMM · XGBoost experiments"]
            LLM["FinBERT / local Qwen<br/>optional on-demand GPU"]
            Memory["Point-in-time replay / memory / RAG"]
            Coordinator["Evidence coordinator + explainable reports"]
        end
        subgraph Safety["Independent policy boundary · proposed"]
            Guardian["Deterministic Risk Guardian"]
            Output["WAIT / research-only trade hypotheses"]
        end
        UI["Private Next.js dashboard · proposed"]
    end
    Export --> SSH --> Validate
    Validate --> Import --> DB
    Validate --> API
    DB -.-> TA
    Macro -.-> TA
    News -.-> LLM
    DB -.-> Memory
    TA -.-> Coordinator
    ML -.-> Coordinator
    LLM -.-> Coordinator
    Memory -.-> Coordinator
    Coordinator -.-> Guardian
    Guardian -.-> Output
    API -.-> UI
    Output -.-> UI
```

**Diagram legend:** Solid arrows show implemented code paths or manual steps (NOT verified live interoperability). Dashed arrows show intended future interfaces. The present private transfer is manual, not an authenticated always-on event service. No order arrow is shown because **order execution is disabled**.

## 3. Trust zones and threat model

| Zone | Runs where | Data / authority | Mandatory boundary |
|---|---|---|---|
| Broker terminal | Windows MT5 demo | Raw broker quotes, symbol specs, future broker-side protections | Demo account assertion and local broker access only |
| Collector | Windows Python | Read-only exported JSON; no credentials in artifacts | Strict batch bounds and no `order_send` |
| Transfer | Windows → Ubuntu over SSH | Operator-selected file; known-host pinning | Restricted user, private destination; manual verification |
| Validation | Ubuntu Python | Pydantic quote/bar/tick contracts | Reject invalid timestamp, payload, quote, source, schema |
| Storage | Isolated PostgreSQL / local SQLite | Broker-specific historical observations | Private credentials, separate DB, idempotent imports |
| Research (future) | Ubuntu CPU/GPU | Derived non-executable evidence | No broker privileges or write access to terminal |
| Risk (future) | Independent deterministic module | Safety veto, position-sizing evidence | Independent from any LLM and fail closed |
| Dashboard (future) | VPN-only Next.js | Private analytical views | Authentication, rate limits, TLS / no public trading controls |

Never trust `source: mt5-demo` in a JSON file as cryptographic evidence. An attacker could forge it. The local collector checks the demo account; transport, authenticity, signing and replay protection are future engineering requirements.

## 4. Implemented code map (verified from repository, not live terminal)

| Module/file | Current behavior | NOT currently implemented |
|---|---|---|
| `backend/app/main.py` | `GET /health`, `GET /api/v1/decision/example` (WAIT), `GET /api/v1/market/snapshot` | Authenticated historical query service, broker order API |
| `backend/app/schemas.py` | Reject BUY/SELL or `execution_allowed=true` | Any executable decision format |
| `backend/app/market_data.py` | Strict current quote schema, local JSONL latest-snapshot read, 30s expiry | Network streaming/multi-symbol index |
| `mt5/tools/export_demo_snapshot.py` | One-shot demo quote export | Continuous streaming / verified live broker test |
| `mt5/tools/export_demo_history.py` | Bounded closed bars and sample ticks | All ticks forever, certified broker history |
| `mt5/tools/sync_history_sftp.py` | Explicit user-initiated SCP with host key checks | Provisioning, scheduling, retries, continuous ingest |
| `backend/app/history_models.py` | Typed historical data, record integrity checks | Session-aware gap analysis, full point-in-time corrections |
| `backend/app/history_store.py` | SQLAlchemy tables, import digest, dedupe on unique keys | Alembic migrations, feed identity, full tick preservation |
| `backend/tools/import_history.py` | Operator-only schema/init & bounded file importer | Automatic scheduler or remote webhook |
| `backend/tests` | Deterministic validation/API/SQLite/mock-terminal tests | Real MT5, PostgreSQL integration, load & security test |
| `mt5/Experts/QuantFlowResearchEA.mq5` | Read-only EA scaffold | Compile evidence, broker execution |
| `docs/*` | Specifications and governance | Implementation evidence for future agents, dashboard, models |

## 5. Data and evidence contracts

### Present local quote path

```mermaid
sequenceDiagram
    participant O as Operator
    participant W as Windows MT5 collector
    participant F as Private file
    participant P as FastAPI
    O->>W: Trigger read-only DEMO snapshot
    W->>F: Append bounded quote JSONL
    O->>F: Transfer privately to Ubuntu (manual)
    P->>F: Read latest record by configured path
    alt valid UTC, expected symbol, age ≤ 30s
        P-->>O: Snapshot JSON (research only)
    else missing / stale / malformed
        P-->>O: HTTP 503
    end
```

Quote example keys: `schema_version`, `source`, `symbol`, `broker_symbol`, `observed_at_utc`, `collected_at_utc`, `bid`, `ask`, `digits`, `point`, `spread_points`, `tick_size`, `volume_min/max/step`. All prices and metadata are broker-dependent. `GET /api/v1/market/snapshot` is **currently unauthenticated** and must stay localhost-only.

### Present history path

```mermaid
sequenceDiagram
    participant O as Operator
    participant MT as Windows MT5 DEMO
    participant SCP as Strict SSH transfer
    participant I as Import CLI
    participant D as Isolated SQL DB
    O->>MT: Export closed OHLC or bounded ticks
    MT-->>O: Validated-format JSON batch
    O->>SCP: Manually upload to private path
    O->>I: Run explicit import
    I->>I: Validate schema, UTC, ordering, bounds
    I->>D: Transaction / dedupe by batch + row key
    D-->>O: Counts / repeat-import result
```

Current unique keys: bars `(symbol, timeframe, time_utc)`; ticks `(symbol, time_msc)`. **Known limitation:** multiple distinct ticks within a millisecond may be collapsed and broker identity is not part of the storage uniqueness key. Do not mix brokers in one database or describe this as lossless tick archiving. SQLAlchemy `create_all` is a first-time isolated-DB helper, **not** a migration system. No historical public HTTP API exists.

### Required next-generation normalized event envelope (future)

```json
{
  "event_id": "provider-and-observation-specific-id",
  "schema_version": "2.0-proposed",
  "source_id": "broker-or-official-provider-id",
  "instrument_id": "provider-specific-symbol-mapping",
  "event_time_utc": "2026-11-28T10:00:00Z",
  "published_at_utc": "2026-11-28T10:00:00Z",
  "ingested_at_utc": "2026-11-28T10:00:01Z",
  "available_as_of_utc": "2026-11-28T10:00:01Z",
  "quality_flags": [],
  "raw_digest": "sha256-reference",
  "payload": {}
}
```

The envelope above is a **design sample**, not an implemented schema. For macro events preserve the forecast, actual, previous, revisions, publishing authority, vintage and licensing rules. Preserve bar close semantics and terminal/broker time conversions. Quality flags must propagate into all downstream derived features.

## 6. Target service boundaries and modules

| Boundary | Proposed responsibilities | Inputs → outputs | Execution privileges |
|---|---|---|---|
| Collectors | Broker demos, official macro calendars, licensed news | Raw, timestamped events → vetted ingest candidates | Read only |
| Data quality | Missing bars, stale feeds, DST, spread, outliers, source checks | Ingest candidates → normalized evidence + flags | None |
| Storage / archive | Time-series, immutable macro vintages, import audit | Normalized evidence → as-of queries and replay | None |
| Technical engine | Trend, ATR, volatility, BOS/CHoCH, OB/FVG, liquidity **proxies** | Closed candles + symbol metadata → observations | None |
| Macro engine | Central banks, differentials, surprise vs expectations | Point-in-time releases → currency factor outlook | None |
| News / financial NLP | News timestamps and licensed text analysis | Dated source → sentiment + uncertainty | None |
| Quant ML | Regime classification and setup scoring, only validated models | As-of features → calibrated research scores | None |
| Agent orchestrator | Bounded explainable aggregation with dissent | Evidence + model views → citations and WAIT | None |
| Strategy laboratory | Leakage-safe backtest, walk-forward, cost stress | Immutable replay → experimental metrics | None |
| Planner | Hypothetical structure/volatility SL, liquidity TP | Setup + tick values + costs → proposed plan | None |
| Risk guardian | Deterministic exposure/loss/expiry and veto | Proposed plan → risk-rejected or separately eligible demo proposal | Future, gated |
| Dashboard | Personal research visibility, quality, audit and experiments | Read-only API → private UI | None |

No module may equate a model-generated confidence score with a probability of profit without calibration. Do not infer real bank trading intent from a broker's OTC order proxy. Strategy claims require out-of-sample, cost-inclusive, regime-aware evidence.

## 7. Personal infrastructure / physical deployment target

```mermaid
flowchart LR
  subgraph PC["Windows PC · broker access"]
    MT["MT5 DEMO"]
    C["Python exporter"]
    MT --> C
  end
  subgraph VPN["Private connectivity"]
    S["SCP + pinned host key<br/>manual now"]
  end
  subgraph HOST["Existing Ubuntu 24.04 / RTX 3060 · future isolated stack"]
    subgraph Q["Dedicated QuantFlow network + volumes"]
      A["FastAPI / worker<br/>CPU & RAM limits"]
      PG[("PostgreSQL dedicated DB")]
      L["Ollama / FinBERT<br/>GPU on demand"]
      N["Next.js read-only dashboard"]
      A --- PG
      A -.-> L
      N -.-> A
    end
    E["Existing unrelated production apps<br/>NO CHANGE"]
  end
  C --> S --> A
```

The diagram is **a plan**. No Compose resources, Windows key material, GPU allocation, DNS, firewall, Virtualmin or web proxies have been created by these PRs. MT5 is primarily a Windows terminal; Ubuntu alone is not an assumed native terminal host. If the Windows PC is off, new MT5 data collection stops. Scheduled collection needs a separate always-on Windows environment and a reviewed design.

### Proposed resource policy

- Separate project directory, Unix service user, Docker Compose project name, PostgreSQL database/user, private Docker network and dedicated volumes.
- Health/readiness endpoints, backups/restores, log rotation, retained raw-data digests, no public backend access until authentication.
- Conservative RAM/CPU quotas because the existing server runs other services; GPU access limited to one optional local inference workload and measured before enabling.
- Prefer queue-free operator-run collection initially, optional Redis and TimescaleDB only if profiling justifies them.
- Never promise `₹0` operating cost: existing server/electricity and licensed data are still real costs.

## 8. Data-model evolution

**Present:** `mt5_history_imports`, `mt5_history_bars`, `mt5_history_ticks` created explicitly using SQLAlchemy. Future migration and normalization work should add:

- `data_sources`, `broker_accounts_redacted`, `instrument_specs_vintages`, `market_sessions`, `raw_imports`, `data_quality_events`.
- `macro_events`, `macro_release_vintages`, `news_metadata` and licensed source references.
- `feature_snapshots`, `strategy_experiments`, `backtest_runs`, `model_registry`, `decision_reports`, `risk_vetoes`.
- `audit_events`, `config_versions`, `model_promotions`, with explicit per-entity retention and ownership.

No secrets or actual broker account IDs in source control. Money/price arithmetic for position sizing must use broker tick-value semantics and precise decimal/tick arithmetic, not naive floating point lot math.

## 9. Decision architecture and failure modes (future)

```mermaid
flowchart TD
  Start["New decision window"] --> Health{"Feed fresh & complete?"}
  Health -- No --> WAIT["WAIT / NO TRADE"]
  Health -- Yes --> Proof{"PIT macro + data provenance available?"}
  Proof -- No --> WAIT
  Proof -- Yes --> Facts["Deterministic technical & macro evidence"]
  Facts --> Optional["Optional quant / NLP / agents"]
  Optional --> Plan["Hypothetical SL/TP and lot sizing"]
  Plan --> Risk{"Independent risk veto passed?"}
  Risk -- No --> WAIT
  Risk -- Yes --> Output["Research proposal only; execution OFF"]
```

Even an apparently favorable output is **not permission to place an order**. Any future demo execution layer must be a separate project phase with explicit authorization, broker-side stop enforcement, idempotency, emergency stop and reconciliation. No future live-money integration is implied.

Failure cases: market holidays, wrong symbol suffix, price gaps, feed outliers, stale/future timestamps, unverified macro forecast, conflicting sources, model drift, GPU unavailable, SSH MITM warning, duplicate imports, DB disk full, account accidentally live. Safest default: no new trading decisions; retain auditable reason and recover manually.

## 10. Quality, performance and test strategy

| Level | Present | Required before next phase |
|---|---|---|
| Contracts | Pydantic validations | Schema compatibility/versioning, property-based fuzz |
| Unit | Pytest invalid cases | DST, session gaps, point-in-time macro, precision |
| DB | SQLite deterministic import tests | PostgreSQL integration and migration rollback |
| MT5 | Mock DEMO client tests | Windows demo terminal test, real symbol suffix/volume |
| Transport | Strict SCP helper | Restricted key, SSH integration, replay/idempotency |
| Research | Not implemented | Lookahead-resistant fixed-seed research baselines |
| Security | No secrets in Git; read-only API | Authentication, private VPN, audit, backup restore |
| Execution | Disabled | Separate explicitly approved demo execution security case |

See [Testing Guide](TESTING_GUIDE.md), [Data Governance](DATA_GOVERNANCE.md), [Model Governance](MODEL_GOVERNANCE.md), and [Deployment Plan](DEPLOYMENT_PLAN.md).

## 11. Milestones and review gates

1. **P0 foundation — repository code merged:** API WAIT contract, documentation, test workflow and read-only MQL5 scaffold. MT5 compile remains unverified.
2. **P1 Increment 1 — repository code merged:** one-shot quote snapshot, validation, local read-only HTTP route. No authenticated real-time bridge.
3. **P1 Increment 2 — repository code merged:** bounded bars/ticks, private transfer helper, schema and database import. No real terminal/Ubuntu end-to-end evidence.
4. **P1 completion — pending:** secure authenticated continuous sync, broker provenance, PIT history, time-series gaps, Alembic migrations, PostgreSQL tests, Windows demo proof.
5. **P2 — pending:** deterministic, replayable technical baselines and quality reports.
6. **P3 — pending:** official macro, point-in-time release vintages, justified licensed news.
7. **P4/P5 — pending:** hypothetical risk planning, deterministic guardian with explicit veto.
8. **P6/P7 — pending:** validated ML/FinBERT/local LLM and optionally multi-agent research.
9. **P8 — pending:** full out-of-sample, walk-forward and demo validation; still no live trading.

## 12. Cross-references

- [Project Master Specification](PROJECT_MASTER_SPECIFICATION.md)
- [Advanced Intelligence Features](ADVANCED_INTELLIGENCE_FEATURES.md)
- [Technical Strategy and Risk](TECHNICAL_STRATEGY_RISK.md)
- [API Contracts](API_CONTRACTS.md)
- [Phase 1 Quote Snapshot](PHASE_1_MARKET_DATA.md)
- [Phase 1 Historical Storage](PHASE_1_HISTORICAL_STORAGE.md)
- [Architecture Decisions](DECISIONS.md)
- [Deployment Plan](DEPLOYMENT_PLAN.md)

Architecture updates require PR review and must keep the distinction between **code present**, **tested with mocks**, **verified with actual MT5**, and **future plans**.
