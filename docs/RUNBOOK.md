# QuantFlow AI — Safe Operations Runbook

## Current reality
Phase 0 has a read-only Python FastAPI API and a non-trading MT5 EA scaffold. No approved demo execution, source-connected market intelligence, model inference, or production deployment exists.

## Start local backend
From repo root, with Python 3.11+:
```bash
cd backend
python -m pip install -e ".[test]"
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Check `http://127.0.0.1:8000/health`. Expected execution field: `disabled`. Check `/api/v1/decision/example`: decision must be `WAIT`. These are **not** live market-health or trading signals. Stop with Ctrl+C.

## MT5 research-only smoke test
Use Windows, MetaEditor and an MT5 demo account. Compile `mt5/Experts/QuantFlowResearchEA.mq5`, record compiler outcome. Attach on demo chart; look for research-only bid/ask display, ensure no order requests. If input `InpEnableExecution=true`, initialization must fail.

## Future read-only data incidents
| Symptom | Investigation | Safe response |
|---|---|---|
| Missing broker feed | Terminal connectivity, symbol selection, session and source timestamps | Mark UNKNOWN, do not propose trade |
| Stale backend or AI | API response expiry, queues, clock drift | WAIT; no new requests for broker orders |
| Conflicting inflation data | Official release vintage, time, units, source | Mark SOURCE_CONFLICT; hold research |
| Unauthorized endpoint access | Authentication logs, secrets, ingress | Disable exposed service; rotate credentials |
| Backtest suddenly improves too much | Date split, release vintage, shifted index | Quarantine result, check lookahead |
| MQL5 compile error | MetaEditor diagnostics, installed build | Do not deploy or claim pass |
| Event uncertainty | Calendar coverage, source licensing | WAIT around affected high-impact event |

## Future broker-safety incident response
If future demo trading is authorized, the independent MT5 guardian must preserve protective broker-side SL even if network/AI fails. Freeze new orders on a critical fault. Log incident ID, UTC times, affected demo positions, quote quality, containment action and test reproduction. Never increase risk in attempt to recover losses.

## Rollback and changes
PR-reviewed merge only. Maintain tagged code/model/config versions and backed-up database schemas before any future deployment. Rollback must not remove existing position protection. No automated deployment to the user's existing production server without explicit instruction.

## Evidence checklist
Git commit, environment/version, failing/working command, redacted logs, timestamps, tested scope, known uncertainties, next owner action.
