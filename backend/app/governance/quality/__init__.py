"""Data quality: rules, checks and results (placeholder)."""

from app.governance.quality.router import router
from app.governance.quality.service import DataQualityService

__all__ = ["DataQualityService", "router"]
