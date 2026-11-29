# Phase 1.9 — Operator Evidence for Real DEMO MT5 → Ubuntu Acceptance

**Status: tooling only. No actual Windows/Ubuntu connection has been tested here.**
QuantFlow remains private, personal, **DEMO/read-only** research. Git merge is
not authorization to deploy, migrate databases, open ports, or submit trades.

## Acceptance evidence gates

| Gate | Operator action | Evidence required | State without real host test |
|---|---|---|---|
| W1 | Windows terminal DEMO-only probe | Redacted JSON: account_mode PASS, symbol(s) PASS | NOT VERIFIED |
| W2 | Export closed MT5 DEMO bars | Strict JSON, UTC times, count, actual broker suffix | NOT VERIFIED |
| T1 | Restricted pinned-host SSH upload | Review SSH fingerprint out of band; file + signed manifest in dedicated private inbox | NOT VERIFIED |
| U1 | Offline private-path readiness and signed-package preflight | All PASS; only dedicated QuantFlow resources | NOT VERIFIED |
| U2 | Explicit operator-only enqueue + process-once on migrated isolated PostgreSQL | Queue DONE and receipt inserted; no trading | NOT VERIFIED |
| U3 | Read-only imported batch acceptance | `schema_ok`, `source_ok`, `receipt_ok`, `status=PASS` | NOT VERIFIED |
| U4 | Exact file replay and tamper / stale rejection | One DB receipt per signed digest; bad input rejected | NOT VERIFIED |
| R1 | Backup/restore and non-interference with other services | Dedicated DB restore evidence; existing apps remain unchanged | NOT VERIFIED |

**Never mark a real-environment gate PASS from synthetic CI.**

## 1. Windows — DEMO terminal probe (read-only)

Install the Python MetaTrader5 package in your own Windows environment and use
an already running **DEMO** terminal. On the intended Windows PC:

```powershell
python mt5/tools/probe_demo_terminal.py --symbols XAUUSD EURUSD
```

The probe calls `initialize`, `account_info`, and `symbol_info` only.
It checks DEMO status before broker-symbol lookup and always calls `shutdown`
after initialization. It prints **no account number, login, password, broker
server name, balance, positions, quotes, or credential paths**. Symbols can
have broker suffixes (e.g. `XAUUSD.a`); pass the actual symbol if needed.
A failure exits 2. A PASS **does not mean an MT5 export or trade is validated**.

Then use the already-existing closed-bar exporter with a **unique file name**
and manually inspect the sanitized count/timezone only:

```powershell
python mt5/tools/export_demo_history.py --symbol XAUUSD --timeframe M5 --count 50 --output C:\quantflow\xau_m5_acceptance_0001.json
```

Sign and upload using `mt5/tools/sync_signed_history.py` only after SSH host
identity and private storage have been reviewed as in Phase 1.8 runbook.
**Do not send the HMAC key with the files.**

## 2. Ubuntu — manually approved private integration

The existing `docs/PHASE_1_INTEGRATION_READINESS.md` covers private paths,
read-only signature preflight, one-shot queue ingestion and failure handling.
Use only a dedicated non-root account and **fresh isolated Alembic PostgreSQL
database**, never an existing client application database. Do not install a
scheduler, modify firewall, Docker, Apache or Virtualmin or expose public APIs.
Collect sanitized proof of all steps first.

After a separately approved first import, the operator may run a SELECT-only
receipt verification:

```bash
cd backend
# QUANTFLOW_HISTORY_DATABASE_URL must already be held securely in environment
python tools/history_acceptance.py \
  --source-id broker_demo_A \
  --digest FULL_LOWERCASE_SHA256_OF_SIGNED_BATCH
```

This utility verifies the exact Alembic schema revision, the single
source-bound DB declaration, and matching import/ingestion receipt for a
specified SHA-256. It emits a redacted status/row count and never changes
database records. It **does not** prove genuine MT5 provenance, absence of
duplicate market records on other digests, or real-time feed freshness.

## 3. Negative acceptance and rollback

- Invalid demo mode / inaccessible MT5 terminal: probe must fail before any
  symbol/history work. Never disable demo-only checks.
- Bad signed HMAC, unexpected broker/source, stale manifest: preflight fails,
  no enqueue or import. Preserve the files for operator quarantine.
- Missing migration or wrong source: stop. Never stamp/drop/migrate another
  application's database.
- Database unavailable: bounded queue retry; no automatic background runner.
- Import replay: one SHA-256 receipt, no second insertion.
- If a real integration fails, **stop operator commands**, preserve private
  queue journal (`queue.sqlite3`, `-wal`, `-shm`), signed source files
  and isolated DB receipts, and review explicit backup/restore plan.
- Always compare other app/service baseline health before and after any
  separately approved manual test. Git changes here do not touch hosts.

## Remaining blockers

Real Windows DEMO terminal access, pinned SSH verification, actual isolated
PostgreSQL instance, full hostile-filesystem race protections, nonce replay
ledger, broker contract/timezone acceptance, key rotation, disaster restore,
continuous telemetry and scheduler are not addressed by these probes. No demo
orders or live orders are authorized. Phase 1 remains **not operationally
validated** until these gates have real, sanitized operator evidence.
