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
