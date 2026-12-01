# QuantFlow AI — Complete Documentation Index

> **Status:** Phase 0 and Phase 1 read-only data increments are merged as repository code; the system is not deployed, broker-tested end-to-end or trading-enabled. **Read the [README](../README.md) for the visual overview and implementation status.**

## Start here

| Recommended order | Document | Focus |
|---|---|---|
| 1 | **[Visual README](../README.md)** | Intro, diagrams, actual code status, quickstart, repository tree |
| 2 | **[Complete Architecture Blueprint](ARCHITECTURE_BLUEPRINT.md)** | Full system topology, trust zones, source contracts, storage model, proposed AI and risk |
| 3 | [README / Documentation Audit](README_AUDIT.md) | Gaps fixed, known gaps and next review |
| 4 | [Project Master Specification](PROJECT_MASTER_SPECIFICATION.md) | Product vision, instruments and trading research principles |
| 5 | [Product Requirements](PRODUCT_REQUIREMENTS.md) | Functionality, nonfunctional requirements and acceptance criteria |
| 6 | [Roadmap](ROADMAP.md) | Phase gates, dependencies and priorities |

## Feature specifications

- [Advanced Intelligence Features](ADVANCED_INTELLIGENCE_FEATURES.md) — Historical Market Memory, Economic Expectations, Strategy Laboratory, multi-scenario simulation, explainability, dashboard, independent guard, controlled learning.
- [Data, Fundamentals & News](DATA_FUNDAMENTALS_NEWS.md) — central banks, macro vintages, calendars, licensed sources.
- [Technical, Strategy & Risk](TECHNICAL_STRATEGY_RISK.md) — SMC/ICT proxies, regime observations, hypothetical dynamic SL/TP, risk.
- [Engineering & Testing Plan](ENGINEERING_TESTING_PLAN.md) — architecture, tests, nonfunctional requirements.

## Phase 2 research increments

- [Phase 2.1 — Technical Baselines](PHASE_2_1_TECHNICAL_BASELINES.md) — closed-bar pivots, ATR and structure proxies.
- [Phase 2.2 — Multi-Timeframe Replay](PHASE_2_2_MULTI_TIMEFRAME_REPLAY.md) — as-of M5/M15/H1/H4 research, no lookahead.
- [Phase 2.3 — Synthetic ML Preparation](PHASE_2_3_ML_PREPARATION.md) — closed-bar features, chronological splits and baseline reference only.
- [Phase 2.4 — Dataset Quality](PHASE_2_4_DATASET_QUALITY.md) — fail-closed quality fingerprints and provenance flags.
- [Phase 2.5 — Provenance Review & Offline Readiness](PHASE_2_5_PROVENANCE_READINESS.md) — merged metadata-only evidence and split review; always unapproved.
- [Phase 2.6 — Cross-Feed M5 Candle Alignment Audit](PHASE_2_6_CANDLE_ALIGNMENT_AUDIT.md) — merged read-only MT5/reference timestamp hypotheses; does not verify UTC or approve imports/training.
- [Phase 2.7 — Real Evidence Review (Read-Only)](PHASE_2_7_REAL_EVIDENCE_REVIEW.md) — **draft PR**, redacted offline blocker checklist for three known candidate gaps; no source verification or approvals.

## Phase 1 implementation and API

- [Phase 1.11 local acceptance](PHASE_1_11_LOCAL_DATA_ACCEPTANCE.md) — offline batch/sidecar reconciliation, unresolved broker UTC evidence, exact holiday gap review; **never auto-approves import**.

- [MetaQuotes-Demo timestamp normalization](MT5_DEMO_TIME_NORMALIZATION.md) — opt-in EET/EEST hypothesis, DST ambiguity rejection and local raw timestamp audit.

- [Phase 1.9 Real Acceptance](PHASE_1_REAL_ACCEPTANCE.md) — operator-only Windows DEMO terminal probe, isolated database receipt audit, and real-host verification checklist.

- [Phase 1.8 Integration Readiness](PHASE_1_INTEGRATION_READINESS.md) — local read-only preflight, manual Windows-to-Ubuntu acceptance and safe rollback.

- [Phase 1.7 Inbox Hardening](PHASE_1_INBOX_HARDENING.md) — bounded crash recovery and ephemeral PostgreSQL CI verification.

- [Phase 1.6 Durable Private Inbox](PHASE_1_DURABLE_INBOX.md) — manual queue, local atomic staging, bounded recovery and limitations.

- [Phase 1.5 Signed Transfer](PHASE_1_SIGNED_SYNC.md) — one-shot Windows operator upload, HMAC manifest and receiver, replay limitations, import receipt health.

- [Phase 1 Quote Snapshot](PHASE_1_MARKET_DATA.md) — Windows DEMO quote exporter and local latest-snapshot API.
- [Phase 1.4 Migrations & Provenance](PHASE_1_MIGRATIONS_PROVENANCE.md) — Alembic baseline (new DB only), source receipts, replay-safe import preflight and boundaries.
- [Phase 1 Historical Storage](PHASE_1_HISTORICAL_STORAGE.md) — bounded bars/ticks, manual private SCP, isolated SQL import, limitations.
- [API Contracts](API_CONTRACTS.md) — real routes and schemas vs future proposals.
- [Architecture](ARCHITECTURE.md) — concise entry point / blueprint link.

- [Phase 1.17 Stability & Evidence Clearance](PHASE_1_17_STABILITY_EVIDENCE.md) — PostgreSQL CI audit, Alembic warning cleanup and unresolved MT5 evidence gates.\n\n## Engineering, security and operations

- [Development Guide](DEVELOPMENT_GUIDE.md) — local work and feature branches.
- [Testing Guide](TESTING_GUIDE.md) — tests and real broker validation requirements.
- [Data Governance](DATA_GOVERNANCE.md) — source lineage, revisions and rights.
- [Model Governance](MODEL_GOVERNANCE.md) — AI model and agent approvals; no approved models yet.
- [Runbook](RUNBOOK.md) — safe troubleshooting and recovery.
- [Deployment Plan](DEPLOYMENT_PLAN.md) — future isolated Ubuntu research deployment, **not authorization to deploy**.
- [Architecture Decisions](DECISIONS.md) — project boundaries and trade-offs.
- [Glossary](GLOSSARY.md) — trading/engineering terms.
- [Changelog](../CHANGELOG.md) — release notes.

## Rules for contributors and coding agents

- [Root AGENTS.md](../AGENTS.md) — universal safety constraints.
- [Backend AGENTS.md](../backend/AGENTS.md) — Python and data boundary.
- [MT5 AGENTS.md](../mt5/AGENTS.md) — MQL5 demo-only execution restrictions.
- [Docs AGENTS.md](AGENTS.md) — documentation consistency.
- [Contributing](../CONTRIBUTING.md) · [Security Policy](../SECURITY.md) · [PR Template](../.github/PULL_REQUEST_TEMPLATE.md).

**Instruction precedence:** legal and safety requirements > root AGENTS.md > applicable nested AGENTS.md > other references. A proposed architecture diagram never proves a feature exists. Code, CI, Windows MT5 integration and personal server deployment must be independently validated.

## Phase 1.14 proposed import gate
- [Mandatory Digest-Bound Import Approval](PHASE_1_14_IMPORT_APPROVAL.md) — Draft PR only; no real data import authorized.

- [Phase 1.19 — Independent MT5 Evidence Workflow](PHASE_1_19_INDEPENDENT_EVIDENCE.md) — offline private evidence digest inventory; independent verification pending.
