# Phase 1.13 — Session context and known unverified-batch quarantine

**Scope:** conservative local evidence review and import hardening. Feature branch and Draft PR only. No real broker order, import, migration, deployment or merge.

## Session evidence

The offline local acceptance report now includes a `session_context` for each gap. The classifications are:

- `WEEKEND_CLOSURE_PLAUSIBLE`: the interval spans a Saturday or Sunday. This is consistent with the normal FX trading week, but not proof of the exact MetaQuotes-Demo opening/closing hours.
- `XAUUSD_SESSION_OR_HOLIDAY_REVIEW`: non-weekend XAUUSD gap; possible scheduled pause or holiday, **not verified**.
- `UNEXPLAINED_WEEKDAY_GAP`: non-weekend EURUSD gap.
- `UNKNOWN_SYMBOL`: no session inference.

All cases retain the existing `REQUIRES_BROKER_SESSION_EVIDENCE` classification and `BAR_GAP` warnings. No gap is whitelisted, no research acceptance granted. The operator-provided MT5 Specification screenshots show ordinary broker weekday sessions, but do not establish historical Thanksgiving exceptions or the broker timezone/DST rule.

## Import hardening

Both operator CLI import paths now refuse a local history batch if a matching `<filename>.timestamp-audit.json` sidecar exists. This specifically quarantines the November 30, 2026 experimental EET/EEST-normalized XAUUSD/EURUSD batches **when the sidecars remain adjacent**. Symlinked batch paths are also rejected at this guard.

**Important remaining risk:** batch schema 1.0 does not contain authenticated timestamp-policy or approval provenance. A sidecar can be missing, renamed or separated from the file during signing/staging. Therefore absence of a sidecar is **not evidence of UTC verification**. Signed inbox and lower-level `import_batch` can still accept syntactically valid data without independent timestamp attestation. This is a partial defense, **not a complete fail-closed research authorization system**. Do not manually import or sign the trial files. Next required change: mandatory digest-bound operator-approved evidence receipt checked at **every** import entry point and before database mutation; tests must cover direct CLI, signed receiver, spool and lower-level store.

## Safe local check

From repository root with Python test dependencies installed:

```powershell
cd backend
python -m pytest -q
python tools/local_data_acceptance.py --file ../data/xauusd_m5_eet_trial_001.json --file ../data/eurusd_m5_eet_trial_001.json
```

The report remains read-only and `accepted_for_research=false`. Do not run `import_history.py`, `ingest_verified_history.py`, `receive_signed_history.py` or `private_inbox.py process-once` against unverified market data.

## Remaining gates

- Independent broker UTC and historical DST confirmation.
- Broker-specific November 26–30, 2026 holiday/session evidence for all three gaps.
- Complete import-authorization enforcement for all paths.
- Real Windows acceptance; isolated DB tests and deployment only after separate explicit authorization.

No execution approval, AI training, or research acceptance is implied.
