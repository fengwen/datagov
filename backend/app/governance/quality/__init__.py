"""Data quality: rules, checks and results."""

from app.governance.quality import models  # noqa: F401  (registers quality_results table)
from app.governance.quality.router import router
from app.governance.quality.service import DataQualityService

__all__ = ["DataQualityService", "router"]
