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
from app.import_approval import require_import_approval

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



class DataSource(Base):
    """Operator-asserted source identity; this is not broker authentication."""
    __tablename__ = "mt5_data_sources"
    source_id: Mapped[str] = mapped_column(String(96), primary_key=True)
    broker_label: Mapped[str] = mapped_column(String(128))
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class IngestionEvent(Base):
    """Atomic source-linked receipt for a vetted batch digest."""
    __tablename__ = "mt5_ingestion_events"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(96), ForeignKey("mt5_data_sources.source_id"))
    symbol: Mapped[str] = mapped_column(String(64))
    timeframe: Mapped[str] = mapped_column(String(8))
    inserted: Mapped[int] = mapped_column(Integer)
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

def initialize_schema(engine):
    """Explicit admin-only operation; never invoked by HTTP or auto-start."""
    Base.metadata.create_all(engine)


def verify_digest_binding(batch: HistoryBatch, digest: str, raw_bytes: bytes | None) -> None:
    if not isinstance(raw_bytes, bytes) or hashlib.sha256(raw_bytes).hexdigest() != digest:
        raise ValueError("IMPORT_DIGEST_NOT_BOUND_TO_BATCH")
    if HistoryBatch.model_validate(json.loads(raw_bytes)) != batch:
        raise ValueError("IMPORT_BATCH_CONTENT_MISMATCH")


def import_batch(engine, batch: HistoryBatch, *, digest: str, source_id: str | None = None, broker_label: str | None = None, raw_bytes: bytes | None = None) -> dict:
    """Atomic, idempotent import. Approval required even for duplicate replays."""
    verify_digest_binding(batch, digest, raw_bytes)
    require_import_approval(digest, batch.broker_symbol, batch.timeframe)
    with Session(engine) as session:
        with session.begin():
            # Existing bar/tick uniqueness lacks a broker dimension.
            # Never mix different asserted broker feeds inside one DB.
            registered = session.scalars(select(DataSource)).all()
            if source_id is not None:
                clean_id = source_id.replace("-", "").replace("_", "").replace(".", "")
                if not clean_id.isalnum() or len(source_id) > 96:
                    raise ValueError("Invalid source_id")
                if not broker_label or not broker_label.strip() or len(broker_label) > 128:
                    raise ValueError("Broker label is required")
                if any(row.source_id != source_id or row.broker_label != broker_label for row in registered):
                    raise ValueError("Database is bound to another broker source")
                if not registered:
                    if session.scalar(select(ImportBatch.digest).limit(1)) is not None:
                        raise ValueError("Legacy history cannot be attributed automatically")
                    session.add(DataSource(
                        source_id=source_id, broker_label=broker_label,
                        first_seen_at=datetime.now(timezone.utc),
                    ))
                    session.flush()
            elif registered:
                raise ValueError("Provenance-bound DB requires explicit source_id")
            if session.get(ImportBatch, digest) is not None:
                if source_id is not None and session.get(IngestionEvent, digest) is None:
                    raise ValueError("Existing digest has no provenance receipt")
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
            imported_at = datetime.now(timezone.utc)
            session.add(ImportBatch(
                digest=digest, symbol=batch.broker_symbol, timeframe=batch.timeframe,
                inserted=inserted, imported_at=imported_at,
            ))
            if source_id is not None:
                session.add(IngestionEvent(
                    digest=digest, source_id=source_id, symbol=batch.broker_symbol,
                    timeframe=batch.timeframe, inserted=inserted, imported_at=imported_at,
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
