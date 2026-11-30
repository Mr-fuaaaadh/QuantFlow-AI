<div align="center">

# QuantFlow AI

### Private Forex & Gold Market Intelligence · MetaTrader 5 · Python Research

**Evidence-driven · Research-first · Demo-only · Execution disabled**

[Architecture](docs/ARCHITECTURE_BLUEPRINT.md) · [Getting Started](#getting-started) · [Current Status](#current-implementation-status) · [Roadmap](docs/ROADMAP.md) · [Documentation](docs/DOCUMENTATION_INDEX.md)

</div>

<p align="center">
  <img src="docs/assets/quantflow-trading-ai-hero.svg" alt="QuantFlow AI — stylized Forex and Gold candlestick market research, AI neural network and MT5 demo research branding" width="100%">
</p>

*Original project artwork. Illustrative charts are not live market data, recommendations or verified performance.*




---

> [!IMPORTANT]
> **Current implementation is read-only research infrastructure, not a working AI trading bot.** Phase 0 and two Phase 1 code increments are merged, but end-to-end Windows MT5 → Ubuntu connectivity, the EA compilation, continuous ingestion, trained AI models, dashboard, backtesting results, and broker execution have **not been verified or built**. No live trading. No trading orders. Trading signals default to **WAIT**.

## At a glance

| | |
|---|---|
| **Purpose** | Personal research of FX pairs and XAUUSD (gold) using auditable technical, macro and future optional AI analysis |
| **Market gateway** | MetaTrader 5 **DEMO** terminal on Windows; one-shot read-only collection |
| **Current research backend** | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy |
| **Current storage** | SQLAlchemy bar/tick schema; SQLite local tests, optional PostgreSQL driver |
| **Target personal deployment** | Existing Ubuntu 24.04 + RTX 3060 via isolated Docker Compose (**not deployed**) |
| **Proposed AI** | HMM, LightGBM/XGBoost, FinBERT, small quantized Qwen (no trained/approved models yet) |
| **Access policy** | Private user only; no public exposure of unauthenticated APIs |
| **Execution** | **DISABLED** — no order placement endpoints or approved auto-trading path |

## Why this project?

QuantFlow AI is designed to answer five research questions:

1. **What is happening?** Price structure, volatility, regime, liquidity *proxies* and broker-specific feed quality.
2. **Why might it matter?** Economic releases, policy, yields, expectations and source-dated financial news.
3. **What are the alternative scenarios?** Bullish, bearish, range-bound and explicitly uncertain outcomes.
4. **What would invalidate a hypothesis?** Dynamic structure/volatility-based hypothetical SL and liquidity/structure-based TP, with no forced fixed-pip or fixed R:R rule.
5. **When should it abstain?** Missing or stale data, unsafe exposures, major event uncertainty or contradictory evidence → **WAIT**.

OTC FX does **not** expose a single consolidated institutional order book. Do not interpret broker ticks or volume as verified bank activity. No strategy or profitability claims are made.

## System architecture — visual overview



```mermaid
flowchart TB
    subgraph W["Windows · MT5 demo (data source)"]
      MT5["MT5 terminal / broker-specific symbols"]
      EXP["Read-only Python exporters<br/>snapshot · bars · tick samples"]
      MT5 --> EXP
    end
    subgraph X["Private boundary · currently manual"]
      SCP["SCP helper + pinned host key"]
      VAL["Pydantic UTC / OHLC / spread validation"]
      SCP --> VAL
    end
    subgraph U["Ubuntu 24.04 / RTX 3060 · planned private stack"]
      API["FastAPI · research-only"]
      DB[("PostgreSQL / isolated history")]
      SUB["Technical + macro research"]
      AI["Optional ML / FinBERT / Qwen"]
      GUARD["Independent deterministic risk gate"]
      UI["Private Next.js dashboard"]
      VAL --> API
      VAL --> DB
      DB -.-> SUB
      SUB -.-> AI
      AI -.-> GUARD
      GUARD -.-> UI
      API -.-> UI
    end
    EXP --> SCP
```

**Legend:** Solid connections reflect implemented file/export/import paths or operator actions, *not* proven integrated runtime. Dashed connections are **future planned modules**. The current Windows→Ubuntu connection is not continuous. There is intentionally **no broker order arrow**.

[Complete system blueprint, trust zones, database schema, research flow and diagrams](docs/ARCHITECTURE_BLUEPRINT.md)

## Current implementation status

| Milestone | Repository code | Real environment verification |
|---|---|---|
| **Phase 0** — safe foundation | ✅ FastAPI health + WAIT response, schema and non-trading EA scaffold | EA compilation not confirmed |
| **Phase 1.1** — quote snapshot | ✅ Demo-only one-shot quote exporter, schema, localhost-only snapshot API, 30s expiry | Windows demo → Ubuntu pipeline not verified |
| **Phase 1.2** — history ingest | ✅ Closed OHLC / bounded tick exporter, validation, SQLAlchemy import and SCP helper | Actual terminal, SSH and PostgreSQL integration pending |
| **Phase 1 completion** — trusted continuous collection | ⏳ Planned | Not verified |
| **Phase 2** — deterministic technical engine | ⏳ Planned | Not built |
| **Phase 3** — point-in-time fundamentals/news | ⏳ Planned | Not built |
| **Phase 4–5** — hypothetical SL/TP and risk gate | ⏳ Planned | Not built |
| **Phase 6–7** — optional ML, NLP, agents | ⏳ Planned | Not built |
| **Phase 8** — full strategy/replay/demo validation | ⏳ Planned | Not verified |
| **Live-money execution** | 🚫 Out of scope | Not authorized |

These icons indicate repository status only and are not a guarantee of passing broker tests, production readiness, model accuracy or profitable trades.

## Technology stack

| Layer | In repository now | Proposed as needed |
|---|---|---|
| Market terminal | MT5 DEMO, MQL5 non-trading scaffold, Windows MetaTrader5 Python exporter | Protected demo execution after separate review |
| Core backend | Python 3.11+, FastAPI, Pydantic | SQLAlchemy service/repository abstraction, Alembic |
| Market storage | SQLAlchemy schema, SQLite local tests | Isolated PostgreSQL + proper migrations / optional TimescaleDB |
| Quant research | Validation and sample market-data structures | NumPy, pandas, SciPy, HMM, LightGBM, XGBoost |
| AI intelligence | None trained/approved | FinBERT, Ollama, quantized Qwen, versioned experiments |
| Frontend | None | Next.js, TypeScript, Tailwind CSS, shadcn/ui, Lightweight Charts |
| Security | No trade endpoints; optional strict OpenSSH SCP helper | VPN (e.g. Tailscale), authenticated read-only UI/API |
| Infrastructure | No deployment created | Private Docker Compose stack, resource caps, GPU-on-demand |
| QA | Pytest, GitHub Actions; mock MT5 / SQLite tests | Windows MT5 broker tests, PostgreSQL, replay, stress testing |

**Why a modular monolith?** This is a **single-person** tool. One Python codebase with strict internal domains and optional separate inference/dashboard processes is simpler and cheaper than a distributed microservice cluster. GPU inference should be on-demand so it does not harm other workloads on the same server.

## Repository structure

```text
QuantFlow-AI/
├── README.md                         # Current overview and safe quickstart
├── AGENTS.md                         # Global coding agent / safety rules
├── CONTRIBUTING.md / SECURITY.md     # Engineering + security policy
├── CHANGELOG.md
├── .env.example
├── .github/
│   ├── workflows/                    # Backend CI
│   └── PULL_REQUEST_TEMPLATE.md
├── backend/
│   ├── AGENTS.md
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py                   # /health, /decision/example, /market/snapshot
│   │   ├── schemas.py                # Fail-closed advisory decision contract
│   │   ├── market_data.py            # Latest private quote file validation
│   │   ├── history_models.py         # Historical OHLC / tick Pydantic models
│   │   └── history_store.py          # SQLAlchemy history tables and import
│   ├── tools/
│   │   └── import_history.py         # Explicit operator-only DB importer
│   └── tests/                        # API, schemas, SQL and mock MT5 tests
├── mt5/
│   ├── AGENTS.md
│   ├── Experts/QuantFlowResearchEA.mq5
│   └── tools/
│       ├── export_demo_snapshot.py   # One-shot DEMO quote
│       ├── export_demo_history.py    # Closed bars and bounded ticks
│       └── sync_history_sftp.py      # Operator-only secure copy helper
└── docs/
    ├── DOCUMENTATION_INDEX.md       # All docs navigation
    ├── ARCHITECTURE_BLUEPRINT.md     # Full architecture diagrams and boundaries
    ├── ARCHITECTURE.md               # Architecture entry point
    ├── README_AUDIT.md               # README gap analysis
    ├── PHASE_1_MARKET_DATA.md
    ├── PHASE_1_HISTORICAL_STORAGE.md
    ├── PROJECT_MASTER_SPECIFICATION.md
    ├── PRODUCT_REQUIREMENTS.md
    ├── ADVANCED_INTELLIGENCE_FEATURES.md
    ├── DATA_FUNDAMENTALS_NEWS.md
    ├── TECHNICAL_STRATEGY_RISK.md
    ├── ENGINEERING_TESTING_PLAN.md
    └── ...                           # API, testing, governance, operations, roadmap
```

## Getting started

### 1. Run backend tests — no terminal or broker required

```bash
git clone https://github.com/Mr-fuaaaadh/QuantFlow-AI.git
cd QuantFlow-AI/backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
python -m pytest -q
```

### 2. Run the read-only API locally

```bash
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

| Endpoint | Current result | Safety note |
|---|---|---|
| `GET /health` | status OK, execution disabled | Process health only |
| `GET /api/v1/decision/example` | Always `WAIT`, never approved | Example research contract, not a live signal |
| `GET /api/v1/market/snapshot?symbol=XAUUSD` | Validated local quote if available; otherwise `503` | **Unauthenticated: localhost only** |

Do not expose this API to a public domain or internet network. No user authentication has been implemented.

### 3. Export history from Windows MT5 DEMO (optional, manual)

On Windows with a DEMO terminal and the `MetaTrader5` Python package installed:

```powershell
python -m pip install MetaTrader5
python mt5/tools/export_demo_history.py --symbol XAUUSD --timeframe M5 --count 500 --output C:\quantflow\xau_m5.json
```

The exporter intentionally ignores MT5's currently forming bar. Actual symbol names may include broker suffixes; real terminal integration is **not yet verified**. No order requests are made. See [Historical Data Setup](docs/PHASE_1_HISTORICAL_STORAGE.md).

### 4. Import a previously exported file into a **new isolated local** database (optional)

```bash
cd backend
export QUANTFLOW_HISTORY_DATABASE_URL='sqlite:///./quantflow_dev_history.db'
python tools/import_history.py --init-schema
python tools/import_history.py --file /private/path/to/xau_m5.json
```

Replace the example input with your local private export. This never deploys or changes any existing server database. PostgreSQL and SSH transfer instructions are in [Phase 1 Historical Storage](docs/PHASE_1_HISTORICAL_STORAGE.md). Do **not** use `create_all` to migrate existing databases.

### 5. MT5 read-only EA (optional)

Open `mt5/Experts/QuantFlowResearchEA.mq5` in MetaEditor on Windows and compile it manually. Attach only to a **demo** terminal. Its compilation has not yet been independently verified. The EA does not place orders.

## Planned research decision flow

```mermaid
flowchart LR
  A["Fresh broker & macro evidence"] --> B{"Data quality passed?"}
  B -- No --> W["WAIT"]
  B -- Yes --> C["Closed-bar technical + macro facts"]
  C --> D["Optional statistical / NLP research"]
  D --> E["Explainable hypothesis + opposing evidence"]
  E --> F["Hypothetical dynamic SL / TP"]
  F --> G{"Independent deterministic risk gate"}
  G -- Reject --> W
  G -- Future approved research --> H["Research-only report"]
```

The flow above is a **future design**, not an implemented signal pipeline. Dynamic SL would be derived from technical invalidation, volatility, spread and broker stop constraints; TP from reachable structural/liquidity targets. No fixed-pip or mandated fixed risk/reward policy. Exact lot sizing needs broker tick value, quote currency and account risk data. Independent risk checks would never be delegated to an LLM.

## Research roadmap



```mermaid
flowchart LR
  P0["P0 Foundation<br/>merged"] --> P1["P1 Read-only data<br/>partial code merged"]
  P1 --> P2["P2 Technical baselines"]
  P2 --> P3["P3 Fundamentals"]
  P3 --> P4["P4 Hypothetical planning"]
  P4 --> P5["P5 Risk guardian"]
  P5 --> P6["P6 Validated ML / NLP"]
  P6 --> P7["P7 Optional agents"]
  P7 --> P8["P8 Replay + demo validation"]
```

No calendar date or profit target is guaranteed. Each phase requires evidence, review and separate authorization for any future execution behavior. [Detailed roadmap and acceptance gates](docs/ROADMAP.md).

## Phase 1.4 — Versioned history storage and broker-source audit (code increment)

A new **operator-only** workflow provides an Alembic baseline for **fresh isolated** SQLite/PostgreSQL databases, source-bound ingestion receipts, duplicate-digest handling, and mandatory offline quality preflight. It **does not** migrate existing data, prove broker authenticity, complete continuous synchronization, or enable trades.

Read [Phase 1.4 migration and provenance guide](docs/PHASE_1_MIGRATIONS_PROVENANCE.md) before creating a new database. Do not run migrations against an existing production database or change the Ubuntu host without a separate review.

## Phase 1.5 — Signed manual MT5 history transfer (code increment)

A private **operator-run** Windows-to-Ubuntu transfer flow now includes an HMAC-SHA256 signed manifest, bounded SHA-256 file checks, fail-closed receiver verification, idempotent history import and read-only receipt health reports. No always-on synchronization, broker attestation or live order execution is implemented. See [Phase 1.5 Signed Sync](docs/PHASE_1_SIGNED_SYNC.md).

## Phase 1.6 — Durable private inbox (code increment)

An **operator-invoked** SQLite spool provides atomic local staging, bounded retries, crash-recoverable queue leases, and read-only queue status for signed demo history. This is **not** a scheduled/continuous pipeline, verified remote MT5 connection, or a trading engine. See [Phase 1.6 Durable Inbox](docs/PHASE_1_DURABLE_INBOX.md).

## Phase 1.7 — Queue recovery & PostgreSQL CI (code increment)

The private signed-history inbox now bounds crash-reclaimed lease attempts and closes SQLite connections deterministically. A separate **ephemeral PostgreSQL 16 GitHub Actions job** exercises Alembic, replay-idempotent history imports, and broker-source isolation. This does **not** complete real Windows MT5 → Ubuntu integration or deploy an always-on service. See [Phase 1.7 Inbox Hardening](docs/PHASE_1_INBOX_HARDENING.md).

## Phase 1.8 — Integration readiness (code increment)

A **read-only local preflight** now checks signed demo exports, directory/key permissions, Alembic revision and declared broker-source isolation before manual ingestion. The [Phase 1.8 integration runbook](docs/PHASE_1_INTEGRATION_READINESS.md) documents Windows DEMO → private Ubuntu acceptance, failure triage and controlled rollback. **Not deployed or end-to-end verified; no orders.**

## Phase 1.9 — Operator-run real-environment acceptance probes

Windows **DEMO-only** read-only terminal probe and isolated PostgreSQL **SELECT-only** import receipt audit now supply sanitized acceptance evidence. Synthetic CI cannot substitute for real Windows → Ubuntu connectivity, which is **not yet verified**. See [Phase 1.9 Real Acceptance](docs/PHASE_1_REAL_ACCEPTANCE.md).

## Broker timestamp discrepancy (read-only research)

Observed MetaQuotes-Demo XAUUSD/EURUSD demo ticks appear about two hours ahead of Windows UTC on 2026-11-30. Exporter retains strict UTC by default; optional operator-attested EET/EEST wall-clock hypothesis with per-record private audit is documented at [MT5 timestamp normalization](docs/MT5_DEMO_TIME_NORMALIZATION.md). This discrepancy is **not independently resolved**; no automatic import or trading is authorized.

## Documentation hub

| Start here | Focus |
|---|---|
| **[Architecture Blueprint](docs/ARCHITECTURE_BLUEPRINT.md)** | System diagram, trust zones, data flows, DB roadmap, personal Ubuntu infrastructure, risks and test gates |
| [Project Master Specification](docs/PROJECT_MASTER_SPECIFICATION.md) | Goals, instruments, scenarios, product philosophy |
| [Product Requirements](docs/PRODUCT_REQUIREMENTS.md) | Functional requirements, acceptance and exclusions |
| [Advanced Intelligence Features](docs/ADVANCED_INTELLIGENCE_FEATURES.md) | Market Memory, Expectations, Scenario Lab, explainable AI |
| [Technical Strategy & Risk](docs/TECHNICAL_STRATEGY_RISK.md) | Market structure, liquidity proxies, adaptive hypothetical stops |
| [Data / Fundamentals / News](docs/DATA_FUNDAMENTALS_NEWS.md) | Official releases, point-in-time vintages, data licenses |
| [Phase 1 Quotes](docs/PHASE_1_MARKET_DATA.md) | Demo snapshot collection and validation |
| [Phase 1 History](docs/PHASE_1_HISTORICAL_STORAGE.md) | Demo bars/ticks, SQL, manual SSH |
| [API Contracts](docs/API_CONTRACTS.md) | Actual and proposed endpoints and schemas |
| [Development](docs/DEVELOPMENT_GUIDE.md) · [Testing](docs/TESTING_GUIDE.md) | Contributor environment, tests and evidence |
| [Data Governance](docs/DATA_GOVERNANCE.md) · [Model Governance](docs/MODEL_GOVERNANCE.md) | Provider lineage, ML review and approval |
| [Deployment Plan](docs/DEPLOYMENT_PLAN.md) · [Runbook](docs/RUNBOOK.md) | Future isolated deployment and recovery |
| [README Audit](docs/README_AUDIT.md) · [Full Documentation Index](docs/DOCUMENTATION_INDEX.md) | Review findings and every other guide |

## Development rules

- Feature branch → tests → PR → **human review** → user-controlled merge. Never merge, deploy or modify the existing Ubuntu host without explicit approval.
- No broker credentials/API keys/SSH private keys in Git, screenshots or logs.
- Do not misrepresent mock tests as validated broker connectivity, and do not call planned AI models implemented.
- Missing market data or untrusted event vintages → **WAIT / UNKNOWN**.
- No martingale, grid risk escalation, stop widening, future-data leakage or claims of guaranteed returns.
- For coding agents: [root AGENTS.md](AGENTS.md), [backend instructions](backend/AGENTS.md), [MT5 instructions](mt5/AGENTS.md), [docs instructions](docs/AGENTS.md).
- For policies: [Security](SECURITY.md), [Contributing](CONTRIBUTING.md), [Architecture Decisions](docs/DECISIONS.md).

---

<div align="center">

**Built for private, evidence-based Forex and XAUUSD research.**

**Research only • Demo-only collectors • No automatic orders • No promise of profitability**

[Back to top](#quantflow-ai)

</div>
