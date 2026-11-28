"""Mock MT5 tests; the actual Windows terminal still requires manual testing."""
from datetime import datetime, timedelta, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.history_models import HistoryBatch


ROOT = Path(__file__).resolve().parents[2]
SPEC = spec_from_file_location(
    "export_demo_history", ROOT / "mt5" / "tools" / "export_demo_history.py"
)
MODULE = module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FakeMT5:
    ACCOUNT_TRADE_MODE_DEMO = 0
    TIMEFRAME_M5 = 5
    COPY_TICKS_ALL = 3

    def __init__(self, demo=True):
        self.demo = demo
        self.stopped = False

    def initialize(self):
        return True

    def shutdown(self):
        self.stopped = True

    def account_info(self):
        return SimpleNamespace(trade_mode=0 if self.demo else 1)

    def symbol_select(self, symbol, selected):
        return symbol == "XAUUSD" and selected

    def symbol_info(self, symbol):
        return SimpleNamespace(name=symbol)

    def copy_rates_from_pos(self, symbol, timeframe, offset, count):
        assert offset == 1
        now = datetime.now(timezone.utc)
        # Last fully finished M5 bar, aligned on UTC five-minute boundary.
        ts = int(now.timestamp() // 300) * 300 - 300
        return [{
            "time": ts, "open": 2500.0, "high": 2502.0,
            "low": 2499.0, "close": 2501.0,
            "tick_volume": 10, "spread": 20, "real_volume": 0,
        }]

    def copy_ticks_from(self, symbol, start, count, flags):
        assert flags == self.COPY_TICKS_ALL
        ms = int((datetime.now(timezone.utc) - timedelta(seconds=10)).timestamp()) * 1000
        return [{
            "time_msc": ms, "bid": 2500.0, "ask": 2500.2, "flags": 6,
        }]


def test_export_closed_bars_and_schema():
    fake = FakeMT5()
    result = MODULE.export_history(fake, "XAUUSD", "M5", 1)
    assert fake.stopped
    assert result["records"][0]["closed"] is True
    assert HistoryBatch.model_validate(result).timeframe == "M5"


def test_export_ticks_and_schema():
    fake = FakeMT5()
    result = MODULE.export_history(fake, "XAUUSD", "TICK", 1)
    assert fake.stopped
    assert HistoryBatch.model_validate(result).timeframe == "TICK"


def test_non_demo_is_rejected():
    fake = FakeMT5(demo=False)
    with pytest.raises(RuntimeError, match="DEMO"):
        MODULE.export_history(fake, "XAUUSD", "M5", 1)
    assert fake.stopped


@pytest.mark.parametrize("tf,count", [("M2", 1), ("M5", 0), ("M5", 10001)])
def test_bounded_request(tf, count):
    with pytest.raises(ValueError):
        MODULE.export_history(FakeMT5(), "XAUUSD", tf, count)
