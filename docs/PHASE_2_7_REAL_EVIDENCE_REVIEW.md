# Phase 2.7 — Real Evidence Review (Read-Only)

**Implemented in this draft PR:** a deterministic, read-only inventory and outstanding-evidence checklist. **Not implemented or authorized:** obtaining real evidence automatically, validating evidence authenticity, selecting UTC/DST conversions, approving historical data, importing into PostgreSQL, training models or executing broker orders.

## Objective / existing evidence

Phase 1.18 recorded three candidate UTC M5 gaps in prior **local-only, unapproved** MetaQuotes-Demo history, derived under an unverified EET/EEST hypothesis:

| Symbol | Previous candidate UTC open | Next candidate UTC open | Minutes |
|---|---|---|---:|
| XAUUSD | 2026-11-26 19:25 | 2026-11-26 23:00 | 215 |
| XAUUSD | 2026-11-27 19:40 | 2026-11-29 23:00 | 3080 |
| EURUSD | 2026-11-27 21:55 | 2026-11-29 22:00 | 2885 |

These are **unverified candidate boundaries**, not independently authenticated UTC timestamps. The observed MT5-versus-UTC +7200-second difference and December 1 chart screenshots are **preliminary observations**, not proof of how November bar/tick epochs or daylight-saving time were encoded.

## Implemented inputs / output

\`app.real_evidence_review.review_real_evidence\` accepts optional **already redacted** Phase 1.19 \`inventory_evidence\` result and optional Phase 2.6 \`CandleAlignmentAudit\` objects. With no operator inputs, it produces an immediately useful static checklist based on Phase 1.18's recorded gaps. All processing is in memory.

- For each EURUSD/XAUUSD source evidence category (broker epoch convention, historical DST, historical symbol sessions, gap-boundary corroboration) a status of \`NOT_SUBMITTED\`, \`DIGEST_MATCH_ONLY\` or \`DIGEST_MISMATCH\` is reported. A matched SHA-256 **does not verify evidence authenticity or its claims**.
- Identical closed M5 candles in a reference audit remain \`COMPARISON_ONLY_UNVERIFIED\`, never proof of broker UTC correctness. Missing or flagged reference reports are noted. Multiple reports for one symbol require explicit review rather than silently choosing a favorable result.
- The three historical candidate gaps remain \`UNRESOLVED\` **regardless of metadata/hash matches**. Nothing automatically labels weekends or holidays as accepted closures.
- \`RealEvidenceReview\` includes redacted \`next_actions\`, findings and always \`EVIDENCE_PENDING\`. Fields \`independent_utc_verified\`, \`historical_dst_verified\`, \`broker_sessions_verified\`, \`accepted_for_research\`, \`database_import_authorized\`, \`training_authorized\`, \`execution_allowed\` and \`writes_performed\` are always **false**.

The review rejects malformed Phase 1.19 summaries, contradictory digest flags and attempted forged approval booleans. It reports only symbol, public candidate boundaries and abstract coverage states: **no private paths, evidence filenames, provider IDs, source text, screenshots, account details or credentials**.

## Operator workflow on Windows

From an activated virtual environment **already in** \`C:\Users\USER\QuantFlow-AI\backend\`:

\`\`\`powershell
python tools/review_phase_2_7_evidence.py
python tools/run_tests.py
\`\`\`

To include an **existing, private** Phase 1.19 manifest, only if already retained outside Git:

\`\`\`powershell
python tools/review_phase_2_7_evidence.py --manifest "C:\private-evidence\manifest.json"
\`\`\`

The command reads the manifest and local evidence files through Phase 1.19's bounded, symlink/path-traversal-resistant read-only inventory, then prints **only a redacted JSON summary**. Invalid private input returns exit code 2 and the generic \`EVIDENCE_REVIEW_INPUT_INVALID\` (never the filename or path). Exit 0 means **the report was generated**, not that data passed verification. **No manifest or private dataset needs to be uploaded to GitHub or to this chat**. The CLI does not accept raw chart CSVs or use TradingView's licensed market data.

## What a human must independently establish

1. **Broker timestamp convention:** dated MetaQuotes-Demo documentation and independent time/event corroboration linking original MT5 raw tick/bar epochs to UTC; evaluate multiple captured moments.
2. **Historical timezone/DST:** original broker rule and transitions covering the November 2026 observations; do not assume a constant +2h.
3. **Broker-specific sessions:** dated MetaQuotes-Demo XAUUSD and EURUSD opening/closing/holiday exceptions for 26–29 November 2026, including timezone definition.
4. **Every candidate gap:** exact source- and symbol-matched evidence linking both boundaries to verified closures, missing bars or normalization errors. Contradictions remain pending.
5. **Rights, provenance and independent review:** identify source ownership, permissible use and retention. A TradingView \`ICE — Indicative\` screenshot can support manual comparison, not automatically grant an export, ingestion, training or historical-timezone right.

All evidence and approval decisions must be reviewed and retained privately with source/date and reviewer sign-off. Separate explicit approval is needed for each future research import or offline training experiment. Existing independent risk veto and demo-only constraints remain unchanged.

## Testing, limitations and dependencies

Synthetic tests in \`backend/tests/test_phase_2_7_real_evidence_review.py\` exercise previous known-gap preservation, misleading digest matches, mismatched metadata, fake approvals, comparator results and redacted CLI output. CI and local Windows testing must be independently observed for this PR; no results are presumed. **No real MetaQuotes-Demo history was examined during this code change.**

See [Phase 1.18 history review](PHASE_1_18_MT5_EVIDENCE_REVIEW.md), [Phase 1.19 offline evidence inventory](PHASE_1_19_INDEPENDENT_EVIDENCE.md), [Phase 2.5 provenance readiness](PHASE_2_5_PROVENANCE_READINESS.md), [Phase 2.6 candle alignment audit](PHASE_2_6_CANDLE_ALIGNMENT_AUDIT.md), [Data Governance](DATA_GOVERNANCE.md), [Testing](TESTING_GUIDE.md) and [Model Governance](MODEL_GOVERNANCE.md).
