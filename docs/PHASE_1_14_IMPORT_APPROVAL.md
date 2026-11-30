# Phase 1.14 — Mandatory digest-bound import approval gate

**Status:** proposed code in a Draft PR, not operationally authorized. No live/demo orders, real imports, deployment, training or server changes.

## Purpose and scope

All existing history database mutations converge on `app.history_store.import_batch`. This lowest-level function now checks (1) SHA-256 of the **exact raw batch bytes**, (2) equality between those bytes and the validated `HistoryBatch`, and (3) an independent HMAC-SHA256 approval receipt before opening a database transaction. Both direct CLI paths and signed receiver/private spool reach this same gate. A signed transport manifest is NOT approval.

## Receipt contract (schema 1)

An independently provisioned private file named `<sha256>.approval.json` must be in `QUANTFLOW_IMPORT_APPROVAL_DIR`; the separate HMAC key path must be supplied through `QUANTFLOW_IMPORT_APPROVAL_KEY_FILE`. The receipt has exact keys: `schema_version:1`, `digest`, `symbol`, `timeframe`, `independent_utc_verified:true`, `historical_dst_verified:true`, `broker_sessions_verified:true`, `accepted_for_research:true`, `expires_at_utc` (explicit UTC future), and `signature`. Signature is lowercase hex HMAC-SHA256 over the remaining fields as compact sorted-key ASCII JSON. The key is 32–4096 bytes. The approval directory must not be a symlink; on POSIX the key must not be group/other-accessible and directory/receipt must not be group/other-writable.

**No production approval issuer or signing command is included.** An authorized independent evidence reviewer must verify genuine historical UTC, DST, broker-specific sessions and exceptions, data quality, provenance and rights before any approval could be issued. Self-asserted JSON or transport HMAC cannot substitute for review. Never sign the current November trial files.

## Failure behavior

Missing key/path/receipt, malformed or mismatched digest, tampered signature, expired approval, false evidence flags, changed raw bytes, or revoked receipt fails closed before DB mutation, including duplicate replay. Signed private inbox will mark a denied processing attempt failed (not a valid imported batch). Import is not made available over HTTP.

## Important limitations and review blockers

- Existing **legacy synthetic storage tests** deliberately mock the new approval/digest gates via the explicit `legacy_synthetic_import` fixture, because they test unrelated database mechanics with arbitrary placeholder digests. **These tests are NOT approval integration evidence**. `test_import_approval.py` exercises the real gate without mocks. Review should expand signed spool and PostgreSQL tests with genuine synthetic approval receipts before marking this PR ready.
- HMAC establishes possession of a private approval key, **not** the truth of independent broker evidence. Protect key custody and prevent a transport producer from obtaining it.
- There is no tamper-evident external approval ledger, reviewer identity/role separation, key rotation, or approval revocation history. A valid but stale approved receipt is still a governance risk until expiration; manual removal stops further imports.
- Approval receipts must never be stored in the repository. Existing history schema has no durable approval ID or receipt metadata, so historical provenance reporting remains incomplete.
- This implementation adds no historical UTC or DST verification; the current EET/EEST trial datasets remain unapproved and quarantined.

## Testing

Run from `backend`:

```powershell
python -m pytest -q --basetemp=.pytest_temp
```

GitHub CI uses ephemeral synthetic databases. Real PostgreSQL/Windows MT5 integration and real evidence acceptance are NOT authorized.

## Next steps

Review all importer entry points, run CI, extend unmocked signed-spool negative tests and independently audit receipt key permissions before PR can be considered ready. Explicit approval is required for any merge; merge alone never authorizes importing real data.
