"""Catalog service contract and query helpers."""

from collections import Counter
from typing import Any, Protocol

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.governance.catalog.models import Asset
from app.governance.quality.models import QualityResult

# Recognized enum values for the two dimensions the security overview splits by.
# Anything else (NULL, empty string, or an off-enum value) is bucketed as
# ``UNKNOWN``. Keeping these as Python sets (rather than a DB CHECK) lets legacy
# / free-form values coexist with the aggregation.
CATEGORY_VALUES: tuple[str, ...] = (
    "customer",
    "transaction",
    "finance",
    "marketing",
    "log",
)
CLASSIFICATION_VALUES: tuple[str, ...] = (
    "public",
    "internal",
    "confidential",
    "secret",
)
UNKNOWN = "unknown"

_CATEGORY_SET = frozenset(CATEGORY_VALUES)
_CLASSIFICATION_SET = frozenset(CLASSIFICATION_VALUES)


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


def _bucket(value: str | None, allowed: frozenset[str]) -> str:
    """Map a stored dimension value to its aggregation key.

    Known values are kept as-is; NULL, empty and off-enum values collapse to
    ``UNKNOWN``. Values are already stored lowercase (enums are lowercase), so
    no case-folding is needed — an uppercase variant is intentionally treated as
    unknown rather than silently normalized.
    """
    if value in allowed:  # ``in`` is False for None, so this covers NULL too.
        return value
    return UNKNOWN


def security_overview(db: Session) -> dict[str, Any]:
    """Aggregate assets by business category, by classification and their matrix.

    The per-cell counts are computed in the database with a single
    ``GROUP BY data_category, classification``; the three views, the ``unknown``
    buckets and the percentages are assembled in Python from those cell counts.
    One grouped query (no window functions, no dialect-specific SQL) keeps this
    portable across MySQL and the SQLite test database.

    Returns a plain dict shaped like ``catalog.schemas.SecurityOverview``; the
    router validates it.
    """
    stmt = select(
        Asset.data_category,
        Asset.classification,
        func.count().label("n"),
    ).group_by(Asset.data_category, Asset.classification)

    total = 0
    category_counts: Counter[str] = Counter()
    classification_counts: Counter[str] = Counter()
    matrix_counts: Counter[tuple[str, str]] = Counter()

    for raw_category, raw_classification, n in db.execute(stmt):
        category = _bucket(raw_category, _CATEGORY_SET)
        classification = _bucket(raw_classification, _CLASSIFICATION_SET)
        total += n
        category_counts[category] += n
        classification_counts[classification] += n
        matrix_counts[(category, classification)] += n

    def _pct(count: int) -> float:
        return round(count / total * 100, 2) if total else 0.0

    by_category = [
        {
            "category": category,
            "count": category_counts.get(category, 0),
            "pct": _pct(category_counts.get(category, 0)),
        }
        for category in (*CATEGORY_VALUES, UNKNOWN)
    ]
    by_classification = [
        {
            "classification": classification,
            "count": classification_counts.get(classification, 0),
            "pct": _pct(classification_counts.get(classification, 0)),
        }
        for classification in (*CLASSIFICATION_VALUES, UNKNOWN)
    ]
    matrix = [
        {
            "category": category,
            "classification": classification,
            "count": matrix_counts.get((category, classification), 0),
        }
        for category in (*CATEGORY_VALUES, UNKNOWN)
        for classification in (*CLASSIFICATION_VALUES, UNKNOWN)
    ]

    return {
        "total": total,
        "unknown_category": category_counts.get(UNKNOWN, 0),
        "unknown_classification": classification_counts.get(UNKNOWN, 0),
        "by_category": by_category,
        "by_classification": by_classification,
        "matrix": matrix,
    }
