# Development Guide

## Project state and scope
Current repository implementation is Phase 0: a read-only MT5 research EA scaffold and a Python FastAPI example endpoint returning WAIT. The advanced modules described in the project specification are planned, not implemented.

## Windows workstation
Install Git, Python 3.11+, MetaTrader 5 and MetaEditor. Use a **demo account**. Do not enter broker credentials in the repository.
```powershell
git clone https://github.com/Mr-fuaaaadh/QuantFlow-AI.git
cd QuantFlow-AI
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".\backend[test]"
python -m pytest -q backend/tests
```
The command above is an example for Python 3.11 on Windows, not a verified workstation execution. For tests, the backend project package may be easier to install by running `cd backend` and `pip install -e ".[test]"` there.

To run the backend:
```powershell
cd backend
python -m uvicorn app.main:app --reload
```
Expected `/health` returns `status=ok`, `execution=disabled`; `/api/v1/decision/example` returns WAIT. This is not a market-analysis endpoint.

## MT5 scaffold
Open `mt5/Experts/QuantFlowResearchEA.mq5` with MetaEditor; compile on the exact MT5 version used for demo tests. Attach only to demo. It displays bid/ask and refuses execution; it does **not** connect to the Python API. Record compiler output and terminal logs. Do not assert compilation until verified.

## Source layout
`backend/app`: FastAPI; `backend/tests`: pytest. `mt5/Experts`: MQL5 scaffolds. `docs/`: detailed system specifications. The other subsystem paths described in architecture documents are *proposals*.

## Coding rules
- One feature/capability per branch, linked to requirement ID and test cases.
- UTC timestamps, explicit currency/symbol specifications, strict input validation.
- No fixed-distance SL/TP and no automatic inference of 1:2 or 1:3 RR.
- Risk limits remain strict; output WAIT when evidence, data quality or execution authority is insufficient.
- Never use future bars, future news revisions or backtest-trade results as model input.
- Record source URLs, timestamps, contract definitions and model versions in eventual stored records.

## Review
Use PR template, inspect CI and MQL5 compilation evidence separately, request human review, do not merge on behalf of operator. Consult [TESTING_GUIDE](TESTING_GUIDE.md), [API_CONTRACTS](API_CONTRACTS.md), [SECURITY](../SECURITY.md).
