# QuantFlow AI — Model and Agent Governance

## Scope
The project currently has no trained or approved trading models. This is a **future research governance policy**, not evidence of AI model readiness.

## Model inventory
Each proposed model requires: owner, use case, instrument coverage, data-provider rights, as-of feature contract, training code SHA, dataset vintage, split definition, hyperparameters, evaluation date, model artifact SHA, dependencies, calibration method, inference latency, restrictions and approval status.

## Lifecycle
`PROPOSED → EXPERIMENTAL → VALIDATED_OFFLINE → APPROVED_SHADOW → DEMO_RESEARCH → RETIRED`. Any move requires explicit reviewer sign-off and preserved evidence. No automatic promotion. No live broker permissions.

## Validation checklist
- Compare with deterministic baselines; include proper historical transaction costs.
- Chronological split, embargo where overlapping labels, regime-by-regime performance, uncertainty and multiple broker feeds where available.
- Calibrate probability outputs. A score of 87/100 is **not** 87% win probability without calibrated validation.
- Test shifted price distributions, missing events, unexpected regime changes, API outages and delayed data.
- Train from historically available fundamentals only; no corrected values before the correction time.
- Verify model fairness not relevant to pricing? Avoid inferring people's sensitive attributes; none should enter trading inputs.

## LLM agent restrictions
Use source-grounded outputs with citations, published timestamps, dissent and explicit UNKNOWN. Financial headlines or web content are untrusted, potentially adversarial inputs. Agents may explain and challenge signals but **may not authorize or send orders**, change protective stops, switch to live accounts, lift loss limits or alter credentials. No majority vote overrides independent risk policy.

## Controlled retraining
Retrain only offline with fixed point-in-time datasets; run regressions, baseline comparison, stress tests and reproducible version-pinned evaluation. Human approver signs off on an artifact and approved inference scope; retain rollback to previous version. Log model drift and sample-size uncertainty.

## No-self-learning exception
Do not implement continuous automatic changes to weights, instrument allowlists, strategy risk or SL/TP guards in the running terminal. Historical Market Memory is a research retrieval system; it must not confuse observed historical outcomes with the current decision's input features.

## Dashboard and transparency
Display model version, freshness, missing-data flags, observed/derived/inferred classification, source citations, calibration status and fallback reason. The safe fallback is WAIT, not a more aggressive prediction.
