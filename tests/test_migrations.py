# Ensure the P01 Alembic migration scripts are present.
from pathlib import Path


def test_p01_migration_scripts_exist():
    migration_dir = (
        Path(__file__).resolve().parents[1]
        / "src" / "Sourcing.Web" / "migrations" / "versions"
    )
    scripts = list(migration_dir.glob("*.py"))
    assert len(scripts) >= 2
