# QuantFlow AI — Market Data, Fundamental Analysis and News Specification

> Design document. Providers, licenses, API limits and integration compatibility must be verified before implementation.

## 1. Data-source principles
- Prefer official data; never confuse availability of a free website with permission for automated scraping.
- Every record stores `source_id`, `symbol_or_region`, `event_time_utc`, `published_at_utc`, `ingested_at_utc`, `vintage_id` if revised, `license` and `raw_hash`.
- Distinguish forecast vs actual vs previous vs revised. Forecast values may be missing or differ between vendors.
- Never revise historical backtest features with facts not available at historical decision time.
- Flag stale, missing, contradictory, extreme or late data. For ambiguous data use an explicit UNKNOWN state, not fabricated neutral/bullish.
- Macro/news queries must be reproducible for an `as_of` timestamp.

## 2. Market data and instruments
| Domain | Required fields | Initial source | Known limitations |
|---|---|---|---|
| FX/Gold quote | bid, ask, spread, size if given, UTC timestamp | MT5 terminal | Broker-dependent OTC market; not consolidated |
| OHLC candles | O/H/L/C, start/end UTC, volume, closed flag | MT5 | Broker feed differences, missing bars |
| Broker symbol rules | point, digits, tick size/value, contract size, min/max/step lot, stop/freeze, margin | MT5 symbol_info | Symbol aliases vary |
| Economic events | event ID, country/currency, time, forecast/prior/actual/revision, impact | MT5 calendar / official releases | Availability and tester support may vary |
| Rates and yields | policy rate, 2y/10y, real yields when available | Central banks, government, FRED | Different update cadence |
| Futures positioning | COT category, long/short, open interest, report date | CFTC | Weekly and delayed, not live FX order flow |
| News | title, body or licensed excerpt, publisher, published time, event tags | licensed provider / official source | API fees, terms, corrections |
| Futures order flow (later) | trade side, market depth, OI, futures basis | licensed exchange/vendor | Fees, instrument mapping, latency |
| Gold data (later) | ETF flows, official-sector demand, physical demand | WGC/other licensed feeds | Reporting delay and aggregates |

## 3. Fundamental coverage by economic region
- USD: Fed/FOMC, CPI, Core CPI, Core PCE, PPI, NFP, unemployment, wages, GDP, ISM PMIs, retail sales, Treasury yields, fiscal and funding risk.
- EUR: ECB, Eurozone HICP, core inflation, GDP, PMIs, German activity, energy exposure and bond spreads.
- GBP: BoE, CPI, pay growth, labor data, GDP, retail sales, gilt yields.
- JPY: BoJ policy, wages, inflation, yield spreads, intervention risk, current account.
- AUD: RBA, labor, CPI, GDP, Chinese demand, bulk commodities and risk appetite.
- NZD: RBNZ, GDP, employment, CPI, dairy exports and Chinese demand.
- CAD: BoC, CPI, employment, GDP, US conditions, crude oil.
- CHF: SNB, inflation, current account, safe-haven demand and intervention.
- XAUUSD: Fed and real US yields, dollar, crisis risk, physical/ETF/central-bank flows, event liquidity and futures positioning where licensed.

## 4. Economic releases and surprise methodology
Represent an event as:
- `event_id`, `release_time_utc`, `currency`, `indicator`, `units`.
- `expected`, `previous_reported`, `previous_revised`, `actual` and corresponding publication times.
- `impact`, `source_confidence`, `correction_status`, `retrieved_at`.

Standardized surprise, when enough reliable history exists:
`surprise_z = (actual - expectation) / historical_standard_deviation_of_surprises`.
Direction must be normalized by indicator semantics (e.g. lower unemployment may be positive for growth but policy implications are contextual). No surprise score when sample is too small, units mismatch or forecast unavailable.

Record market reactions at configurable post-release windows separately from the news feature itself to avoid circular labeling. Rate decisions must distinguish decision surprise, forward guidance, press-conference tone and current market pricing.

## 5. Central bank analysis
Collect policy decisions, statements, scheduled minutes, testimony, speeches and policy projections from official sources. Analyze:
1. Current rates and cross-currency rate differentials.
2. Expected rate path inferred from available market instruments, with explicit source.
3. Hawkish/dovish tone with quoted evidence and as-of time.
4. Changes from previous meeting, dissent and balance-sheet actions.
5. Price reaction, changes in yield expectations and confidence that analysis is current.

LLM narrative cannot substitute for official source content or exact numeric decisions.

## 6. News AI pipeline
`Source → Acquisition → Legal permission check → Timestamp normalization → Deduplication → Entity/region tagging → Event classification → Impact/novelty → Source-grounded NLP/LLM summary → Human-readable outlook → Research store`.

Priorities: scheduled macro > central bank emergency > geopolitical shocks > funding/banking stress > energy/supply shocks. Include cross-currency effects, price-in state, uncertainty and upcoming high-impact windows.

Avoid public web scraping of prohibited feeds, copying entire copyrighted articles and unsupported claims. Separate dated event facts from model interpretation. No aggressive auto-trading on headlines.

## 7. Institutional and intermarket research
- **Spot FX has no single public centralized order book.** Liquidity sweeps, tick volume, order blocks, FVG, stop clusters and so-called institutional footprints are hypotheses from broker prices, not confirmation of actual banks' orders.
- CFTC reports describe positions in regulated futures, delayed and categorized; align contract mappings and report dates.
- Genuine futures CVD/depth needs licensed trade/quote data; do not present OTC tick count as true traded volume.
- Track DXY, bond yields, real yields, equities, volatility indexes, crude oil, gold and selected macro spreads only with justified economic relevance.
- Correlations change across regimes and must be computed on aligned calendars and rolling windows.

## 8. Event-driven risk modes
Possible outputs: `NORMAL`, `PRE_EVENT_LOCK`, `RELEASE_VOLATILITY`, `POST_EVENT_COOLDOWN`, `UNSCHEDULED_EVENT_CAUTION`, `SOURCE_UNAVAILABLE`. The strategy/risk policy determines whether a new demo order is allowed; stale or unknown critical events default to WAIT for affected instruments. Do not use a single universal time lock for every event without calibration.

## 9. Reliable sources to evaluate
- https://www.federalreserve.gov/
- https://www.bls.gov/
- https://www.bea.gov/
- https://fred.stlouisfed.org/
- https://www.ecb.europa.eu/
- https://www.bankofengland.co.uk/
- https://www.boj.or.jp/en/
- https://www.rba.gov.au/
- https://www.rbnz.govt.nz/
- https://www.bankofcanada.ca/
- https://www.snb.ch/
- https://www.cftc.gov/
- https://www.cmegroup.com/
- https://www.gold.org/
- MT5 Economic Calendar API and selected broker feeds, subject to terminal and tester checks.

## 10. Acceptance tests
- A corrected CPI value must not appear in an as-of query before the correction's release time.
- Unknown forecast cannot generate numeric surprise score.
- Duplicate syndicated headlines should not count as multiple independent events.
- Timezone/DST edge cases preserve the right UTC instant.
- Stale pricing or missing critical calendar coverage triggers an explicit risk warning or WAIT.
- Every displayed news claim links to its source and publication time.
- Simulated futures depth unavailable must show UNKNOWN rather than fabricated institutional volume.
