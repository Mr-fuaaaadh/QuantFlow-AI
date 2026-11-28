# Deployment and Infrastructure Plan (Future Only)

> **Not a deployment guide for a running system.** No deployment or broker execution is authorized by this file.

## Separation of concerns
- Windows workstation or controlled Windows host: MT5 terminal, MetaEditor, local demo connector and future protective risk layer.
- Optional Ubuntu server: separate isolated Docker project running FastAPI research, PostgreSQL, optional Redis, models and read-only dashboard.
- Dashboard access via authenticated TLS. Do not expose MT5 ports or demo broker credentials to a public web endpoint.

## Initial developer phase
Run tests and read-only Python API locally. Do not modify existing production containers, Apache/Virtualmin virtualhosts, NAT, DNS or firewall rules. Obtain explicit approval before creating new externally reachable services.

## Future production-like research stack
Independent Docker Compose directory, dedicated service user, non-overlapping ports, resource and GPU limits, namespaced databases/networks, secret manager/environment injection, storage encryption, regular backups, retention controls, health checks, logs and alerting.

## Networking
Use localhost for early integration. For cross-host research data, prefer a private VPN or mutually authenticated TLS with IP allowlists, transport replay protection and tight authorization. Broker connectivity stays terminal-side only. Include time synchronization and timezone handling.

## Database and model changes
Migrations must be reversible where feasible, dry-run tested, backed up and reviewed. Pin model hashes and dependency versions, maintain safe fallbacks and do not allow agent auto-upgrade.

## Rollout gates
1. Backend tests and MQL5 compiler evidence.
2. Authenticated read-only snapshots with stable data quality and audit.
3. Load/latency and fault-injection tests.
4. Documented rollback and verified backups.
5. Security and source-data license review.
6. Human sign-off and a documented demo-only integration plan.

## Live trading disclaimer
Production/live order execution is **not** permitted by the current development scope. Any future request requires a separate compliance, broker, risk, security and operational review and explicit approval. Do not repurpose this deployment plan as permission to automate real-money positions.
