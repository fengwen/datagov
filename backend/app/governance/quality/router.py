"""Data-quality HTTP routes.

TODO: add rule management and check-trigger endpoints backed by DataQualityService.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/quality", tags=["quality"])
