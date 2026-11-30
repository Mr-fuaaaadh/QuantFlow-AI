"""Phase 1.17 config regression checks; never connect to a database."""
from pathlib import Path
import warnings

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_alembic_explicit_os_path_separator_and_migration_location():
    backend = Path(__file__).resolve().parents[1]
    config = Config(str(backend / "alembic.ini"))
    assert config.get_main_option("path_separator") == "os"
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always", DeprecationWarning)
        script = ScriptDirectory.from_config(config)
    assert Path(script.dir).resolve() == (backend / "migrations").resolve()
    assert not any("No path_separator found" in str(item.message) for item in captured)


def test_alembic_config_never_contains_a_database_url():
    backend = Path(__file__).resolve().parents[1]
    config = Config(str(backend / "alembic.ini"))
    assert not config.get_main_option("sqlalchemy.url", "").strip()
