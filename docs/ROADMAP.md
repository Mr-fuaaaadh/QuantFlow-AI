# Development Roadmap

| Phase | Goal | Exit condition |
|---|---|---|
| 0 | Repo foundation | API and fail-closed tests run; MQL5 scaffold compile evidence captured separately |
| 1 | MT5 demo data bridge | Demo terminal connection, symbol metadata, read-only candles/ticks, timestamps and quality tests |
| 2 | Technical baselines | Closed-bar structure, volatility, liquidity proxies, reproducible replay tests |
| 3 | Fundamentals | Official calendar/release data, surprise vs forecast, revisions and point-in-time correctness |
| 4 | Adaptive planning | Structure-derived protective SL, liquidity/volatility-derived TP, constrained sizing; no fixed RR |
| 5 | Independent risk control | Validations on fresh data, no duplicate orders, capped exposure and hard losses |
| 6 | Optional AI | ML baselines, out-of-sample tests, calibrated scores, source-aware financial NLP |
| 7 | Optional agents | Explainable consensus with disagreement and veto; AI cannot approve its own orders |
| 8 | Research validation | Walk-forward, stress tests, transaction costs and prolonged demo-only operation |

Maintain explicit human sign-off per PR. Never imply a simulated win rate guarantees future returns.
