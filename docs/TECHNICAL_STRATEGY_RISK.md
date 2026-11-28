# QuantFlow AI — Technical Analysis, Strategy Selection and Adaptive Risk Specification

> Proposed rules; numerical defaults are research assumptions until approved and independently validated.

## 1. Core principle
Technical evidence, macro context and market microstructure proxies inform a **trade hypothesis**. A hypothesis is not an instruction to send an order. Entries should wait for explicit confirmation; `WAIT` is valid. SL/TP and risk/reward must follow market structure and liquidity, **not fixed distances or forced reward multiples**.

## 2. Timeframes and market regime
Suggested hierarchy: W1/D1 major context; H4/H1 direction and key levels; M15 setup; M5 closed-bar trigger. M1 only when research shows value. Detect trend/range, high/low volatility, event shock, illiquidity and transition/unknown. Use closed bars for pivot recognition with confirmed lookback/lookforward; delayed structural confirmation must be logged, never backdated as a signal.

## 3. Technical research modules
- Swing highs/lows, HH/HL/LH/LL, BOS, CHoCH, MSS with objective swing definitions.
- Previous day/week open/high/low/close, session opens, session highs/lows and weekend gaps.
- Liquidity-proxy clusters: equal highs/lows within volatility-adjusted tolerance; sweep and reclaim; stop-run hypotheses with no institutional-certainty language.
- Order blocks, breaker blocks and mitigations with exact candle selection, invalidation and expiration rules.
- Fair value gaps with gap geometry, fill status, minimum displacement and expiry.
- Structure retests, breakout quality, rejected excursions, trend continuation and range fades.
- ATR, rolling volatility, spread percentile, ADX/EMA, optional momentum/volume features and statistical z-scores.
- Broker tick-volume ratios **not** true consolidated FX volume. Real futures order flow only with appropriate feeds.
- Spread, market-open constraints, stop/freeze distance and symbol tick rules are mandatory executable context.

## 4. Strategy catalog
| Strategy | Eligible regime | Required evidence | Reject when |
|---|---|---|---|
| Liquidity sweep reversal | Reversal/range boundary | Sweep + reclaim + structure shift + retest | Trend shock, failed reclaim |
| BOS + order block retest | Directional or reversal transition | Confirmed BOS + valid zone + retest | Zone invalidated |
| Breakout + retest | Compression then expansion | Closed-break and retest with costs | False-break risk, event lock |
| Trend continuation | Strong trend | HTF alignment, pullback and M5 confirmation | Excessive extension |
| Range mean reversion | Established range | Stable boundary + adverse move reclaim | Emerging trend/volatility break |
| Macro directional swing (later) | Persistent policy divergence | Dated macro thesis + H4/D1 trigger | New contradictory release |

Multiple mutually contradictory strategies cannot trade a single market simultaneously without portfolio-aware conflict arbitration.

## 5. Trade proposal algorithm
1. Validate demo mode, feed freshness, spread, instrument metadata and session/event eligibility.
2. Determine supported macro and intermarket outlook with uncertainty.
3. Determine technical regime and viable strategy.
4. Identify trigger and setup invalidation location from structure, not predetermined pip count.
5. Calculate protective SL including spread, volatility buffer and minimum broker stop distance.
6. Identify liquidity/structure TP candidates; estimate reachable targets and all-in costs.
7. Calculate actual risk and net reward in account currency, including commission/slippage assumptions.
8. Select position volume from allowed monetary risk using actual symbol tick size/tick value, volume steps and margins, with currency-conversion care.
9. Reject if zero/invalid SL or target, unsupported fills, poor net opportunity, risk cap violation, high-impact event risk or insufficient evidence.
10. Produce advisory `BUY`/`SELL`/`WAIT` with expiry and evidence; authorized demo execution is a separate future milestone.

## 6. Stop-loss design
For BUY: below the strategy-specific structural invalidation anchor (swing low / sweep extreme / validated demand boundary) plus a volatility-aware buffer; SELL: above symmetric invalidation. Also consider spread dynamics, broker minimum stop/freeze constraints and adverse gap exposure. Stop cannot be computed reliably from ATR alone. Do **not** make stop arbitrarily tighter just to fabricate higher R:R.

Example (hypothetical):
- Entry 2650.0; structure invalidation 2644.0; buffer 1.0 → SL 2643.0.
- A target at 2668.0 gives *gross* R:R = 18/7 ≈ 2.57 before costs. If genuine next structure target were 2657.0, actual gross R:R would be 7/7 = 1.0; **do not move TP or SL solely to display 1:3**.
- If setup is unsuitable after costs and risk constraints → WAIT.

## 7. Take-profit design
Rank opposing-side liquidity, next valid pivot, previous day/week levels, higher timeframe zones and measured structure extensions. Multiple partial targets only when coherent with order-volume restrictions, position tracking and evidence. Before changing an open TP, require new supporting structure and ensure the change does not override exit safety. Targets can move with market conditions under a logged, deterministic policy; never disguise losses as unbounded risk.

## 8. Risk/reward and unit economics
Gross `R = |entry - SL|`, gross `RR = |TP - entry| / R` for price-linear quotes; actual monetary risk and reward must be calculated using symbol contract specifications, currency conversion, tick value, expected spread, commission and slippage. Required return edge cannot be inferred from headline R:R alone. Evaluate expected value with observed out-of-sample hit rate, fat tails and execution costs; reject unknown or negative-edge proposals.

## 9. Trade lifecycle
`CANDIDATE → VALIDATED → WAIT/REJECTED → (future DEMO: APPROVED → SUBMITTED → FILLED → MANAGED → CLOSED)`. Also handle canceled, rejected, partial fill, disconnect, stale signal and broker-stop failure transitions.
For open positions, monitor:
- structure invalidation and conflicting fresh evidence;
- volatility, news and spread regime;
- confirmed trailing milestones and safe stop direction;
- partial exits and broker volume constraints;
- realized/unrealized risk across correlated instruments.
Protective SL stays broker-side and safe if AI backend is offline. A trailing stop can move only in the loss-reducing direction relative to the previous SL unless explicitly approved for a different operation that does not raise accepted initial risk.

## 10. Risk guardian — independent deterministic veto
At minimum:
- Demo-only account guard, trading disabled by default, allowlist and per-symbol restrictions.
- Per-trade equity risk, aggregate position risk, realized daily loss lock, static maximum drawdown and open-exposure cap.
- Spread ceiling based on symbol/regime, data freshness SLA, calendar event lock, margin/free-margin and max order size.
- No duplicate position requests: stable idempotency key, order/fill reconciliation and cooldown.
- Correlation/concentration across pairs (e.g. USD exposure from EURUSD and GBPUSD simultaneously).
- Broker min/max volume, volume step, tick size, stops/freeze, filling mode, maximum slippage.
- No martingale, grid, averaging down or widening stops to increase initial risk.
- A hard fail-closed result if critical inputs or order permissions are absent.

**Suggested research risk configuration (not applied):** 0.5% per trade, 1.5% aggregate risk, 2% internal daily loss lock; challenge-style caps only if relevant to the actual environment. Risk policy must set broker-timezone reset and treatment of equity drawdown carefully.

## 11. Independent test cases
1. Price gaps through stop, slippage increases realized losses beyond budget; system logs this honestly.
2. A higher volatility regime creates a wider structural stop and smaller position, without breaching budget.
3. Broker's minimum volume makes position exceed allowed risk → reject.
4. Missing or stale news during an active critical event → no new entry.
5. Buy-side SL above entry, sell-side SL below entry → reject.
6. Duplicate network retries cannot create duplicate orders.
7. Open trades protected when Python or network is unavailable.
8. Risk guardian rejects otherwise strong AI consensus when total exposure is too high.
9. Backtest uses only confirmed, **historically available** structure pivots and release vintages.
10. No inferred bank-order visibility from broker tick volume.

## 12. Success measures
Signal precision alone is inadequate. Report opportunity coverage, abstention rate, drawdown, realized and expected R, net expectancy, Sharpe/Sortino with caveats, cost sensitivity, position concentration, slippage, parameter stability, and false-break performance by regime. Compare against the simplest suitable baseline and include confidence intervals, not just a single-period best result.
