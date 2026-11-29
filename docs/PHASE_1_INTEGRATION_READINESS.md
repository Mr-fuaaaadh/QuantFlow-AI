# Phase 1.8 — Integration Readiness, Evidence and Recovery Runbook

**Status: Repository-only readiness increment, NOT a successful Windows MT5 DEMO → Ubuntu deployment.** No host, application, Docker network, Apache config, firewall, database, broker account, or trading setting was changed by this PR.

## What Phase 1.8 adds

- `backend/tools/integration_readiness.py`: **offline, non-connecting** readiness report. It checks that explicit inbox/spool paths are distinct private directories, HMAC and SSH key files are private, pinned known_hosts exists, and the PostgreSQL URL is structurally named for a dedicated QuantFlow database. Output contains ONLY pass/fail codes, never passwords, IPs, key paths or credentials.
- `backend/tests/test_integration_readiness.py`: negative tests for incorrect target databases, group/world readable directories, symlinked key files, missing pinned known_hosts, shared inbox/spool and missing secrets.
- `backend/tests/test_synthetic_e2e.py`: a synthetic JSON → HMAC manifest → private SQLite spool → approved Alembic migration → quality-audited batch import → persisted receipt → digest deduplication integration test. It never connects to MT5, SSH or a deployed PostgreSQL instance.
- Phase 1.7's separate PostgreSQL 16 CI job remains the only current database-dialect verification.

### Pre-deployment gate (read-only only)

First provision a **new dedicated non-public** account, private file locations and dedicated database in a separate approved operations change. Do not execute this example against shared production services. All paths are placeholders, not proof these folders exist.

```bash
cd backend
# QUANTFLOW_HISTORY_DATABASE_URL must be set privately, never pasted in tickets or logs.
python tools/integration_readiness.py \
  --inbox /private/quantflow/incoming \
  --spool /private/quantflow/spool \
  --hmac-key /private/quantflow/keys/history.hmac \
  --ssh-key /private/quantflow/keys/id_ed25519 \
  --known-hosts /private/quantflow/keys/known_hosts
```

Exit 0 means **the limited offline checks passed**, not that the database exists/is empty or that broker, SSH connectivity, key distribution or ingest is functional. Exit 2 indicates a failed prerequisite. The checker does not open a DB connection or read/print the database password. It deliberately rejects generic/non-QuantFlow and CI/production database names; it cannot know who owns a named database or protect against malicious DNS resolution.

## Manual evidence checklist before any real demo transfer

1. Collect written operator approval for a dedicated QuantFlow Unix account, separate PostgreSQL DB/user, dedicated private network paths, key rotation and resource caps. Record available disk space and take verified backups **before** any installation. Do not modify any existing client's vhosts, web apps, databases, Docker networks or firewall.
2. On **Windows**, verify MetaTrader5 Python library and **DEMO** account mode; export a bounded, closed-bar snapshot using the existing read-only tool. Save sanitized evidence of symbol, timeframe, UTC export time and record count. No passwords/account numbers in screenshots.
3. Independently verify the Ubuntu SSH host public-key fingerprint out of band; pin it in `known_hosts`, restricted file transfer account only. Keys must not be sent with data. Ensure private inbox isn't served over HTTP.
4. Generate a uniquely named demo batch, sign a manifest and use the one-shot pinned-key uploader. On Ubuntu, verify arrival of **both files** under the restricted private inbox and compare SHA-256. No automated receiver or schedule should be enabled in this milestone.
5. Invoke the offline readiness checker. Validate the Alembic revision of the **dedicated fresh** database through a separately approved review. Never stamp/drop legacy tables to force migration.
6. With an explicitly approved isolated test DB, run `enqueue`, `process-once`, `status` and `sync_health.py`. Record sanitized exit code, receipt digest prefix, inserted count, queue state, first/last timestamps and whether quality flags were raised.
7. Re-submit the exact same signed batch once in a controlled test and prove no duplicate stored rows/receipts. Verify a tampered file is rejected and a stale batch remains rejected.
8. Validate clock skew, weekend/bar gaps, disconnect behavior and database unavailability. Use an operator-controlled one-shot process only. Do not enable timers, services, webhooks or order APIs.

## Incident response and rollback (non-destructive)

If any step fails:
- Stop the operator-triggered ingest; do not enable background runners or retry indefinitely.
- Record the generic failure state and scrubbed timestamps, without secrets, broker account numbers or raw private history.
- Leave failed queue records and quarantined files intact for review; **do not automatically delete, reset, or overwrite** market history.
- If the private test database is corrupted, disconnect ingestion and restore only the **dedicated QuantFlow database** from a verified backup using a separately reviewed restore procedure. Never run table drops against shared apps.
- Revert the feature via Git PR revert if needed; do not assume reverting Git rewinds applied migrations or persisted records.
- Only resume after signature, source, schema version, freshness and duplicate-receipt checks pass.

## Remaining blockers to Phase 1 exit

A passing test suite cannot establish real broker integration. Still needed: approved Windows MT5 DEMO → Ubuntu SSH test with scrubbed evidence, receiver-side filesystem race hardening, real isolated PostgreSQL host acceptance, durable nonce anti-replay, safe atomic remote handoff, key lifecycle, OS permission tests, resource/backup monitoring and review of any scheduler. **No live or demo order execution is authorized.**
