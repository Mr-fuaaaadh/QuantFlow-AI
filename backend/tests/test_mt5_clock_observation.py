"""Pure mocked tests for read-only MT5 DEMO clock observation."""
from datetime import datetime, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

import pytest


PATH = Path(__file__).resolve().parents[2] / "mt5" / "tools" / "observe_demo_clock.py"
spec = spec_from_file_location("observe_demo_clock", PATH)
module = module_from_spec(spec)
spec.loader.exec_module(module)
UTC = datetime(2026, 11, 30, 4, 12, 21, tzinfo=timezone.utc)


class Demo:
    ACCOUNT_TRADE_MODE_DEMO = 0

    def __init__(self, *, demo=True, missing=False):
        self.demo = demo
        self.missing = missing
        self.closed = False

    def initialize(self):
        return True

    def shutdown(self):
        self.closed = True

    def account_info(self):
        return SimpleNamespace(trade_mode=0 if self.demo else 1)

    def symbol_info(self, symbol):
        return None if self.missing else SimpleNamespace(name=symbol)

    def symbol_info_tick(self, symbol):
        return None if self.missing else SimpleNamespace(time=int(UTC.timestamp()) + 7200)

    def order_send(self, *args, **kwargs):
        raise AssertionError("order must never be sent")


def test_two_hour_candidate_is_not_verification():
    item = module.examine_tick("EURUSD", int(UTC.timestamp()) + 7200, UTC)
    assert item["raw_minus_windows_utc_seconds"] == 7200
    assert [c["plausibly_recent"] for c in item["candidates"]] == [False, True, False]
    assert item["selected_policy"] is None
    assert item["independent_utc_verified"] is False


def test_stale_candidate_does_not_pass():
    item = module.examine_tick("EURUSD", int(UTC.timestamp()) + 7000, UTC)
    assert all(not c["plausibly_recent"] for c in item["candidates"])


def test_demo_only_read_never_authorizes_import():
    fake = Demo()
    result = module.observe(fake, clock=lambda: UTC)
    assert fake.closed
    assert len(result["observations"]) == 2
    assert result["independent_utc_verified"] is False
    assert result["historical_dst_policy_verified"] is False
    assert result["database_import_authorized"] is False
    assert result["orders_sent"] is False


def test_live_account_rejected_even_if_ticks_exist():
    fake = Demo(demo=False)
    with pytest.raises(RuntimeError, match="DEMO"):
        module.observe(fake, clock=lambda: UTC)
    assert fake.closed


def test_missing_tick_is_not_extrapolated():
    fake = Demo(missing=True)
    result = module.observe(fake, clock=lambda: UTC)
    assert fake.closed
    assert result["observations"][0]["status"] == "UNAVAILABLE"
    assert result["accepted_for_research"] is False


def test_naive_time_rejected():
    with pytest.raises(ValueError, match="UTC"):
        module.examine_tick("EURUSD", int(UTC.timestamp()), UTC.replace(tzinfo=None))


def test_invalid_tick_timestamp_rejected():
    with pytest.raises(ValueError, match="invalid"):
        module.examine_tick("EURUSD", -5, UTC)
