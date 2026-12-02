"""add assets.data_category

Revision ID: 0003_assets_data_category
Revises: 0002_assets_quality_results
Create Date: 2026-12-02

Adds ``assets.data_category`` — the data-security business classification
(customer / transaction / finance / marketing / log) — and indexes it for the
security-overview aggregation's GROUP BY.

The column is nullable so existing rows remain valid after upgrade; they read
back as ``NULL`` and the aggregation reports them as ``unknown``. The index is
created explicitly with ``ix_assets_data_category`` so the model's ``index=True``
and the migration agree (and a later ``alembic check`` sees no drift).
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0003_assets_data_category"
down_revision: str | None = "0002_assets_quality_results"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the nullable data_category column and its index."""
    op.add_column(
        "assets",
        sa.Column("data_category", sa.String(length=32), nullable=True),
    )
    op.create_index(
        op.f("ix_assets_data_category"),
        "assets",
        ["data_category"],
        unique=False,
    )


def downgrade() -> None:
    """Drop the index and column; existing rows keep all other columns."""
    op.drop_index(op.f("ix_assets_data_category"), table_name="assets")
    op.drop_column("assets", "data_category")
