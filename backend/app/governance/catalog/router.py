"""Catalog HTTP routes: asset listing and detail."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.governance.catalog import service
from app.governance.catalog.schemas import (
    AssetDetail,
    AssetListResponse,
    AssetSummary,
    SecurityOverview,
)

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/assets", response_model=AssetListResponse)
def list_assets(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> AssetListResponse:
    """Return a page of assets, each annotated with its latest quality score."""
    assets = service.fetch_assets(db, limit=limit, offset=offset)
    scores = service.fetch_latest_scores(db, [asset.id for asset in assets])
    items = [
        AssetSummary.model_validate(asset).model_copy(
            update={"latest_score": scores.get(asset.id)}
        )
        for asset in assets
    ]
    return AssetListResponse(items=items, total=service.count_assets(db))


# Registered before ``/assets/{asset_id}`` on purpose: both paths match
# ``/assets/security-overview``, and the literal route must win over the
# path-parameter route (FastAPI resolves in declaration order). Do not move it.
@router.get("/assets/security-overview", response_model=SecurityOverview)
def get_security_overview(db: Session = Depends(get_db)) -> SecurityOverview:
    """Return the data-security overview: by category, by classification, matrix."""
    return SecurityOverview.model_validate(service.security_overview(db))


@router.get("/assets/{asset_id}", response_model=AssetDetail)
def get_asset(asset_id: str, db: Session = Depends(get_db)) -> AssetDetail:
    """Return one asset's full record, or 404 when it does not exist."""
    asset = service.fetch_asset(db, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    latest = service.fetch_latest_scores(db, [asset.id]).get(asset.id)
    return AssetDetail.model_validate(asset).model_copy(update={"latest_score": latest})
