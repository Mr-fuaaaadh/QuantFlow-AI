"""Explicit isolated database migrations; no startup-triggered upgrade."""
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.history_store import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

url = os.getenv("QUANTFLOW_HISTORY_DATABASE_URL")
if not url:
    raise RuntimeError("Set QUANTFLOW_HISTORY_DATABASE_URL for an isolated QuantFlow database")
config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    engine = engine_from_config(
        config.get_section(config.config_ini_section), prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
