"""Read-only Windows MT5 DEMO acceptance probe (no export and no orders).

Connects to the operator's already running terminal only after explicit CLI
invocation. Output is a redacted, bounded JSON checklist: no account login,
server name, balance, positions, orders, quotes, credentials or paths.
"""
import argparse
import json
from datetime import datetime, timezone

ALLOWED = {"XAUUSD", "EURUSD"}


def probe(mt5, *, symbols: tuple[str, ...], now: datetime | None = None) -> dict:
    if not symbols or len(symbols) > 2 or len(set(symbols)) != len(symbols):
        raise ValueError("select one or two unique symbols")
    if any(not s or len(s) > 64 for s in symbols):
        raise ValueError("invalid symbol")
    result = {
        "kind": "quantflow.mt5_demo_probe",
        "schema_version": 1,
        "checked_at_utc": (now or datetime.now(timezone.utc)).isoformat(),
        "terminal_initialized": False,
        "demo_account": False,
        "checks": [],
        "orders_sent": False,
        "approved_for_trading": False,
    }
    if not mt5.initialize():
        result["checks"].append({"check": "terminal", "status": "FAIL"})
        return result
    result["terminal_initialized"] = True
    try:
        account = mt5.account_info()
        demo = account is not None and getattr(account, "trade_mode", None) == mt5.ACCOUNT_TRADE_MODE_DEMO
        result["demo_account"] = bool(demo)
        result["checks"].append({"check": "account_mode", "status": "PASS" if demo else "FAIL"})
        if not demo:
            # Fail closed: do not access quotes, history or symbol metadata.
            return result
        for symbol in symbols:
            meta = mt5.symbol_info(symbol)
            ok = meta is not None and getattr(meta, "name", None) == symbol
            result["checks"].append({
                "check": "symbol",
                "symbol": symbol,
                "status": "PASS" if ok else "FAIL",
            })
        return result
    finally:
        mt5.shutdown()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbols", nargs="+", default=["XAUUSD", "EURUSD"])
    args = parser.parse_args()
    if not args.symbols or len(args.symbols) > 2:
        parser.error("one or two symbols only")
    import MetaTrader5 as mt5

    report = probe(mt5, symbols=tuple(args.symbols))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["demo_account"] and all(x["status"] == "PASS" for x in report["checks"]) else 2


if __name__ == "__main__":
    raise SystemExit(main())
