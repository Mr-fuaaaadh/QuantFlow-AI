# Contributing to QuantFlow AI

Thank you for contributing to a **research-first, demo-only** trading intelligence system.

## Before starting
Read [AGENTS.md](AGENTS.md), [Project Master Specification](docs/PROJECT_MASTER_SPECIFICATION.md), [Product Requirements](docs/PRODUCT_REQUIREMENTS.md), [Engineering Plan](docs/ENGINEERING_TESTING_PLAN.md), [Security](SECURITY.md) and the applicable nested `AGENTS.md` file.

## Workflow
1. Confirm the feature is in an approved phase; separate speculative research from implemented behavior.
2. Open a descriptive issue or reference the existing requirement and acceptance criterion.
3. Branch from up-to-date `main` using `feat/`, `fix/`, `docs/`, `test/` or `chore/` prefixes.
4. Make the smallest complete change with failure-path tests and documentation.
5. Run relevant tests and record exact outcomes. MQL5 compilation must be verified with MetaEditor, not inferred from Python CI.
6. Create a draft PR with summary, scope, risk assessment, test commands/results, links to requirements and rollback.
7. Wait for human review and approval. **Do not merge or deploy automatically.**

## Commit conventions
Recommended: `feat(mt5): ...`, `fix(api): ...`, `docs: ...`, `test(risk): ...`, `chore(ci): ...`.

## Required standards
- Demo-only and execution disabled until separately authorized.
- No tokens, passwords, PII, account IDs or restricted datasets in Git.
- No fabricated market observations, agent confidence probabilities or backtest outcomes.
- Historical data must be time-correct and source-attributed.
- Stable typed interfaces, defensive error handling, meaningful logs, negative tests.
- Every generated trade hypothesis must be rejectable by an independent policy.
- Avoid unbounded new dependencies; pin and audit them in later deployment phases.

## PR checklist
See [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md). Reviewers should reject changes with unsupported profit claims, weakened safety gates or missing test evidence.

## Local Phase 0 checks
```bash
cd backend
python -m pip install -e ".[test]"
python -m pytest -q
```
These commands cover only Python API/safety scaffold tests, not actual MT5 compilation or trading validation.
