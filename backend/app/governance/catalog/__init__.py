"""Metadata catalog: dataset inventory and discovery."""

from app.governance.catalog import models  # noqa: F401  (registers assets table)
from app.governance.catalog.router import router
from app.governance.catalog.service import CatalogService

__all__ = ["CatalogService", "router"]
