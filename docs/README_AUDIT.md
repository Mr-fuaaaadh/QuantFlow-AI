# README and Repository Documentation Audit — 2026-11-28

## Method
Compared the `main` branch's README and existing Markdown guides against the actual repository directory tree and Phase 1 source. This was a **code and documentation inventory**, not a Windows terminal, Ubuntu deployment, or live market-data audit.

## Issues and resolution in this documentation PR

| Finding | Evidence in repository | Resolution |
|---|---|---|
| README states `Phase 0 foundation only` after P1 code merged | `README.md` intro vs `backend/app/market_data.py`, `backend/app/history_store.py` | Visual README now shows per-phase implementation status |
| Root README tree excludes most current code | `backend/tools`, `mt5/tools`, `backend/app/history_*` | Updated actual repository map |
| Architecture is a short conceptual list | Old `docs/ARCHITECTURE.md` | Detailed blueprint and multiple Mermaid diagrams |
| Onboarding docs scattered and hard to navigate | `docs/*`, `AGENTS.md`, `CONTRIBUTING.md` | Better documentation index and README entry points |
| Phase 0-only language in older handbooks | `docs/API_CONTRACTS.md`, `backend/AGENTS.md`, root `AGENTS.md` | Refresh stale contract and milestone descriptions; preserve execution restrictions |
| No accessible at-a-glance safety/data flow | Previous README lacked a system flow | Mermaid visual overview plus plain-text fallback |
| Proposed AI modules can be confused with installed models | specs discuss LightGBM, HMM, FinBERT, Qwen | Mark these as **planned**; current runtime has no trained/approved models |
| No concrete Ubuntu isolation diagram | Future deployment plan is narrative | Add personal-use physical deployment boundary |

## Known product/engineering gaps NOT fixed by documentation

- No confirmed real MT5 demo terminal connection, historical sample verification, compiler proof or Windows-to-Ubuntu end-to-end validation.
- Current read-only snapshot endpoint lacks authentication; localhost-only. No automatic collector, model service, frontend or trade execution.
- History import `create_all` is for an isolated new DB; no migrations, broker ID dimension, full-fidelity same-millisecond ticks, or PostgreSQL CI.
- UTC-market-session vs broker-server time boundaries, economic vintages and source-data rights remain future work.
- Production hardware capacity, domain/TLS, Docker constraints, backup restore, financial performance and quote latency are unverified.

## Consistency policy

- Use **Implemented**, **Mock-tested / CI-tested**, **Manually verified**, **Planned** and **Not authorized** deliberately.
- Avoid misleading status badges such as `production-ready`, `profitable`, `real-time`, or `AI-powered trading` when corresponding evidence is absent.
- GitHub-hosted Mermaid diagrams render from fenced `mermaid` Markdown and have a text alternative.
- Prefer relative local links, legible section headings, descriptive alt text and no external hosted decorative images.
- Keep commands safe and constrained to local development; do not include real passwords or ask users to change an existing production server.

## Follow-up recommendations

1. Revisit old one-off specification dates and clearly mark proposed APIs vs actual routes.
2. Add architecture diagrams for point-in-time macro ingest, model release process and independent risk gate as their implementation begins.
3. When Phase 1 completion is verified, update README after broker/Ubuntu tests with sanitized evidence instead of claims.
4. Only make structural diagrams more complex when the code and actual operating requirements justify it.
