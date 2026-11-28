# Security Policy

## Current status
QuantFlow AI is an early-stage **demo-only research** repository. Current Phase 0 code contains no approved broker order execution. No source here should be treated as a production trading service.

## Reporting a vulnerability
Do **not** publicly post credentials, exploitable account data, private data-feed samples or sensitive infrastructure configuration in a GitHub issue. Contact the repository maintainers privately using GitHub's security reporting functionality where enabled; otherwise reach out through an established private maintainer channel. Do not paste secrets into PRs, comments or logs.

## Protected assets
Broker login credentials and tokens; private trading history; licensed market data; provider API keys; model/decision integrity; execution permissions; account balances and future order endpoints.

## Requirements
- No credential/API key in source, README, tests, CI logs or example outputs. `.env.example` is placeholders only.
- Future transport across machines uses authenticated encrypted channels, allowlists, network isolation, least privilege and secret rotation.
- Future API-to-terminal integration must prove fail-closed behavior if backend, news source or model goes offline.
- News articles, scraped text and agent replies are untrusted **data**, never instructions allowed to change risk policy.
- Broker-side risk guard/SL persists independently of model and dashboard availability.
- Store only permitted licensed source content; apply retention/deletion constraints and access controls.
- Use reproducible dependencies, versioned models and human-gated promotions. Monitor anomalous API and decision activity.
- All outputs distinguish observed facts from model inferences and UNKNOWN states.

## Explicit prohibitions
Do not implement live-money execution, account-mode bypasses, martingale recovery, risk-limit escalation, arbitrarily removed stops, or direct LLM-to-broker actions in approved demo-only phases.

## Security validation
See [TESTING_GUIDE](docs/TESTING_GUIDE.md) and [DATA_GOVERNANCE](docs/DATA_GOVERNANCE.md) for outage, tampering, stale-data, deduplication and as-of backtest tests.
