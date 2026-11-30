# MetaQuotes-Demo: suspected server wall-clock offset (Windows acceptance)

**Observation, not proof of convention:** On 2026-11-30, Windows probe showed system UTC 03:47, both XAUUSD and EURUSD ticks approximately UTC+2 (tick fields were ~05:47); their M5 bar timestamps were also ~05:40. Official MT5 Python documentation describes UTC timestamps, so this discrepancy **does not establish** whether the terminal, environment, broker feed, or machine clock uses a non-standard convention.

## Safe behavior

- Default CLI and Python `export_history(...)` policy is **utc**. Future-dated bars are rejected, as before.
- Optional `explicit-eet-eest-wall-clock` assumes the raw MT5 Unix timestamp numerically represents an EET/EEST **wall clock**, rather than a true UTC instant. This option is **not automatically selected by server name**. It requires the operator to confirm the MetaQuotes-Demo time convention with independent evidence (e.g., controlled broker comparison) and pass a separate acknowledgement flag.
- The hypothesis maps local server wall time onto UTC using EU seasonal DST boundaries: last Sunday March and October, both at **01:00 UTC**. A nonexistent spring hour or repeated autumn hour is rejected as ambiguous, not guessed.
- Every raw timestamp and assumed offset is retained in `<output>.timestamp-audit.json` alongside normalized records in the existing strict 1.0 data schema. **Keep both artifacts private; do not commit, upload, or sign the audit sidecar as a history batch.**
- Tick `time_msc` is corrected consistently with UTC `time_utc`. Unknown policy, future after conversion, collisions and non-monotonic timestamps fail closed.
- For periods spanning DST changes, the policy applies per record, never one fixed offset for an entire export.

## Manual experiment — not yet verified by CI on a real terminal

After **independently verifying the broker clock convention**, on the Windows DEMO terminal:

```cmd
python mt5\tools\export_demo_history.py --symbol XAUUSD --timeframe M5 --count 500 --output data\xauusd_m5_eet_trial_001.json --timestamp-policy explicit-eet-eest-wall-clock --acknowledge-nonstandard-broker-clock
```

A second private file, `data\xauusd_m5_eet_trial_001.json.timestamp-audit.json`, preserves source stamps for review. Never add these private files to Git. The base `data/` directory is ignored in `.gitignore`.

**Do not automatically ingest the new export.** After inspecting source timestamps, broker UTC references, DST behavior and quality flags, manually approve any further data pipeline test. An export command success does not prove the normalized timestamps match actual market chronology.

If independent confirmation is not possible, **do not invoke opt-in normalization**; keep the existing fail-closed export and quarantine any earlier EURUSD export with suspect future timestamps.

## Known limitations

The EET/EEST model is deliberately a **hypothesis**, not a guaranteed MetaQuotes-Demo contract. It cannot distinguish a misconfigured Windows clock from a server shift, or prove historical broker DST policy. Historical DST exceptions, long-range market calendars and feed re-stamping require additional verified data. The audit sidecar is a local evidence artifact, not an authenticated provenance ledger and is not currently ingested into PostgreSQL. No server deployment or trading authorization.
