"""Export one MT5 DEMO quote as JSONL. Run on Windows where MT5 is installed.

Install MetaTrader5 package on the Windows host separately. This tool never
requests an order, modifies positions or persists broker credentials.

Example:
  python export_demo_snapshot.py --symbol XAUUSD --output C:\\quantflow\\snapshots.jsonl
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def collect_demo_quote(mt5, symbol: str) -> dict:
    """Accept an injected MT5 client for deterministic unit tests."""
    if not mt5.initialize():
        raise RuntimeError("MT5 terminal unavailable; check local demo terminal")
    try:
        account = mt5.account_info()
        if account is None or account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
            raise RuntimeError("Only DEMO MT5 accounts are allowed")
        if not mt5.symbol_select(symbol, True):
            raise RuntimeError("Requested symbol is not available")
        info = mt5.symbol_info(symbol)
        tick = mt5.symbol_info_tick(symbol)
        if info is None or tick is None or tick.time <= 0:
            raise RuntimeError("Symbol metadata or tick unavailable")
        observed = datetime.fromtimestamp(
            tick.time_msc / 1000 if getattr(tick, "time_msc", 0) else tick.time,
            tz=timezone.utc,
        )
        now = datetime.now(timezone.utc)
        bid, ask, point = float(tick.bid), float(tick.ask), float(info.point)
        if bid <= 0 or ask < bid or point <= 0 or observed > now:
            raise RuntimeError("Invalid quote or future-dated tick")
        snapshot = {
            "schema_version": "1.0",
            "source": "mt5-demo",
            "symbol": symbol,
            "broker_symbol": info.name,
            "observed_at_utc": observed.isoformat(),
            "collected_at_utc": now.isoformat(),
            "bid": bid,
            "ask": ask,
            "digits": int(info.digits),
            "point": point,
            "spread_points": (ask - bid) / point,
            "tick_size": float(info.trade_tick_size),
            "volume_min": float(info.volume_min),
            "volume_max": float(info.volume_max),
            "volume_step": float(info.volume_step),
        }
        # Additional validation and expiry enforcement happen in the backend.
        return snapshot
    finally:
        mt5.shutdown()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="XAUUSD", help="Actual broker symbol including any suffix")
    parser.add_argument("--output", type=Path, required=True, help="Local private JSONL output file")
    args = parser.parse_args()
    import MetaTrader5 as mt5  # noqa: PLC0415 - Windows-only optional dependency

    result = collect_demo_quote(mt5, args.symbol)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("a", encoding="utf-8") as f:
        f.write(json.dumps(result, separators=(",", ":")) + "\n")
    print("Read-only DEMO quote exported:", args.symbol, result["observed_at_utc"])


if __name__ == "__main__":
    main()
