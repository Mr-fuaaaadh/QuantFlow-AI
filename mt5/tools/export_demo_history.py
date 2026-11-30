"""Bounded, read-only MT5 DEMO historical bar/tick exporter.

Run only on Windows with a demo MT5 terminal and MetaTrader5 installed.
Does not read credentials, send orders or change broker-side positions.

  python mt5/tools/export_demo_history.py --symbol XAUUSD --timeframe M5 --count 500 --output C:\\quantflow\\xau_m5.json
  python mt5/tools/export_demo_history.py --symbol XAUUSD --timeframe TICK --count 500 --output C:\\quantflow\\xau_ticks.json
"""
import argparse
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path


TIMEFRAMES = ("M1", "M5", "M15", "H1", "H4", "D1", "TICK")


def export_history(mt5, symbol: str, timeframe: str, count: int, *,
                   timestamp_policy: str = 'utc',
                   audit: list | None = None) -> dict:
    if timestamp_policy not in ("utc", "explicit-eet-eest-wall-clock"):
        raise ValueError("unapproved timestamp policy")
    if timeframe not in TIMEFRAMES or not 1 <= count <= 10000:
        raise ValueError("invalid timeframe or record count")
    if not mt5.initialize():
        raise RuntimeError("MT5 initialization failed")
    try:
        account = mt5.account_info()
        if account is None or account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
            raise RuntimeError("MT5 DEMO account required")
        if not mt5.symbol_select(symbol, True):
            raise RuntimeError("Broker symbol not available")
        info = mt5.symbol_info(symbol)
        if info is None or info.name != symbol:
            raise RuntimeError("Broker symbol mapping unavailable")
        now = datetime.now(timezone.utc)
        records = []
        if timeframe == "TICK":
            # Last 24h is a bounded research sample, not a complete historical dump.
            # copy_ticks_from returns in chronological order from the UTC start.
            ticks = mt5.copy_ticks_from(
                symbol, now - timedelta(days=1), count, mt5.COPY_TICKS_ALL
            )
            if ticks is None:
                raise RuntimeError("MT5 tick history unavailable")
            for tick in ticks:
                ms = int(tick["time_msc"])
                bid, ask = float(tick["bid"]), float(tick["ask"])
                if ms <= 0 or not math.isfinite(bid) or not math.isfinite(ask):
                    raise RuntimeError("Invalid tick from broker")
                records.append({
                    "time_utc": datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat(),
                    "time_msc": ms, "bid": bid, "ask": ask, "flags": int(tick["flags"]),
                })
            # Some feeds produce multiple changes within the same ms. Initial
            # storage retains one quote/millisecond; exporter removes duplicates.
            unique = {}
            for record in records:
                unique[record["time_msc"]] = record
            records = list(unique.values())
        else:
            # MT5 position 0 is the currently forming bar; start at 1 to avoid it.
            tf_value = getattr(mt5, "TIMEFRAME_" + timeframe)
            rates = mt5.copy_rates_from_pos(symbol, tf_value, 1, count)
            if rates is None:
                raise RuntimeError("MT5 bar history unavailable")
            for bar in rates:
                stamp = datetime.fromtimestamp(int(bar["time"]), tz=timezone.utc)
                records.append({
                    "time_utc": stamp.isoformat(), "open": float(bar["open"]),
                    "high": float(bar["high"]), "low": float(bar["low"]),
                    "close": float(bar["close"]),
                    "tick_volume": int(bar["tick_volume"]),
                    "spread_points": int(bar["spread"]), "real_volume": int(bar["real_volume"]),
                    "closed": True,
                })
        if not records:
            raise RuntimeError("No historical records returned by MT5")
        if len(records) > count:
            raise RuntimeError("MT5 returned more records than requested")
        records.sort(key=lambda x: x.get("time_msc", x["time_utc"]))
        if timestamp_policy == "explicit-eet-eest-wall-clock":
            from server_wall_time import correct_records
            records, evidence = correct_records(records, timeframe=timeframe)
            if audit is not None:
                audit.extend(evidence)
        if records[-1]["time_utc"] > now.isoformat():
            raise RuntimeError("Future-dated history")
        return {
            "schema_version": "1.0", "source": "mt5-demo",
            "broker_symbol": symbol, "timeframe": timeframe,
            "exported_at_utc": now.isoformat(), "records": records,
        }
    finally:
        mt5.shutdown()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--symbol", default="XAUUSD")
    p.add_argument("--timeframe", choices=TIMEFRAMES, default="M5")
    p.add_argument("--count", type=int, default=500)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--timestamp-policy", choices=("utc", "explicit-eet-eest-wall-clock"), default="utc")
    p.add_argument("--acknowledge-nonstandard-broker-clock", action="store_true")
    args = p.parse_args()
    if args.timestamp_policy != "utc" and not args.acknowledge_nonstandard_broker_clock:
        p.error("nonstandard broker wall clock requires explicit operator acknowledgement")
    import MetaTrader5 as mt5

    evidence = []
    payload = export_history(mt5, args.symbol, args.timeframe, args.count,
                             timestamp_policy=args.timestamp_policy, audit=evidence)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Never append different batch objects or include broker credentials.
    if evidence:
        # Keep private unaltered raw wall timestamps out of schema 1.0 and
        # preserve a separate local per-record audit for operator review.
        audit_path = args.output.with_name(args.output.name + ".timestamp-audit.json")
        if audit_path.exists() or args.output.exists():
            p.error("refusing to overwrite existing normalized history or audit")
        with audit_path.open("x", encoding="utf-8") as stream:
            json.dump({"policy": args.timestamp_policy, "records": evidence}, stream)
    args.output.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print("Exported", len(payload["records"]), args.symbol, args.timeframe, "records")


if __name__ == "__main__":
    main()
