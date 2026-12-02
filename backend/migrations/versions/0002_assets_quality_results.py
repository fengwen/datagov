"""add assets and quality_results

Revision ID: 0002_assets_quality_results
Revises: 0001_initial
Create Date: 2026-12-02

Adds the metadata-catalog ``assets`` table and its dependent
``quality_results`` table. ``quality_results.asset_id`` mirrors
``assets.id`` (``String(64)``) so the foreign key builds with an identical
column type and collation on MySQL.
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0002_assets_quality_results"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the asset catalog and quality-result tables."""
    op.create_table(
        "assets",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("asset_type", sa.String(length=32), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("location", sa.String(length=255), nullable=False),
        sa.Column("owner", sa.String(length=64), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("classification", sa.String(length=16), nullable=True),
        sa.Column("tags", sa.JSON(), nullable=False),
        sa.Column("row_count", sa.BigInteger(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "quality_results",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("asset_id", sa.String(length=64), nullable=False),
        sa.Column("rule_name", sa.String(length=128), nullable=False),
        sa.Column("dimension", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_quality_results_asset_id"),
        "quality_results",
        ["asset_id"],
        unique=False,
    )


def downgrade() -> None:
    """Drop quality results first, then assets (FK dependency order).

    The foreign key reuses ``ix_quality_results_asset_id``, so the index cannot
    be dropped on its own; dropping the table removes the FK and index together.
    """
    op.drop_table("quality_results")
    op.drop_table("assets")
