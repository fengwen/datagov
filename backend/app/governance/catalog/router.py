"""Catalog HTTP routes.

TODO: add dataset search/detail endpoints backed by CatalogService.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/catalog", tags=["catalog"])
