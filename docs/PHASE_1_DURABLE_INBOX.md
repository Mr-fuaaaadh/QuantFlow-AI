# Phase 1.6 — Durable Private Inbox (Operator-triggered)

**Scope:** A local, private, restart-recoverable import queue for signed MT5 DEMO history. This increment **does not configure servers, schedule tasks, make an always-on service, trade, or complete Windows↔Ubuntu verification**.

## What was added

- `backend/app/durable_inbox.py`: local SQLite queue with `PENDING / PROCESSING / DONE / FAILED` states and private on-disk batch snapshots.
- `backend/tools/private_inbox.py`: three **operator-invoked** commands: `enqueue`, `process-once`, `status`.
- A signed batch is verified **before enqueue** and **again before ingest**. Queue owns an immutable local copy under `<spool>/<SHA-256>/`. Atomic local file renames reduce half-written snapshot exposure. This is **not** an atomic remote SCP handoff.
- SQLite BEGIN IMMEDIATE ensures one claimed job at a time. Expired process leases can be reclaimed after a crash.
- Transient **database availability errors only** receive bounded backoff (60s / 120s; max 3 attempts). Invalid signature, schema, source mismatch, missing files or failed quality preflight permanently fail the queue record.
- Database import digest remains idempotent. A crash after DB commit and before queue acknowledgement may replay the same file, but should not insert duplicated rows.
- `status` returns grouped queue counts; no notification service, daemon or public endpoint.

## Example — isolated manual use

Prerequisites: a **fresh, isolated** QuantFlow DB with approved Alembic revision, private pinned-SSH inbox, separately provisioned secret key and non-public spool accessible only to the dedicated service user. Check permissions before use. Do not modify existing server services or create production databases without a separate review.

```bash
cd backend
export QUANTFLOW_HISTORY_DATABASE_URL='sqlite:////private/quantflow/history.db'

python tools/private_inbox.py --root /private/quantflow/spool enqueue \
  --file /private/quantflow/incoming/xau_0001.json \
  --manifest /private/quantflow/incoming/xau_0001.json.manifest.json \
  --key-file /private/quantflow/secret/sync.hmac \
  --source-id broker_demo_A --broker-label 'Broker A DEMO'

python tools/private_inbox.py --root /private/quantflow/spool process-once \
  --key-file /private/quantflow/secret/sync.hmac

python tools/private_inbox.py --root /private/quantflow/spool status
```

Do **not** copy secrets into the queue or commit them. A 32+ byte random HMAC secret must be provisioned privately. Do not bind a new network port or enable an unauthenticated importer. On POSIX, spool root must not be group/world accessible.

## Fail-closed and operational limitations

- Only **one trusted operator/worker** should invoke process-once per spool. Lease expiry allows retry, but is not a substitute for process fencing, and there is no background runner.
- Files must remain under a protected private directory; hostile local modification or symlink attacks require additional OS-level confinement. The spool is not suitable for multi-tenant or untrusted shared storage.
- An interrupted first enqueue between snapshot creation and DB commit may leave an **unregistered spool directory**, which intentionally needs operator quarantine; the utility will not delete or silently overwrite it.
- Queue records survive restarts, but SQL queue and history database are distinct transaction domains. The digest is the import-level idempotency control.
- The HMAC nonce is not retained in a trusted anti-replay registry. An attacker with a stolen signing key may impersonate an operator; signed files can be retried within validity limits.
- Signatures verify **operator shared-secret knowledge, not genuine broker identity**. No cryptographic MT5 provenance or lossless per-tick identity.
- Current import preflight flags legitimate market holiday/weekend gaps for manual review. This is a conservative restriction, not proof of missing candles.
- No PostgreSQL CI service test, real Windows MT5 terminal test, remote SSH test, monitoring integration, automatic retry scheduler, or alerting has been performed.

## Quality gates

Run in an isolated Python 3.11 environment:

```bash
cd backend
python -m pip install -e '.[test]'
python -m pytest -q
```

Do not merge before CI passes. A production-grade reliable pipeline still needs a real demo MT5→Ubuntu test, atomic remote staging/rename, key lifecycle, durable nonce/lease fencing, Postgres CI, isolated backup/restore, log/event redaction and operational acceptance tests.
