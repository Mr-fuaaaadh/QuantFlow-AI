# Phase 1.5 — Signed Manual MT5 History Synchronization

> **Status:** Code-only incremental private synchronization workflow. Not continuous, not deployed,
> not broker-tested end-to-end, no market executions. Ubuntu, Docker, ports and existing services
> remain untouched. This is NOT Phase 1 completion.

## Security boundary

A Windows MT5 **DEMO** history exporter produces bounded JSON. A separately provisioned
private 32+ random-byte HMAC key signs a manifest describing the file's SHA-256,
size, symbol/timeframe, claimed broker source, UTC time and random nonce.

A receiver verifies the signature, expected broker label/source, recent timestamp,
exact file name/size, file digest and strict Pydantic history schema BEFORE importing.
It then invokes the existing quality preflight and source-bound idempotent SQL import.

**Not implemented:** key distribution/rotation, trusted hardware attestation, source
authentication at the broker, nonce-level replay registry, automatic scheduler,
SSH provisioning, atomic remote rename, continuous monitoring/alerts, local queue,
real MT5 or PostgreSQL integration tests. A forged origin is possible if a shared
HMAC key is stolen; treat the signing machine and key as trusted.

## Windows operator workflow

1. Use a real **DEMO** terminal, never a live account, and an actual broker symbol.
2. Provision a strong random 32+ byte HMAC secret file on both hosts **out of band**
   and protect its filesystem permissions. Never put it in the repo or transfer it
   alongside the batch.
3. Export JSON using the existing `mt5/tools/export_demo_history.py`, using a
   **unique filename for every export**.
4. Create a signed manifest:

```powershell
python mt5/tools/package_demo_history.py --file C:\quantflow\xau_m5_0001.json --key-file C:\private\quantflow.hmac --source-id broker_demo_A --broker-label "Broker A DEMO"
```

5. Use the existing pinned-host-key OpenSSH helper to upload the **data first**.
   Then upload its `xau_m5_0001.json.manifest.json` file **last** to the same
   restricted non-public inbox. The manifest signals that data transfer can be
   checked; it is *not* an atomic remote rename or a daemon.

```powershell
python mt5/tools/sync_history_sftp.py --file C:\quantflow\xau_m5_0001.json --host example.internal --user quantflow --key C:\Users\me\.ssh\id_ed25519 --known-hosts C:\Users\me\.ssh\known_hosts --remote-dir /home/quantflow/private-history
python mt5/tools/sync_history_sftp.py --file C:\quantflow\xau_m5_0001.json.manifest.json --host example.internal --user quantflow --key C:\Users\me\.ssh\id_ed25519 --known-hosts C:\Users\me\.ssh\known_hosts --remote-dir /home/quantflow/private-history
```

These examples are instructions, **not commands executed on either host**.

## Ubuntu manual verification and import

Use a **new isolated database** already initialized with Phase 1.4 Alembic
migration, and a private `QUANTFLOW_HISTORY_DATABASE_URL`. The operator must
ensure the inbox is accessible only to the dedicated QuantFlow service user.
Never use a webroot or a directory writable by an untrusted account.

```bash
cd backend
python tools/receive_signed_history.py \
  --file /home/quantflow/private-history/xau_m5_0001.json \
  --manifest /home/quantflow/private-history/xau_m5_0001.json.manifest.json \
  --key-file /home/quantflow/private-secret/quantflow.hmac \
  --source-id broker_demo_A \
  --broker-label "Broker A DEMO"
```

If any check fails, no import is performed. Reusing the same valid JSON batch
produces an idempotent database receipt, but **an attacker can replay an old
signed manifest within its validity window**. File digests prevent duplicate
observations rather than guaranteeing exactly-once transport. A dedicated
nonce ledger and durable anti-replay session protocol remain pending.

## Read-only receipt health

```bash
cd backend
python tools/sync_health.py --max-age-hours 24
```

Outputs `NO_IMPORTS`, `RECENT_RECEIPT`, `STALE_RECEIPTS`,
`SOURCE_CONFLICT`, or `CLOCK_SKEW`, plus latest receipt time and count.
This is **not** real-time market-feed health: weekends, market closures and
manual operation can create expected pauses. It does not start or schedule
collection; no API/UI or notification service is exposed.

## Testing and validation requirements

```bash
cd backend
python -m pip install -e ".[test]"
python -m pytest -q
```

Tests use local synthetic files and SQLite. A completed Phase 1 still requires
real Windows MT5 demo evidence, private Ubuntu SSH user/key tests, Postgres
integration, session-aware market calendars, queue/atomic delivery design,
key rotation and hardened file ownership. No demo or live orders exist.
