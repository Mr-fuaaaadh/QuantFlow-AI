"""Validated read-only historical MT5 DEMO market data.

Batch records are evidence, not permission to trade. No credentials or orders.
"""
from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


def utc(value: datetime) -> bool:
    return value.tzinfo is not None and value.utcoffset() == timedelta(0)


class Bar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    time_utc: datetime
    open: float = Field(gt=0, allow_inf_nan=False)
    high: float = Field(gt=0, allow_inf_nan=False)
    low: float = Field(gt=0, allow_inf_nan=False)
    close: float = Field(gt=0, allow_inf_nan=False)
    tick_volume: int = Field(ge=0)
    spread_points: int = Field(ge=0)
    real_volume: int = Field(ge=0)
    closed: Literal[True]

    @model_validator(mode="after")
    def valid_ohlc(self):
        if not utc(self.time_utc):
            raise ValueError("bar timestamps must be timezone-aware UTC")
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("high inconsistent with OHLC")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("low inconsistent with OHLC")
        return self


class Tick(BaseModel):
    model_config = ConfigDict(extra="forbid")
    time_utc: datetime
    time_msc: int = Field(ge=0)
    bid: float = Field(gt=0, allow_inf_nan=False)
    ask: float = Field(gt=0, allow_inf_nan=False)
    flags: int = Field(ge=0)

    @model_validator(mode="after")
    def valid_tick(self):
        if not utc(self.time_utc):
            raise ValueError("tick timestamps must be timezone-aware UTC")
        if self.bid > self.ask:
            raise ValueError("ask below bid")
        # MT5 millisecond time is authoritative; tolerate 1s timestamp precision.
        if abs(self.time_msc / 1000 - self.time_utc.timestamp()) > 1.001:
            raise ValueError("millisecond epoch disagrees with UTC time")
        return self


class HistoryBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1.0"]
    source: Literal["mt5-demo"]
    broker_symbol: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    timeframe: Literal["M1", "M5", "M15", "H1", "H4", "D1", "TICK"]
    exported_at_utc: datetime
    records: list[Bar | Tick] = Field(min_length=1, max_length=10000)

    @model_validator(mode="after")
    def validate_batch(self):
        if not utc(self.exported_at_utc):
            raise ValueError("exported_at_utc must be timezone-aware UTC")
        is_ticks = self.timeframe == "TICK"
        if any(not isinstance(v, Tick if is_ticks else Bar) for v in self.records):
            raise ValueError("record type does not match timeframe")
        stamps = [x.time_msc if is_ticks else x.time_utc for x in self.records]
        if any(b <= a for a, b in zip(stamps, stamps[1:])):
            raise ValueError("records must be strictly increasing without duplicates")
        if self.records[-1].time_utc > self.exported_at_utc + timedelta(seconds=2):
            raise ValueError("records cannot extend beyond export time")
        if not is_ticks:
            minutes = {"M1": 1, "M5": 5, "M15": 15, "H1": 60, "H4": 240, "D1": 1440}[self.timeframe]
            # Align bars to UTC boundaries; D1/H4 MT5 broker boundaries may not align
            # to UTC, so enforce chronological order, not assumed UTC opens.
            if minutes <= 15 and any(
                int(x.time_utc.timestamp()) % (minutes * 60) != 0 for x in self.records
            ):
                raise ValueError("intraday bar open is not interval-aligned")
        return self
