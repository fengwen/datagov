"""Data-quality HTTP routes: per-asset check results."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.governance.quality import service
from app.governance.quality.schemas import QualityResultOut

router = APIRouter(prefix="/quality", tags=["quality"])


@router.get("/assets/{asset_id}/results", response_model=list[QualityResultOut])
def list_asset_results(
    asset_id: str, db: Session = Depends(get_db)
) -> list[QualityResultOut]:
    """Return an asset's quality results, most recently checked first."""
    results = service.fetch_results(db, asset_id)
    return [QualityResultOut.model_validate(result) for result in results]
