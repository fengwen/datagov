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
