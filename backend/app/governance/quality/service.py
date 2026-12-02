"""Data-quality service contract and query helpers."""

from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.governance.quality.models import QualityResult


class DataQualityService(Protocol):
    """Define and execute data-quality checks."""

    def run_check(self, dataset_id: str, rule_id: str) -> dict[str, Any]:
        """Run one rule against a dataset and return its result."""
        ...

    def list_results(self, dataset_id: str) -> list[dict[str, Any]]:
        """Return historical check results for a dataset."""
        ...


def fetch_results(db: Session, asset_id: str) -> list[QualityResult]:
    """Return an asset's quality results, most recently checked first."""
    stmt = (
        select(QualityResult)
        .where(QualityResult.asset_id == asset_id)
        .order_by(QualityResult.checked_at.desc(), QualityResult.id.desc())
    )
    return list(db.scalars(stmt))
