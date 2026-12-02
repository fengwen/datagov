"""Lineage HTTP routes.

TODO: add upstream/downstream graph endpoints backed by LineageService.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/lineage", tags=["lineage"])
