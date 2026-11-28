# QuantFlow AI

An evidence-driven, **demo-only** MetaTrader 5 Forex research and adaptive trading intelligence project.

> **Phase 0 status:** Foundation only. No live market data, trained AI, broker execution, compiled EA, or backtest performance has been verified. **Orders are disabled.**

## What we are building
- Technical analysis: price structure, volatility, liquidity and institutional *proxies* (not direct bank-order visibility).
- Fundamental analysis: official economic releases, policy, rates, forecasts, release revisions and currency comparisons.
- Optional future financial news and macro NLP, statistical models and multi-agent research.
- Adaptive protective stop-loss from structure invalidation and volatility, take-profit from market liquidity/structure, and risk-based sizing; **no fixed pip or fixed risk/reward targets**.
- Independent risk controls that reject stale data, missing stops, unsafe exposure, and contradictory signals.
- MetaTrader 5 remains the demo execution and position-protection platform.

## Complete project documentation

Start with the **[Master Project Specification](docs/PROJECT_MASTER_SPECIFICATION.md)** for the complete project vision, goals, modules, trading workflow, AI research, safety constraints and development gates.

| Document | What it covers |
|---|---|
| [Advanced Intelligence Features](docs/ADVANCED_INTELLIGENCE_FEATURES.md) | Historical Market Memory, Economic Expectations, Scenario Simulator, Strategy Laboratory, explainable decisions, AI Dashboard, layered safety, controlled learning |
| [Project Master Specification](docs/PROJECT_MASTER_SPECIFICATION.md) | End-to-end scope, user workflows, all system modules, AI roadmap, trading principles |
| [Product Requirements](docs/PRODUCT_REQUIREMENTS.md) | Detailed user features, nonfunctional requirements, acceptance criteria and exclusions |
| [Data, Fundamentals & News](docs/DATA_FUNDAMENTALS_NEWS.md) | FX fundamentals, central banks, macro releases, news feeds, time-aware data licensing |
| [Technical, Strategy & Risk](docs/TECHNICAL_STRATEGY_RISK.md) | SMC/ICT, liquidity, market structure, dynamic SL/TP, risk guardian, trade lifecycle |
| [Engineering & Testing Plan](docs/ENGINEERING_TESTING_PLAN.md) | Architecture, APIs, DB, security, CI, QA, backtesting and project delivery |
| [Architecture](docs/ARCHITECTURE.md) | Initial system architecture boundaries |
| [Roadmap](docs/ROADMAP.md) | Milestones and exit conditions |

**Documentation expresses proposed behavior; it is not proof of implementation or profitability.**

## Repository
```text
mt5/Experts/QuantFlowResearchEA.mq5     # Read-only EA scaffold, cannot place trades
backend/app/main.py                     # FastAPI read-only health and example decision
backend/app/schemas.py                  # Phase 0 fail-closed decision contract
backend/tests/                          # API and schema safety tests
docs/ARCHITECTURE.md                    # Design boundaries
docs/ROADMAP.md                         # Planned phases & acceptance
AGENTS.md                               # Development and safety requirements
.env.example                            # Safe, placeholder-only configuration
```

## Backend quickstart (Python 3.11+)
```bash
cd backend
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install -e ".[test]"
python -m pytest -q
uvicorn app.main:app --reload
```
Visit `http://127.0.0.1:8000/health` for `{"status":"ok","execution":"disabled"}`. The `/api/v1/decision/example` response is always WAIT.

## MT5 scaffold
Open `mt5/Experts/QuantFlowResearchEA.mq5` in MetaEditor and compile on Windows with MT5 installed. Attach **only to a demo terminal**. It displays current bid/ask in the chart and **never sends orders**. Compilation has not been verified in this repository.

## Security & non-negotiable safety
No credentials or account identifiers in Git. No martingale/grid escalation. Model output is advisory and cannot override the risk guardian. Missing, stale or conflicting signals must fail closed. A future demo order must have a protective stop. Never move the stop further to increase originally accepted risk.

## Development workflow
Use feature branches and review PRs. No merge or deployment without explicit approval. See [AGENTS.md](AGENTS.md), [Architecture](docs/ARCHITECTURE.md) and [Roadmap](docs/ROADMAP.md).

**Financial research software only.** Do not infer real institutional intent from OTC broker ticks or assume profitable returns.

## Developer and agent handbook

Read [Documentation Index](docs/DOCUMENTATION_INDEX.md) for the complete documentation map. AI coding agents must read [AGENTS.md](AGENTS.md) plus the nested instructions in [backend/AGENTS.md](backend/AGENTS.md), [mt5/AGENTS.md](mt5/AGENTS.md) or [docs/AGENTS.md](docs/AGENTS.md) before edits.

Operational references: [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Development Guide](docs/DEVELOPMENT_GUIDE.md) · [API Contracts](docs/API_CONTRACTS.md) · [Testing Guide](docs/TESTING_GUIDE.md) · [Data Governance](docs/DATA_GOVERNANCE.md) · [Model Governance](docs/MODEL_GOVERNANCE.md) · [Runbook](docs/RUNBOOK.md) · [Deployment Plan](docs/DEPLOYMENT_PLAN.md) · [Architecture Decisions](docs/DECISIONS.md) · [Glossary](docs/GLOSSARY.md) · [Changelog](CHANGELOG.md).

**All new handbook material documents standards and proposed future modules, not actual trading system capabilities.**

## Phase 1 historical data (proposed incremental integration)

Phase 1 now includes read-only Windows MT5 historical candle/tick sample export,
strict data contracts, a manual private file transfer helper, and an explicit
SQLAlchemy database import CLI. See [Phase 1 Historical Storage](docs/PHASE_1_HISTORICAL_STORAGE.md).
**This is not a continuous feed, complete broker-tested integration or execution system.**
Any PostgreSQL setup and Windows–Ubuntu operation require separate verification.
