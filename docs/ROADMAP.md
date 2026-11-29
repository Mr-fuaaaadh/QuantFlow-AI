# Development Roadmap

| Phase | Goal | Exit condition |
|---|---|---|
| 0 | Repo foundation | API and fail-closed tests run; MQL5 scaffold compile evidence captured separately |
| 1 | MT5 demo data bridge | Demo terminal connection, symbol metadata, read-only candles/ticks, timestamps and quality tests |
| 2 | Technical baselines | Closed-bar structure, volatility, liquidity proxies, reproducible replay tests |
| 3 | Fundamentals | Official calendar/release data, surprise vs forecast, revisions and point-in-time correctness |
| 4 | Adaptive planning | Structure-derived protective SL, liquidity/volatility-derived TP, constrained sizing; no fixed RR |
| 5 | Independent risk control | Validations on fresh data, no duplicate orders, capped exposure and hard losses |
| 6 | Optional AI | ML baselines, out-of-sample tests, calibrated scores, source-aware financial NLP |
| 7 | Optional agents | Explainable consensus with disagreement and veto; AI cannot approve its own orders |
| 8 | Research validation | Walk-forward, stress tests, transaction costs and prolonged demo-only operation |

Maintain explicit human sign-off per PR. Never imply a simulated win rate guarantees future returns.

## Expanded intelligence delivery plan (documentation update)

These items refine—not replace—the existing phases. Full specifications: [Advanced Intelligence Features](ADVANCED_INTELLIGENCE_FEATURES.md).

| Priority | Proposed work | Prerequisite | Exit condition |
|---|---|---|---|
| P0 | Three-layer architecture and evidence contracts | Phase 0 documentation | Independent fail-closed permissions defined and tested |
| P1 | Economic Expectations Engine | Dated macro releases and revisions | Surprises correct for as-of time, unknown forecasts rejected |
| P1 | Explainable Decision Reports | Reliable quote/macro/technical snapshot | Every observation and veto traceable to dated evidence |
| P1 | Strategy Laboratory | Historical market data and deterministic rules | Repeatable out-of-sample results with all-in costs |
| P1 | Historical Market Memory | Frozen labeled time-series research store | Similar cases exclude future information and show uncertainty |
| P2 | Market Intelligence Dashboard | Stable read-only API and source metadata | UI clearly marks stale, simulated and delayed information |
| P2 | Multi-Scenario Simulator | Transparent baselines and scenario rules | Three conditional paths with uncertainty; no execution link |
| P2 | Controlled Learning | Reproducible experiments and journal | Offline versioned models only after reviewer approval |

**Delivery preference:** build data and research first; add adaptive hypothetical trade planning before considering controlled demo orders. Any strategy with no demonstrated net edge can remain research-only. No live trading approval is implied.


## Phase 1.4 incremental implementation

This stage adds **new-database Alembic baseline, operator-asserted one-source-per-DB constraints and atomic SHA-256 import receipts**, plus a quality-audited operator import CLI. This is a code increment, not evidence of real Windows MT5, PostgreSQL or continuous secure ingestion. See [Phase 1.4 Migrations & Provenance](PHASE_1_MIGRATIONS_PROVENANCE.md). Full Phase 1 exit gates remain outstanding.


## Phase 1.5 — Signed manual sync increment

Signed file manifests, private SCP operator workflow, receiver verification and receipt freshness report are implemented as repository code. **Not an always-on service**. Security key distribution/rotation, trusted source attestation, durable nonce ledger, remote atomic handoff, actual Windows/Ubuntu/PostgreSQL tests and operational monitoring are still outstanding. See [Phase 1.5 Signed Sync](PHASE_1_SIGNED_SYNC.md).


## Phase 1.6 — Durable private inbox (increment)

An operator-invoked local SQLite spool tracks signed demo-batch imports through PENDING/PROCESSING/DONE/FAILED, bounded database retry, atomic local staging and expiration-based claim recovery. The code is **not** a live continuous sync service: no scheduler, deployed operator user, remote atomic rename, live broker connection or PostgreSQL integration evidence. See [Phase 1.6 Durable Private Inbox](PHASE_1_DURABLE_INBOX.md).
