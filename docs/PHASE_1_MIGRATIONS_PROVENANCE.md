# Phase 1.4 — Explicit Migrations, Source Isolation and Audit Receipts

> **Scope:** Incremental repository code. A fresh isolated database, operator-run import,
> and optional manual secure transfer are supported. This is **not** a completed,
> authenticated or continuous Windows MT5 → Ubuntu integration, and does not enable
> demo/live orders. No server has been modified.

## Why this increment exists

Existing bar rows are keyed by `symbol, timeframe, timestamp`; ticks are keyed by
`symbol, millisecond`. Neither key contains a broker identifier. Combining broker
feeds can silently mix incompatible symbol definitions. The new operator-path
**binds each isolated database to one declared broker/source ID**, and records a
source-associated receipt for every imported SHA-256 batch. This is a containment
measure, **not** proof of broker authenticity or multi-broker support.

## Database migration — new isolated databases only

- `backend/migrations/versions/0001_history_baseline.py` creates the existing
  bars/ticks/import tables plus `mt5_data_sources` and `mt5_ingestion_events`.
- The migration refuses to run if managed history tables already exist.
  **Do not drop, rename, stamp or overwrite existing user data to force this to run.**
- `downgrade` deliberately refuses destructive table removal; restore from a reviewed backup.
- The previous `import_history.py --init-schema` creates tables for local
  compatibility, but is **not** equivalent to an Alembic migration history.
- Existing databases need a separately reviewed backup-and-migration procedure;
  they are **not** upgraded by this PR.

Run locally with a new, dedicated, empty database:

```bash
cd backend
python -m pip install -e ".[test,postgres]"
export QUANTFLOW_HISTORY_DATABASE_URL='sqlite:////tmp/quantflow_new_demo.db'
alembic -c alembic.ini upgrade head
```

For PostgreSQL, create a separate database/user first, keep the connection URL
in a **private secret environment** and run the same reviewed Alembic command.
Do not include passwords in the shell history, GitHub, logs or screenshots.
Do not point Alembic at your existing application databases.

## Source-bound ingestion — manual

```bash
cd backend
python tools/ingest_verified_history.py \
  --file /private/history/xau_m5.json \
  --source-id broker_a_demo \
  --broker-label "Broker A DEMO"
```

This workflow:
1. Loads a bounded JSON file and validates its Pydantic envelope, bars/ticks and UTC timestamps.
2. Runs the Phase 1.3 data-quality audit. Any quality flag stops the import;
   legitimate weekend/holiday gaps therefore require offline investigation
   and a future reviewed calendar-aware policy.
3. Verifies a source ID/broker label were supplied. The isolated DB is assigned
   to **one** source on the first import, and rejects different source IDs or labels.
4. Performs a single SQL transaction for history rows, SHA-256 import digest and
   matching source-bound receipt. Repeated imports return idempotent status.
5. Never calls an MT5 order API or exposes HTTP ingestion endpoints.

The old `import_history.py` is still available for local legacy/testing but
**must not be used for new provenance-bound data**. It refuses unsigned
source-less imports once the DB has a registered source.

## Monitoring and remaining limitations

The new `mt5_ingestion_events` receipt table records SHA-256 digest, declared
source, symbol, timeframe, inserted count and timestamp. It supports later
read-only monitoring, but **there is no collector scheduler, dashboard or alert
service** in this PR.

Further work is required for: broker feed attestation; restricted SSH service
provisioning; checksummed signed manifests and replay-resistant continuous
transmission; broker timezone/contract version metadata; lossless tick identity;
Alembic migration of existing databases; PostgreSQL CI integration; source-aware
multi-broker unique keys; explicit retention/restore tests; authentication
before network-facing APIs.

## Validation gates

Run `python -m pytest -q` on Python 3.11. The new tests cover baseline
migrations on new SQLite, refusal against legacy DB, source isolation,
idempotent receipts, and failing preflight with no DB changes. Real Windows
MT5 and Ubuntu PostgreSQL remain unverified. Keep all applications and
networks on the existing server unchanged.
