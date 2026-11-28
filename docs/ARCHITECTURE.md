# QuantFlow AI — System Architecture

**Current system status (2026-11-28):** Phase 0 foundation and Phase 1 read-only quote and historical import **code** are merged. No Windows MT5-to-Ubuntu end-to-end connection, AI inference, private dashboard or trading execution has been verified or enabled.

For the complete system architecture with visual Mermaid diagrams, trust zones, data contracts, database design, proposed modules, risk boundaries, personal Ubuntu/RTX 3060 topology and phased validation gates, open:

## [Complete Architecture Blueprint](ARCHITECTURE_BLUEPRINT.md)

### Key safety boundaries

- MT5 DEMO and Windows-only exporter collect read-only broker evidence; Python does not place orders.
- Manual private SCP and isolated SQL database import exist as code, not as verified continuous transport.
- The FastAPI example returns **WAIT** and cannot approve execution; the market snapshot endpoint is unauthenticated and must stay localhost-only.
- HMM, LightGBM, XGBoost, FinBERT, Qwen, Next.js dashboard, macro research, risk guardian and any execution layer are **proposed** and not implemented.
- Future independent deterministic risk control must veto unsafe proposals; no model or LLM can bypass it.
- No live money, automatic deployment or changes to other server projects.

See also the [README](../README.md), [Project Master Specification](PROJECT_MASTER_SPECIFICATION.md), [Phase 1 Historical Storage](PHASE_1_HISTORICAL_STORAGE.md), [Roadmap](ROADMAP.md) and [Deployment Plan](DEPLOYMENT_PLAN.md).
