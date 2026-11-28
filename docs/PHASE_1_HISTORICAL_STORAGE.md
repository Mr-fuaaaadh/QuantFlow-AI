# Phase 1 / Increment 2: Historical Data, Storage and Private Transfer

> **Implementation status:** PR code, not yet validated on a real Windows MT5 terminal or dedicated Ubuntu server. No automated orders, external deployment, or automatic transfer schedule.

## What this increment implements

- **Windows-only read-only exporter:** `mt5/tools/export_demo_history.py` samples M1, M5, M15, H1, H4, D1 closed bars or bounded tick data. Never submits orders. Explicit demo-account gate.
- **Strict typed contract:** `backend/app/history_models.py`: timestamps must be UTC, OHLC sane, monotonic records, finite quotes, positive prices, and bounded batch size. Bars start at MT5 position 1 (last completed bar), deliberately not index 0.
- **Private SQL store:** `backend/app/history_store.py`: SQLAlchemy schema for bars, ticks and import digests; unique symbol/timeframe/timestamp keys; repeat imports do not duplicate rows.
- **Explicit database CLI:** `backend/tools/import_history.py`; no unauthenticated network ingestion endpoint and no schema creation during API startup.
- **Private transport:** `mt5/tools/sync_history_sftp.py` wraps OpenSSH `scp` with pinned known_hosts and key-only batch auth; operator manually provides verified server identity and a pre-existing private directory. No key provisioning or port changes are performed.
- **Tests:** schema, invalid quotes/rows, idempotent import, duplicated observations, max size and tick storage.

## Windows exporter

Prerequisites: Windows, local MT5 demo terminal, `MetaTrader5` Python package, actual broker symbol (suffix if present). Verify the installed platform and permissions before running.

```powershell
python -m pip install MetaTrader5
python mt5/tools/export_demo_history.py --symbol XAUUSD --timeframe M5 --count 500 --output C:\quantflow\xau_m5.json
python mt5/tools/export_demo_history.py --symbol XAUUSD --timeframe TICK --count 500 --output C:\quantflow\xau_ticks.json
```

One export contains at most 10,000 records; the importer enforces at most **3 MB** per file. TICK is a bounded 24-hour sample using MT5 `COPY_TICKS_ALL` and may not cover the whole day if count limits are reached. Rows with the same millisecond timestamp are consolidated in this initial implementation, so this is **not** a lossless high-frequency tick archive. Actual collection depends on broker history availability, terminal timezone and synchronization.

## Private Ubuntu PostgreSQL setup — manual only

**Do not run deployment commands against existing application databases.** Create a dedicated PostgreSQL database/user for QuantFlow after checking backups, permissions and resource usage. Configure DB URL via private environment (never commit it).

```bash
cd backend
python -m pip install -e ".[test,postgres]"
export QUANTFLOW_HISTORY_DATABASE_URL='postgresql+psycopg://quantflow_user:REDACTED@127.0.0.1:5432/quantflow_history'
python tools/import_history.py --init-schema
python tools/import_history.py --file /home/quantflow/private-history/xau_m5.json
```

The example URL is a placeholder. Never paste real passwords into screenshots or shared logs. Use a secured private environment file or secret store for real use. For no-server local tests use SQLite:

```bash
export QUANTFLOW_HISTORY_DATABASE_URL='sqlite:///./quantflow_dev_history.db'
python tools/import_history.py --init-schema
python tools/import_history.py --file /private/history.json
```

The schema initialization uses SQLAlchemy `create_all` for an **isolated new database only**. It is NOT a migration system; later schema changes require reviewed Alembic migrations and backups. Imported files are untrusted until verified; the exporter checks demo mode but the `source` string alone is not cryptographic proof.

## Secure file transfer — manually initiated

Preconditions: provision a restricted **non-root SSH user**, public-key authentication, and a private target directory with mode 0700. Verify the server SSH host fingerprint *out of band*, then pin it in your local `known_hosts`. Do not disable host key verification or copy live secrets. Use SFTP/SCP only over a private VPN or tightly controlled SSH; do not open additional public ports without an approved network design.

```powershell
python mt5/tools/sync_history_sftp.py --file C:\quantflow\xau_m5.json --host example.internal --user quantflow --key C:\Users\me\.ssh\id_ed25519 --known-hosts C:\Users\me\.ssh\known_hosts --remote-dir /home/quantflow/private-history
```

Then invoke the import CLI separately on Ubuntu as the restricted application user. No daemon, queue, key bootstrap, scheduled collection or automatic import is implemented by this PR. Uploaded files must not be under a public webroot or tracked in Git.

## Data-quality and storage limitations

- Imported rates are broker-specific, not consolidated spot volume. `real_volume` can be zero, and `tick_volume` means quote/activity count, not futures-traded units.
- H4/D1 candle boundaries may align to broker server timezone rather than UTC; do not assume all UTC bar opens are midnight or fixed UTC H4 boundaries.
- Current storage records **raw UTC datetime without full broker timezone/contract-history tracking**. Further data-quality checks, feed/source IDs, retention, partitioning and metadata are future work.
- Duplicate key policy: bars by symbol/timeframe/open timestamp; ticks by symbol/millisecond. This simplifies early storage, but can lose distinct same-millisecond ticks. Do not advertise it as a complete full-fidelity tick database.
- Existing `GET /api/v1/market/snapshot` still reads separately configured local latest-quote file. There are **no public historical query/ingestion endpoints** in this increment.
- No price feed is guaranteed fresh at all hours. Weekend/holidays are expected data gaps, not necessarily bugs.
- This importer does not persist a broker/account identifier. Keep data from different brokers in different DBs or defer mixed-feed ingestion until provenance keys are implemented.

## Remaining next increments

1. Validate actual Windows MT5 collector, bar/tick timestamp semantics, and sanitized test logs.
2. Add PostgreSQL migrations, historical metadata, feed identity, precise tick identifiers and safe query APIs after authentication.
3. Configure an approved job scheduler with secure transmission, bounded retries, read-only health monitoring and retention.
4. Add gap detection, session calendars, duplicate anomalies, source reconciliation and data replay before technical/AI inference.
5. Verify that no new or existing orders were created and that existing projects/ports/resources remained untouched.
