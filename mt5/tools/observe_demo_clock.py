"""Safe read-only MT5 DEMO clock observation (not proof of historic UTC).

No keys, account numbers, prices, trade operations, DB or server changes.
Samples current tick epoch against NTP-disciplined Windows UTC. No automatic
EET/EEST correction or approval is performed.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import time


def examine_tick(symbol: str, raw_seconds: int, observed_utc: datetime) -> dict:
    """Compute candidate offset/age diagnostics without silently re-dating ticks."""
    if observed_utc.tzinfo is None or observed_utc.utcoffset().total_seconds() != 0:
        raise ValueError("observed_utc must be timezone-aware UTC")
    if not isinstance(raw_seconds, int) or raw_seconds <= 0:
        raise ValueError("invalid tick epoch")
    diff = raw_seconds - observed_utc.timestamp()
    candidates = []
    for h in (0, 2, 3):
        estimated_age = observed_utc.timestamp() - (raw_seconds - h * 3600)
        candidates.append({
            "assumed_hours": h,
            "candidate_tick_age_seconds": round(estimated_age, 1),
            "plausibly_recent": 0 <= estimated_age <= 120,
        })
    return {
        "symbol": symbol,
        "raw_tick_epoch_seconds": raw_seconds,
        "raw_tick_as_utc": datetime.fromtimestamp(raw_seconds, tz=timezone.utc).isoformat(),
        "raw_minus_windows_utc_seconds": round(diff, 1),
        "candidates": candidates,
        "selected_policy": None,
        "independent_utc_verified": False,
    }


def observe(mt5, *, symbols: tuple[str, ...] = ("XAUUSD", "EURUSD"),
            clock=None) -> dict:
    """Read-only demo-only observation. Shutdown MT5 on every initialized path."""
    if clock is None:
        clock = lambda: datetime.now(timezone.utc)
    if not mt5.initialize():
        raise RuntimeError("MT5 terminal initialization failed")
    try:
        account = mt5.account_info()
        if account is None or account.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO:
            raise RuntimeError("MT5 DEMO account required")
        observations = []
        for symbol in symbols:
            # Only read existing symbols; symbol_select is unnecessary.
            info = mt5.symbol_info(symbol)
            tick = mt5.symbol_info_tick(symbol)
            observed_utc = clock()
            if info is None or getattr(info, "name", None) != symbol or tick is None:
                observations.append({"symbol": symbol, "status": "UNAVAILABLE"})
                continue
            try:
                record = examine_tick(symbol, int(tick.time), observed_utc)
            except (ValueError, OverflowError, OSError):
                observations.append({"symbol": symbol, "status": "INVALID_TIMESTAMP"})
                continue
            record["status"] = "OBSERVED_ONLY"
            record["windows_utc_at_read"] = observed_utc.isoformat()
            observations.append(record)
        return {
            "kind": "quantflow.mt5_demo_clock_observation",
            "schema_version": 1,
            "observations": observations,
            "windows_ntp_status_checked_by_tool": False,
            "historical_dst_policy_verified": False,
            "broker_session_schedule_verified": False,
            "independent_utc_verified": False,
            "accepted_for_research": False,
            "database_import_authorized": False,
            "approved_for_trading": False,
            "orders_sent": False,
            "writes_performed": False,
        }
    finally:
        mt5.shutdown()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbols", nargs="+", choices=("EURUSD", "XAUUSD"),
                        default=["XAUUSD", "EURUSD"])
    args = parser.parse_args()
    try:
        import MetaTrader5 as mt5
        result = observe(mt5, symbols=tuple(dict.fromkeys(args.symbols)))
    except (RuntimeError, ImportError):
        result = {
            "kind": "quantflow.mt5_demo_clock_observation",
            "status": "DEMO_TERMINAL_UNAVAILABLE",
            "independent_utc_verified": False,
            "database_import_authorized": False,
            "orders_sent": False,
            "writes_performed": False,
        }
        print(json.dumps(result, indent=2))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if all(r.get("status") == "OBSERVED_ONLY"
                    for r in result["observations"]) else 2


if __name__ == "__main__":
    raise SystemExit(main())
