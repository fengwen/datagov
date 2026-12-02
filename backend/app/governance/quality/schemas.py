"""Pydantic schemas for the data-quality API."""

from pydantic import BaseModel, ConfigDict

from app.schemas import UtcDateTime


class QualityResultOut(BaseModel):
    """One quality-check result for an asset.

    ``score`` is exposed as ``float`` so the JSON payload carries a number the
    browser can compare/render directly (the column stores ``Numeric(5, 2)``).
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    asset_id: str
    rule_name: str
    dimension: str
    status: str
    score: float
    details: str | None = None
    checked_at: UtcDateTime
