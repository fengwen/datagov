"""Round-trip test for migration 0003 (assets.data_category).

The full Alembic chain cannot build on SQLite here: revision 0002 uses MySQL's
``now()`` as a server default, which SQLite rejects. So rather than run the whole
history, this test reconstructs the pre-0003 ``assets`` table, inserts legacy
rows, then executes migration 0003's own ``upgrade()`` / ``downgrade()`` against a
live SQLite connection via ``alembic.operations.Operations``. That exercises the
exact DDL the migration runs and proves existing rows survive (criterion 4).

For MySQL, the same revision runs inside a normal ``alembic upgrade head``.
"""

import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def _load_migration():
    """Import the revision module from ``migrations/versions`` by its filename."""
    path = (
        Path(__file__).resolve().parent.parent
        / "migrations"
        / "versions"
        / "0003_assets_data_category.py"
    )
    spec = importlib.util.spec_from_file_location("migration_0003", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _columns(conn: sa.Connection) -> set[str]:
    return {row[1] for row in conn.execute(sa.text("PRAGMA table_info('assets')"))}


def _index_names(conn: sa.Connection) -> set[str]:
    return {row[1] for row in conn.execute(sa.text("PRAGMA index_list('assets')"))}


def test_migration_0003_round_trip_preserves_rows() -> None:
    """upgrade adds a nullable indexed column; downgrade removes it; rows persist."""
    migration = _load_migration()
    engine = sa.create_engine("sqlite://")

    with engine.begin() as conn:
        # Pre-0003 ``assets`` shape: id + a couple of existing columns.
        conn.execute(
            sa.text(
                "CREATE TABLE assets ("
                "id VARCHAR(64) NOT NULL PRIMARY KEY, "
                "name VARCHAR(128) NOT NULL, "
                "classification VARCHAR(16)"
                ")"
            )
        )
        conn.execute(
            sa.text(
                "INSERT INTO assets (id, name, classification) VALUES "
                "('asset.a', 'A', 'confidential'), "
                "('asset.b', 'B', NULL)"
            )
        )

        ops = Operations(MigrationContext.configure(conn))
        # The revision does ``from alembic import op`` at import time; rebind the
        # module global to our live Operations so upgrade()/downgrade() run here.
        migration.upgrade.__globals__["op"] = ops

        # --- upgrade ---
        migration.upgrade()
        assert "data_category" in _columns(conn)
        assert "ix_assets_data_category" in _index_names(conn)
        rows = conn.execute(
            sa.text("SELECT id, name, classification, data_category FROM assets ORDER BY id")
        ).fetchall()
        assert [tuple(r) for r in rows] == [
            ("asset.a", "A", "confidential", None),
            ("asset.b", "B", None, None),
        ]

        # --- downgrade ---
        migration.downgrade()
        assert "data_category" not in _columns(conn)
        assert "ix_assets_data_category" not in _index_names(conn)
        rows = conn.execute(
            sa.text("SELECT id, name, classification FROM assets ORDER BY id")
        ).fetchall()
        assert [tuple(r) for r in rows] == [
            ("asset.a", "A", "confidential"),
            ("asset.b", "B", None),
        ]

    engine.dispose()


def test_migration_0003_revision_chain() -> None:
    """0003 revises 0002 and is a single linear step."""
    migration = _load_migration()
    assert migration.down_revision == "0002_assets_quality_results"
    assert migration.revision == "0003_assets_data_category"
