# Testing and Validation Guide

## Current test scope
Phase 0 Python tests are in `backend/tests/`. They assert health is execution-disabled, example decision is WAIT, and actionable or self-authorized signals are rejected. These are **not** tests of market predictive validity or MT5 compilation.

## Local backend test command
```bash
cd backend
python -m pip install -e ".[test]"
python -m pytest -q
```
GitHub Actions is defined in `.github/workflows/backend-tests.yml`. CI evidence must be read from the run for the specific commit; do not assume it passed.

## Manual MQL5 validation
1. Launch Windows MetaEditor from a demo MT5 terminal.
2. Open `mt5/Experts/QuantFlowResearchEA.mq5`.
3. Compile; record MetaEditor compiler diagnostics and version.
4. Attach the EA to a **demo** chart only and verify the research-only comment is rendered.
5. Attempt the execution input: it must fail initialization and must not place orders.
6. Confirm no broker deals/order requests were generated. Save scrubbed evidence.

## Incremental test matrix
| Scope | Positive cases | Negative/failure cases |
|---|---|---|
| Market data | quote, closed bars, symbol metadata | zero/bad spread, stale timestamps, weekend gaps, suffix mismatch |
| Structure | confirmed swings, BOS and retests | lookahead pivots, repainting and broker-feed divergence |
| Macro | forecast/actual, country mapping, valid revisions | missing forecast, wrong units, future revision leaked |
| News | licensed ingestion, source-grounded summary | duplicate headlines, altered time, prompt injection |
| Adaptive SL/TP | correct invalidation, real target, tick rounding | wrong stop direction, unachievable target, minimum volume breach |
| Risk | permitted demo proposal under limits | excessive exposure, daily lock, disconnected backend, invalid margin |
| ML | frozen features, time splits, calibration | label leakage, shuffled timestamps, missing data, drift |
| Multi-agent | evidence-based disagreement | fabricated source, simulated probability treated as fact, bypass attempt |
| Dashboard | dated source and stale status | stale display misrepresented as live, unauthorized policy modification |

## Backtest requirements
- Time-correct point-in-time news and macro vintages; historical instrument spec and swap/fee assumptions documented.
- Spreads, commission, swaps, slippage, gaps, execution latency, missing bars and DST handling.
- Train/validation/untouched test time segments, walk-forward analysis and parameter stability checks.
- Separate simulated/paper/demo fill evidence from real account history.
- No promises of profit; report sample count, confidence intervals, maximum drawdown, tail outcomes and net expectancy.
- A strategy failing basic robustness criteria stays research-only.

## Safety release gates
G0: docs+unit checks; G1: read-only reliable demo data; G2: technical replay; G3: macro vintage correctness; G4: adaptive plan/risk fail-closed; G5: out-of-sample cost-aware validation; G6: separately approved demo order code. Production/live trading is not part of these gates.
