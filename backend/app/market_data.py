"""Phase 1 read-only market data contract and local snapshot reader.

No broker connections, credential handling, uploads or order APIs exist here.
The operator explicitly transfers MT5's exported JSONL file to a private
backend path. Public deployment requires authentication/review first.
"""
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_SNAPSHOT_BYTES = 5_000_000


class MarketSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1.0"]
    source: Literal["mt5-demo"]
    symbol: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    broker_symbol: str = Field(min_length=1, max_length=64)
    observed_at_utc: datetime
    collected_at_utc: datetime
    bid: float = Field(gt=0, allow_inf_nan=False)
    ask: float = Field(gt=0, allow_inf_nan=False)
    digits: int = Field(ge=0, le=12)
    point: float = Field(gt=0, allow_inf_nan=False)
    spread_points: float = Field(ge=0, allow_inf_nan=False)
    tick_size: float = Field(gt=0, allow_inf_nan=False)
    volume_min: float = Field(gt=0, allow_inf_nan=False)
    volume_max: float = Field(gt=0, allow_inf_nan=False)
    volume_step: float = Field(gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def check_snapshot(self):
        if self.observed_at_utc.tzinfo is None or self.collected_at_utc.tzinfo is None:
            raise ValueError("timestamps must be timezone-aware")
        if self.observed_at_utc.utcoffset() != timedelta(0) or self.collected_at_utc.utcoffset() != timedelta(0):
            raise ValueError("timestamps must be UTC")
        if self.ask < self.bid:
            raise ValueError("ask must be >= bid")
        if self.volume_max < self.volume_min:
            raise ValueError("volume_max must be >= volume_min")
        if self.collected_at_utc < self.observed_at_utc - timedelta(seconds=2):
            raise ValueError("collection time cannot precede quote observation")
        actual_spread = (self.ask - self.bid) / self.point
        if abs(actual_spread - self.spread_points) > max(0.11, actual_spread * 0.005):
            raise ValueError("spread_points inconsistent with bid/ask and point")
        return self


class SnapshotUnavailable(Exception):
    """No trustworthy local snapshot can be served."""


def read_latest_snapshot(symbol: str, *, now: datetime | None = None) -> MarketSnapshot:
    """Read a bounded private JSONL export. Reject missing, malformed or stale data."""
    file_path = os.environ.get("QUANTFLOW_MARKET_SNAPSHOT_FILE", "")
    if not file_path:
        raise SnapshotUnavailable("No snapshot file configured; demo terminal not connected")
    path = Path(file_path)
    try:
        if not path.is_file() or path.stat().st_size > MAX_SNAPSHOT_BYTES:
            raise SnapshotUnavailable("Snapshot export missing or larger than allowed limit")
        with path.open("r", encoding="utf-8") as f:
            lines = f.readlines()
        if not lines:
            raise SnapshotUnavailable("Snapshot export is empty")
        # Fail closed on a corrupted trailing entry instead of silently falling back.
        raw = json.loads(lines[-1])
        value = MarketSnapshot.model_validate(raw)
    except (OSError, UnicodeError, ValueError, TypeError, json.JSONDecodeError) as exc:
        raise SnapshotUnavailable("Snapshot file cannot be validated") from exc
    if value.symbol != symbol:
        raise SnapshotUnavailable("Latest snapshot belongs to a different symbol")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise SnapshotUnavailable("Current time must be timezone-aware")
    age = now - value.observed_at_utc
    if age.total_seconds() < -2 or age > timedelta(seconds=30):
        raise SnapshotUnavailable("Market data is stale or future-dated")
    if value.collected_at_utc > now + timedelta(seconds=2):
        raise SnapshotUnavailable("Collection timestamp is future-dated")
    return value
