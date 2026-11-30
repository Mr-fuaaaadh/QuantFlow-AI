"""Explicit, untrusted EET/EEST wall-clock timestamp hypothesis for DEMO data.

Some demo feeds may expose a server-local wall clock encoded as a Unix epoch.
MT5's official Python API documents UTC timestamps: NEVER apply this model by
default. The operator must independently verify this feed's clock convention.
The model follows the EU DST rule and rejects ambiguous/missing wall times.
"""
from calendar import monthrange
from datetime import datetime, timedelta, timezone


def _last_sunday(year: int, month: int) -> int:
    last = monthrange(year, month)[1]
    day = datetime(year, month, last).weekday()
    return last - ((day + 1) % 7)


def _summer_at_utc(utc_dt: datetime) -> bool:
    year = utc_dt.year
    begin = datetime(year, 3, _last_sunday(year, 3), 1, tzinfo=timezone.utc)
    end = datetime(year, 10, _last_sunday(year, 10), 1, tzinfo=timezone.utc)
    return begin <= utc_dt < end


def normalize_server_wall_epoch(raw_epoch: float) -> tuple[float, int]:
    """Map hypothesized EET/EEST wall epoch to UTC; refuse DST ambiguity.

    E.g. 05:40 server wall-clock in November -> 03:40 UTC, but only if the
    broker convention was independently verified outside this algorithm.
    """
    if not isinstance(raw_epoch, (int, float)) or not 0 < raw_epoch < 4_102_444_800:
        raise ValueError("invalid raw broker timestamp")
    matches = []
    for hours in (2, 3):
        utc_epoch = raw_epoch - hours * 3600
        utc_dt = datetime.fromtimestamp(utc_epoch, timezone.utc)
        expected = 3 if _summer_at_utc(utc_dt) else 2
        if hours == expected:
            matches.append((utc_epoch, hours))
    if len(matches) != 1:
        raise ValueError("DST-ambiguous or nonexistent broker wall-clock time; manual review")
    return matches[0]


def correct_records(records: list[dict], *, timeframe: str):
    """Return new normalized rows and private provenance pairs; never mutate input."""
    corrected, evidence = [], []
    for row in records:
        raw = int(datetime.fromisoformat(row["time_utc"]).timestamp() * 1000) if timeframe == "TICK" else int(datetime.fromisoformat(row["time_utc"]).timestamp())
        normalized, hours = normalize_server_wall_epoch(raw / 1000 if timeframe == "TICK" else raw)
        item = dict(row)
        item["time_utc"] = datetime.fromtimestamp(normalized, timezone.utc).isoformat()
        if timeframe == "TICK":
            # Keep Pydantic Tick.time_msc consistent with corrected UTC.
            item["time_msc"] = int(row["time_msc"]) - hours * 3600 * 1000
            if abs(item["time_msc"] / 1000 - normalized) > 1.001:
                raise ValueError("raw tick millisecond time disagrees with timestamp")
        corrected.append(item)
        evidence.append({"raw_time_utc_interpretation": row["time_utc"],
                         "normalized_time_utc": item["time_utc"],
                         "assumed_offset_hours": hours})
    keys = [r["time_msc"] if timeframe == "TICK" else r["time_utc"] for r in corrected]
    if any(b <= a for a, b in zip(keys, keys[1:])):
        raise ValueError("normalization creates duplicate or non-monotonic timestamps")
    return corrected, evidence
