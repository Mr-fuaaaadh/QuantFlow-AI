"""Fresh isolated QuantFlow history database baseline.

Revision ID: 0001_history_baseline
Revises:
Only for NEW empty isolated DBs. Do not run against existing create_all DBs.
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_history_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    existing = set(sa.inspect(bind).get_table_names())
    managed = {
        "mt5_history_imports", "mt5_history_bars", "mt5_history_ticks",
        "mt5_data_sources", "mt5_ingestion_events",
    }
    if existing & managed:
        raise RuntimeError(
            "Refusing baseline on existing history tables. Back up the database "
            "and plan an explicit legacy migration; never drop or overwrite rows."
        )

    op.create_table(
        "mt5_history_imports",
        sa.Column("digest", sa.String(length=64), primary_key=True),
        sa.Column("symbol", sa.String(length=64), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("inserted", sa.Integer(), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "mt5_history_bars",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("symbol", sa.String(length=64), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("time_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Float(), nullable=False),
        sa.Column("high", sa.Float(), nullable=False),
        sa.Column("low", sa.Float(), nullable=False),
        sa.Column("close", sa.Float(), nullable=False),
        sa.Column("tick_volume", sa.BigInteger(), nullable=False),
        sa.Column("spread_points", sa.Integer(), nullable=False),
        sa.Column("real_volume", sa.BigInteger(), nullable=False),
        sa.UniqueConstraint("symbol", "timeframe", "time_utc"),
    )
    op.create_index("ix_mt5_history_bars_symbol", "mt5_history_bars", ["symbol"])
    op.create_table(
        "mt5_history_ticks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("symbol", sa.String(length=64), nullable=False),
        sa.Column("time_msc", sa.BigInteger(), nullable=False),
        sa.Column("time_utc", sa.DateTime(timezone=True), nullable=False),
        sa.Column("bid", sa.Float(), nullable=False),
        sa.Column("ask", sa.Float(), nullable=False),
        sa.Column("flags", sa.Integer(), nullable=False),
        sa.UniqueConstraint("symbol", "time_msc"),
    )
    op.create_index("ix_mt5_history_ticks_symbol", "mt5_history_ticks", ["symbol"])
    op.create_table(
        "mt5_data_sources",
        sa.Column("source_id", sa.String(length=96), primary_key=True),
        sa.Column("broker_label", sa.String(length=128), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "mt5_ingestion_events",
        sa.Column("digest", sa.String(length=64), primary_key=True),
        sa.Column("source_id", sa.String(length=96), sa.ForeignKey("mt5_data_sources.source_id"), nullable=False),
        sa.Column("symbol", sa.String(length=64), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("inserted", sa.Integer(), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    raise RuntimeError(
        "Destructive downgrade is intentionally disabled: removing history tables "
        "would erase market observations. Restore from a reviewed backup instead."
    )
