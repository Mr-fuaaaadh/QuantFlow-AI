"""SQLAlchemy storage for imported demo-market history.

Operator runs explicit schema initialization and imports against isolated DB.
Duplicate rows are ignored. The DB never provides broker order permissions.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import BigInteger, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.history_models import Bar, HistoryBatch, Tick

MAX_BATCH_BYTES = 3_000_000


class Base(DeclarativeBase):
    pass


class ImportBatch(Base):
    __tablename__ = "mt5_history_imports"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(64))
    timeframe: Mapped[str] = mapped_column(String(8))
    inserted: Mapped[int] = mapped_column(Integer)
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class StoredBar(Base):
    __tablename__ = "mt5_history_bars"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(64), index=True)
    timeframe: Mapped[str] = mapped_column(String(8))
    time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    open: Mapped[float] = mapped_column(Float)
    high: Mapped[float] = mapped_column(Float)
    low: Mapped[float] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)
    tick_volume: Mapped[int] = mapped_column(BigInteger)
    spread_points: Mapped[int] = mapped_column(Integer)
    real_volume: Mapped[int] = mapped_column(BigInteger)
    __table_args__ = (UniqueConstraint("symbol", "timeframe", "time_utc"),)


class StoredTick(Base):
    __tablename__ = "mt5_history_ticks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(64), index=True)
    time_msc: Mapped[int] = mapped_column(BigInteger)
    time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    bid: Mapped[float] = mapped_column(Float)
    ask: Mapped[float] = mapped_column(Float)
    flags: Mapped[int] = mapped_column(Integer)
    __table_args__ = (UniqueConstraint("symbol", "time_msc"),)


def initialize_schema(engine):
    """Explicit admin-only operation; never invoked by HTTP or auto-start."""
    Base.metadata.create_all(engine)


def import_batch(engine, batch: HistoryBatch, *, digest: str) -> dict:
    """Atomic, idempotent file-level import, including overlapping batches."""
    with Session(engine) as session:
        with session.begin():
            if session.get(ImportBatch, digest) is not None:
                return {"inserted": 0, "already_imported": True}
            inserted = 0
            for record in batch.records:
                if isinstance(record, Bar):
                    existing = session.scalar(select(StoredBar.id).where(
                        StoredBar.symbol == batch.broker_symbol,
                        StoredBar.timeframe == batch.timeframe,
                        StoredBar.time_utc == record.time_utc,
                    ))
                    if existing is not None:
                        continue
                    session.add(StoredBar(
                        symbol=batch.broker_symbol, timeframe=batch.timeframe,
                        time_utc=record.time_utc, open=record.open, high=record.high,
                        low=record.low, close=record.close, tick_volume=record.tick_volume,
                        spread_points=record.spread_points, real_volume=record.real_volume,
                    ))
                else:
                    existing = session.scalar(select(StoredTick.id).where(
                        StoredTick.symbol == batch.broker_symbol,
                        StoredTick.time_msc == record.time_msc,
                    ))
                    if existing is not None:
                        continue
                    session.add(StoredTick(
                        symbol=batch.broker_symbol, time_msc=record.time_msc,
                        time_utc=record.time_utc, bid=record.bid, ask=record.ask,
                        flags=record.flags,
                    ))
                session.flush()
                inserted += 1
            session.add(ImportBatch(
                digest=digest, symbol=batch.broker_symbol, timeframe=batch.timeframe,
                inserted=inserted, imported_at=datetime.now(timezone.utc),
            ))
        return {"inserted": inserted, "already_imported": False}


def load_batch_file(path: Path) -> tuple[HistoryBatch, str]:
    """Read strict single-object JSON; no pickle, traversal or decompression."""
    size = path.stat().st_size
    if size <= 0 or size > MAX_BATCH_BYTES:
        raise ValueError("history batch must be 1 to 3 MB")
    raw = path.read_bytes()
    obj = json.loads(raw)
    batch = HistoryBatch.model_validate(obj)
    return batch, hashlib.sha256(raw).hexdigest()
