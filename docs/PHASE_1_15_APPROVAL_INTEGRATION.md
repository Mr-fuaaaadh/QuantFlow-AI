# Phase 1.15 — Unmocked Import Gate Integration Verification

**Draft PR, synthetic-only. No real MT5 history import or research approval.**

Phase 1.14's shared database gate rejects history imports unless exact raw bytes match the SHA-256 digest and a separate, valid, unexpired, digest-bound HMAC approval receipt is present. Phase 1.15 tests this behavior **without monkeypatching either security function** through signed receiver, private spool, and disposable PostgreSQL paths.

## Added integration cases

- Signed transfer signature by itself cannot authorize database import.
- Signed receiver accepts an independently signed **synthetic test** approval, deduplicates a replay, and rejects a revoked receipt.
- Modified approval evidence and attempts to sign approval using the **transport** key are rejected.
- Private inbox marks unapproved signed batches terminal FAILED, records no history, and does not retry the denied evidence.
- Private inbox can process a synthetic signed batch only with a separate matching synthetic approval.
- PostgreSQL test uses only `localhost`/`127.0.0.1`, exact disposable `quantflow_ci` database, and checks denied/no-write, approved import, replay and revocation with the real gate.

## Run

Windows local (PostgreSQL case skipped without the dedicated isolated CI environment):

```powershell
cd C:\Users\USER\QuantFlow-AI\backend
python -m pytest -q --basetemp=.pytest_temp
```

CI PostgreSQL is explicitly limited to the ephemeral service; never set `QUANTFLOW_TEST_POSTGRES_URL` to an existing project database.

## Windows and Linux security scope

Linux test fixtures create private approval directories and mode-0600 key/receipt files; POSIX verifier enforces permissions. Windows uses its platform ACL model; the current verifier does **not** validate Windows ACLs. A separate security review is required before using real approval secrets on Windows. The tests do not claim otherwise.

## Remaining limitations

These tests prove enforcement behavior for synthetic inputs, **not** independent truth of broker timestamp/DST/holiday evidence. Phase 1.14 legacy storage tests still explicitly mock the security functions, and are not counted as real-gate integration evidence. Approval-key custody, receipt signing authority, race-free immutable evidence storage, independent broker evidence and operational Windows ACL verification remain unresolved. The original EURUSD/XAUUSD November 2026 trial batches remain unapproved. No deployment, merge, real database import, AI training, or trading is authorized by this PR.
