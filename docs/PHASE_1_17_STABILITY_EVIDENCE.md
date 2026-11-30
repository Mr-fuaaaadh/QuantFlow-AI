# Phase 1.17 — Stability & Evidence Clearance

**Status:** Draft PR; no deployment or data approval. Scope is CI evidence audit and nonfunctional warning cleanup.

## Evidence audited

- GitHub Actions **Backend tests** run `46440021836` (Phase 1.16 PR head): completed successfully.
- `postgres-integration` job `141922218152` completed successfully with **2 passed, 1 Alembic warning**.
- Job command was `python -m pytest -q tests/test_postgres_integration.py`, which includes the legacy migration/source test and the Phase 1.15 **unmocked approval-gate wrapper**. The standalone `test_phase_1_15_postgres_gate.py` is not independently executed in that CI job. This distinction must remain explicit.
- The `pytest` job also completed successfully. Windows operator reported 155 passed, 3 skipped, 4 warnings after Phase 1.16 warning fix; this is operator-supplied evidence, not an independent Windows CI run.

## Confirmed code change

- `backend/alembic.ini`: add `path_separator = os` to remove the verified Alembic legacy split deprecation without changing database URLs, migrations, schema, or test setup.
- `backend/tests/test_phase_1_17_stability.py`: assert Alembic migration path resolves and that the database URL remains empty. No DB connection or broker access in these tests.

## Remaining warning

The `StarletteDeprecationWarning` arises from an installed FastAPI/Starlette TestClient import using `httpx`. It is **not fixed or suppressed** in this PR: upgrading to `httpx2` or changing dependency constraints without a verified compatibility matrix would add risk. Review this separately with reproducible package versions and CI evidence.

## Independent MT5 evidence: unresolved

- The MetaQuotes-Demo raw timestamp offset (observed around +2 hours) is not independently proven to represent UTC/EET/EEST or the historical DST transition convention.
- Historical XAUUSD holiday/early-close sessions and EURUSD weekend session evidence for the three flagged gaps remains unverified.
- Neither passing tests nor a signed synthetic approval receipt authorizes real MT5 batch acceptance, import, training, deployment or trading.

## Operator verification

From `backend`:

```powershell
python tools/run_tests.py
python -m pytest -q --basetemp=.pytest_temp
```

Expected: the three Alembic warnings disappear if they were caused by the missing `path_separator`; the Starlette warning may remain. CI and Windows results must be checked before merging.

## Security, failure behavior and dependencies

Uses existing Python 3.11+ pytest and Alembic dependencies. No market data inputs, no external connections, no broker operations, no changes to import approval or risk veto. If any test fails or CI differs, do not merge until the failure is understood. No production DB is touched. Only an operator with explicit approval may merge.
