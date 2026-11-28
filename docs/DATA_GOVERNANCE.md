# Data Governance, Provenance and Licensing

## Principles
Only collect data legally permitted by the provider. A public website is not automatic permission to scrape or archive it. Respect API rate limits, content reuse rights, retention limits and deletion obligations.

## Data tiers
1. **Observed broker data:** bid/ask, candles, quote timestamps and tick volume; broker-specific OTC data.
2. **Official economic facts:** central bank decisions, CPI, jobs, GDP and fiscal data with release/vintage times.
3. **Licensed external datasets:** futures positioning, market depth, vendor news; verify permissions and contracts.
4. **Derived research:** technical features, macro surprises, model embeddings, scenarios and decisions.
5. **Sensitive operational data:** credentials, account IDs, balances, trades; avoid storage except where strictly necessary and authorized.

## Mandatory lineage
For a record: `source`, `provider_reference`, `observed_at_utc`, `published_at_utc`, `ingested_at_utc`, `as_of_utc`, `revision_version`, `rights_class`, `quality_flags`, `record_hash` as applicable. Treat missing publish time as uncertain; never infer an earlier release to make backtests appear prescient.

## Revision-aware fundamentals
Keep both the original number and each correction/revision as separately available vintages. Historical feature queries must use only the version available at decision timestamp. Forecasts are vendor-specific; missing forecasts cannot be silently replaced with actual values.

## Data-quality states
`VALID`, `LATE`, `STALE`, `GAPPED`, `DUPLICATED`, `SOURCE_CONFLICT`, `MISSING`, `UNLICENSED`, `UNKNOWN`. Critical faults block trade proposals, trigger risk warning or WAIT.

## Institutional labeling
COT is delayed futures positioning; MT5 broker tick-volume is **not** centralized traded volume, order flow, true volume delta or private interbank bank activity. Price-derived accumulation/order-block narratives must be marked as inferences/proxies.

## Security and retention
Exclude datasets, private broker exports, credentials and licensed content from Git. Use access control, encryption when appropriate, encrypted backups, audit trails, retention schedules, vendor deletion requests and test fixtures built from licensed or synthetic data.

## Acceptance
As-of queries cannot access future revisions; source licensing status controls ingestion; invalid timestamps/units fail data validation; operator can trace every research claim to a source and vintage. See [DATA_FUNDAMENTALS_NEWS](DATA_FUNDAMENTALS_NEWS.md).
