# Phase 1.8 — Windows MT5 → Ubuntu Integration Readiness

**Status:** Readiness tooling and a manual acceptance procedure in the repository. No Windows terminal, Ubuntu server, SSH account, secret, production DB, network port or running service was accessed or modified. **This is not evidence of real end-to-end connectivity.**

## Scope and hard boundaries

QuantFlow remains **personal-only, MT5 DEMO, research-only**. Execution and order submission stay disabled. The new `backend/tools/integration_preflight.py` only reads signed files and SQL database schema/source registry. It does not create directories/tables, enqueue, import or schedule anything. Output contains structured results, not private paths, credentials, keys or connection URLs.

Never run the commands below against the other projects or databases on the existing Ubuntu host. Arrange a distinct dedicated Unix user, data directory and **new isolated QuantFlow PostgreSQL database** under a separately approved deployment. A Git merge is **not** authorization to deploy.

## Operator preparation checklist

1. Windows: verify MT5 Python can connect to the intended **DEMO** account and the broker symbol exactly matches (e.g. broker-specific `XAUUSD` suffix). Do not use a live account. Confirm UTC clock and MetaEditor EA compilation separately.
2. Ubuntu: provision a dedicated non-root QuantFlow account, non-public private inbox and spool (0700 directories), and private HMAC key (0600 file); explicitly review ownership and filesystem ACLs. Do not use a webroot or public API.
3. Provision the shared **random** 32+ byte HMAC secret out-of-band to the Windows host and the dedicated Ubuntu account. Protect backups, access and rotation; never commit, echo or upload the key with market files.
4. Pin the reviewed SSH host key in `known_hosts`; use a **restricted user** and upload only to its private inbox. Do not disable host key checking, expose new network services or change Docker networks.
5. Use a **fresh isolated** PostgreSQL DB and a least-privilege DB user; ensure it is *not* an existing application database. Review `docs/PHASE_1_MIGRATIONS_PROVENANCE.md` before explicit Alembic migration. The baseline refuses existing tables.
6. Capture a **tested restore plan** for the dedicated DB and queue before any real test. Never delete or replace data in existing applications.

## Manual end-to-end acceptance procedure (NOT EXECUTED)

**Windows DEMO — one export and signed upload:**

```powershell
python mt5/tools/export_demo_history.py --symbol XAUUSD --timeframe M5 --count 50 --output C:\quantflow\xau_m5_trial_0001.json
python mt5/tools/sync_signed_history.py --file C:\quantflow\xau_m5_trial_0001.json --hmac-key C:\private\quantflow.hmac --source-id broker_demo_A --broker-label "Broker A DEMO" --host example.internal --user quantflow --ssh-key C:\Users\me\.ssh\id_ed25519 --known-hosts C:\Users\me\.ssh\known_hosts --remote-dir /home/quantflow/private-history
```

Check no orders were sent and no live account was selected. Use a new filename for every export.

**Ubuntu — preflight only:**

In a dedicated private environment set `QUANTFLOW_HISTORY_DATABASE_URL` securely, pointing only to the fresh approved QuantFlow history DB. Do not print the value in logs.

```bash
cd backend
python tools/integration_preflight.py \
  --inbox /home/quantflow/private-history \
  --spool /home/quantflow/private-spool \
  --file /home/quantflow/private-history/xau_m5_trial_0001.json \
  --manifest /home/quantflow/private-history/xau_m5_trial_0001.json.manifest.json \
  --key-file /home/quantflow/private-secret/quantflow.hmac \
  --source-id broker_demo_A \
  --broker-label "Broker A DEMO"
```

Exit code **0** means the listed checks passed, **2** means a check failed. `ready_for_manual_test=true` is *not* a production safety certification and does not confirm signed data passed the offline market-quality policy. An empty spool directory must already exist; this command never creates it.

**After preflight passes and with separate operator approval**, test each action manually:

```bash
python tools/private_inbox.py --root /home/quantflow/private-spool enqueue \
  --file /home/quantflow/private-history/xau_m5_trial_0001.json \
  --manifest /home/quantflow/private-history/xau_m5_trial_0001.json.manifest.json \
  --key-file /home/quantflow/private-secret/quantflow.hmac \
  --source-id broker_demo_A --broker-label "Broker A DEMO"

python tools/private_inbox.py --root /home/quantflow/private-spool process-once \
  --key-file /home/quantflow/private-secret/quantflow.hmac

python tools/private_inbox.py --root /home/quantflow/private-spool status
python tools/sync_health.py --max-age-hours 24
```

Record sanitized evidence: preflight results; Windows DEMO account confirmation (no account identifier); Python/MT5 export count; SSH success without secrets; SQLite status counts; PostgreSQL receipt count and timestamp; duplicate import returns `already_imported`. Verify no port, system service, firewall or other application changes. Use separate disposable demo data for tamper/expiry/unknown source and DB-outage drills; expect fail closed.

## Troubleshooting without affecting existing projects

| Failure reason | Safe first response |
|---|---|
| `MISSING_OR_SYMLINKED_DIRECTORY` | Verify path, ownership and approved dedicated directories. Preflight will not create them. |
| `INSECURE_PERMISSIONS` | Review access control for directory/key, not global filesystem permissions. |
| `MISSING_OR_SYMLINKED_FILE` | Ensure both upload artifacts arrived and are regular files. Never follow unexpected symlinks. |
| `INVALID_SIGNED_PACKAGE` | Quarantine the private batch; check hash, UTC clock, HMAC key, source and filename without logging secrets. |
| `MISSING_SCHEMA` / `UNEXPECTED_REVISION` | Stop. Confirm dedicated DB and reviewed migration. Never run `create_all` or stamp an existing DB as a workaround. |
| `SOURCE_CONFLICT` | Stop. Do not mix brokers in one DB; review provenance policy. |
| `DATABASE_UNAVAILABLE` | Check dedicated DB connection privately. Do not alter other Docker/Apache/firewall services. |

## Rollback / stop procedure

1. Stop invoking **operator commands**. No background service should have started in this code milestone. If an unapproved scheduler exists, disable it only through a separate infrastructure review.
2. Preserve the private inbox, queue journal (including `-wal`/`-shm`), manifest and PostgreSQL receipts for incident analysis. Do not blindly delete/overwrite queue or broker observations.
3. If validation or source integrity fails, quarantine only the **dedicated QuantFlow** artifacts and investigate. Never restore another application's DB or change shared firewall rules.
4. Before any rollback of the dedicated new DB, verify an isolated backup/restore and data-retention decision. Alembic destructive downgrade is intentionally disabled; rollback is a **reviewed restore** rather than automatic table removal.
5. Confirm other projects remain healthy with their existing independent monitoring; no automated server changes are made by this PR.

## Exit criteria still outstanding

- Actual Windows MT5 DEMO terminal exporter and MetaEditor compilation evidence.
- Restricted/pinned SSH connectivity and file ownership verification on approved Ubuntu account.
- Real isolated Ubuntu PostgreSQL schema, ingest/replay and recovery evidence with backup/restore.
- Concurrency fencing, durable nonce anti-replay ledger, atomic remote handoff, key rotation, timezone/calendar quality policy, alerting and scheduled synchronization.
- Human sign-off on all security and operational evidence.

**CI tests are synthetic and do not satisfy these real-environment gates.**

## Supplemental offline checks and synthetic pipeline test (consolidated from PR #16)

The separate `backend/tools/integration_readiness.py` is an **offline-only** precursor:
it checks private inbox/spool directories, private HMAC/SSH keys, a pinned
`known_hosts` file and the structural naming of a dedicated QuantFlow
PostgreSQL URL. It deliberately makes **no SSH, MT5 or DB connection**. Its
PASS status does not confirm database ownership, existence, schema readiness,
signature validity or broker connectivity. It is complementary to the stricter
`integration_preflight.py`, which verifies signed files and makes **read-only**
database schema/source-identity queries.

Example offline prerequisite check, only after separately approved private
locations have been provisioned (paths are placeholders):

```bash
cd backend
python tools/integration_readiness.py \
  --inbox /home/quantflow/private-history \
  --spool /home/quantflow/private-spool \
  --hmac-key /home/quantflow/private-secret/quantflow.hmac \
  --ssh-key /home/quantflow/private-secret/id_ed25519 \
  --known-hosts /home/quantflow/private-secret/known_hosts
```

The signed JSON → SQLite spool → new disposable Alembic database → atomic
receipt → duplicate replay **synthetic** integration test is located at
`backend/tests/test_synthetic_e2e.py`. It is local only and cannot replace
a real Windows DEMO MT5 → restricted Ubuntu SSH → isolated PostgreSQL
acceptance test. Keep PR review and host deployment separate.
