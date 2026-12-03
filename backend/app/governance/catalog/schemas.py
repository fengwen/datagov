"""Pydantic schemas for the metadata catalog API."""

from pydantic import BaseModel, ConfigDict, Field

from app.schemas import UtcDateTime


class AssetSummary(BaseModel):
    """List-row projection of an asset, plus its most recent quality score.

    ``owner`` is included (beyond the bare summary fields) so the overview table
    can render the responsible person without a per-row detail fetch.
    """

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    asset_type: str
    source: str
    owner: str | None = None
    classification: str | None = None
    data_category: str | None = None
    row_count: int | None = None
    tags: list[str] = Field(default_factory=list)
    latest_score: float | None = None


class AssetDetail(AssetSummary):
    """Full asset record for the detail panel."""

    location: str
    description: str | None = None
    created_at: UtcDateTime
    updated_at: UtcDateTime


class AssetListResponse(BaseModel):
    """A page of asset summaries with the total row count."""

    items: list[AssetSummary]
    total: int


# ---------------------------------------------------------------------------
# Security overview aggregation (data_category x classification).
#
# Denominator contract, stated once here so the frontend never re-derives it:
#
# * ``total`` is the asset count and the common denominator for every view.
# * Each row is bucketed by a *value key*: the stored value when it is one of
#   the recognized enum values, otherwise ``unknown``. A row whose category or
#   classification is NULL / empty / outside the enum counts as ``unknown`` for
#   that one dimension (it may still be known on the other axis).
# * Percentages are ``count / total`` (0 when ``total`` is 0).
# * For every view the bucket counts sum to ``total`` — ``unknown`` is just
#   another bucket — so each view's group total equals the assets total.
# ---------------------------------------------------------------------------


class CategoryBucket(BaseModel):
    """Asset count for one business data category (``unknown`` is one bucket)."""

    category: str
    count: int
    pct: float


class ClassificationBucket(BaseModel):
    """Asset count for one sensitivity classification (``unknown`` is one bucket)."""

    classification: str
    count: int
    pct: float


class MatrixCell(BaseModel):
    """Asset count at the intersection of one category and one classification."""

    category: str
    classification: str
    count: int


class SecurityOverview(BaseModel):
    """Data-security overview: by category, by classification, and their matrix."""

    total: int = Field(description="Total number of assets (the common denominator).")
    unknown_category: int = Field(
        description="Assets whose data_category is NULL / empty / not a known category."
    )
    unknown_classification: int = Field(
        description=(
            "Assets whose classification is NULL / empty / not a known classification."
        )
    )
    by_category: list[CategoryBucket]
    by_classification: list[ClassificationBucket]
    matrix: list[MatrixCell]
