"""Catalog service contract and query helpers."""

from typing import Any, Protocol

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.governance.catalog.models import Asset
from app.governance.quality.models import QualityResult


class CatalogService(Protocol):
    """Read/write access to the metadata catalog."""

    def list_datasets(self, *, limit: int = 50) -> list[dict[str, Any]]:
        """Return a page of dataset summaries."""
        ...

    def get_dataset(self, dataset_id: str) -> dict[str, Any] | None:
        """Return one dataset by id, or None when absent."""
        ...


def fetch_assets(db: Session, *, limit: int, offset: int) -> list[Asset]:
    """Return one page of assets ordered by id."""
    stmt = select(Asset).order_by(Asset.id).limit(limit).offset(offset)
    return list(db.scalars(stmt))


def count_assets(db: Session) -> int:
    """Return the total number of assets."""
    return db.scalar(select(func.count()).select_from(Asset)) or 0


def fetch_asset(db: Session, asset_id: str) -> Asset | None:
    """Return a single asset by id, or None when absent."""
    return db.get(Asset, asset_id)


def fetch_latest_scores(db: Session, asset_ids: list[str]) -> dict[str, float]:
    """Return the most recent quality score per asset id.

    Pulls results for the given ids ordered newest-first and keeps the first hit
    in Python, avoiding a window function so the query stays portable.
    """
    if not asset_ids:
        return {}
    stmt = (
        select(QualityResult)
        .where(QualityResult.asset_id.in_(asset_ids))
        .order_by(
            QualityResult.asset_id,
            QualityResult.checked_at.desc(),
            QualityResult.id.desc(),
        )
    )
    scores: dict[str, float] = {}
    for result in db.scalars(stmt):
        # Ordered by asset, checked_at desc, id desc: the first row per asset is
        # newest. The id tie-breaker matches quality/service.fetch_results so the
        # list's latest_score agrees with the first detail result row.
        scores.setdefault(result.asset_id, float(result.score))
    return scores
