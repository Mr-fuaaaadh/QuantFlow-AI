"""Alembic baseline must work on a new DB and refuse existing history data."""
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from app.history_store import Base, initialize_schema


CONFIG = Path(__file__).resolve().parents[1] / "alembic.ini"


def migrate(url: str, monkeypatch) -> None:
    monkeypatch.setenv("QUANTFLOW_HISTORY_DATABASE_URL", url)
    command.upgrade(Config(str(CONFIG)), "head")


def test_baseline_creates_tables_and_revision(tmp_path, monkeypatch):
    url = "sqlite:///" + str(tmp_path / "new.db")
    migrate(url, monkeypatch)
    engine = create_engine(url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert set(Base.metadata.tables).issubset(tables)
        assert "alembic_version" in tables
        with engine.connect() as conn:
            assert conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0001_history_baseline"
    finally:
        engine.dispose()


def test_baseline_refuses_legacy_tables_without_dropping(tmp_path, monkeypatch):
    url = "sqlite:///" + str(tmp_path / "legacy.db")
    engine = create_engine(url)
    try:
        initialize_schema(engine)
        assert "mt5_history_bars" in inspect(engine).get_table_names()
    finally:
        engine.dispose()
    with pytest.raises(RuntimeError, match="Refusing baseline"):
        migrate(url, monkeypatch)
    engine = create_engine(url)
    try:
        assert "mt5_history_bars" in inspect(engine).get_table_names()
    finally:
        engine.dispose()
