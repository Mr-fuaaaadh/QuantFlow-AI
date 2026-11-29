# Phase 1.7 — Queue Recovery Hardening and Isolated PostgreSQL CI

**Scope:** Repository-only engineering hardening. No Windows MT5 connection, Ubuntu deployment, production database modification, trading execution, public API, background scheduler or credentials provisioning.

## Code hardening
- SQLite queue connections are explicitly closed after each operation, including exceptions.
- On a lease expiry, a job with at least the configured maximum number of claims is marked **FAILED** with `LEASE_RETRIES_EXHAUSTED`, rather than being claimable indefinitely.
- Only attempts below the configured limit can claim pending or expired jobs.
- SQLite claim/update uses `BEGIN IMMEDIATE`; a stale worker with an older claim attempt cannot acknowledge a newer worker's job.
- This is **not complete distributed fencing**: workers can still overlap during lease expiration. Keep the one-trusted-operator invariant until worker-token fencing and isolation are implemented.

## Test improvements
- Test expiration after the third crashed claim.
- Test that an earlier worker cannot mark a re-claimed job complete.
- New isolated GitHub Actions PostgreSQL 16 service runs the Alembic baseline against a **disposable** database named `quantflow_ci`, verifies import, duplicate-digest idempotence and differing broker-source rejection.
- Database test is gated behind `QUANTFLOW_TEST_POSTGRES_URL` and explicitly rejects non-local hosts and database names other than `quantflow_ci`. The ordinary pytest job skips the PostgreSQL-only case.

## Limitations and exit criteria
- PostgreSQL integration in CI is simulated with synthetic demo records. It does not prove actual Windows MT5 → Ubuntu synchronization, historical quality on broker data, remote SSH behavior, key management, process isolation, or server operating conditions.
- No scheduled collection, true exactly-once transport, nonce-ledger anti-replay protection, or source attestation.
- Do **not** merge until both standard pytest and PostgreSQL CI jobs pass and the migration behavior is reviewed.
