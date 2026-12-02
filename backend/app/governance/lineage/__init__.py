"""Data lineage: asset dependencies and flow graph (placeholder)."""

from app.governance.lineage.router import router
from app.governance.lineage.service import LineageService

__all__ = ["LineageService", "router"]
