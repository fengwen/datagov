"""Liveness endpoint. Deliberately does not touch MySQL."""

from fastapi import APIRouter

from app.config import settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    """Return a minimal liveness payload for probes and the frontend shell."""
    return {"status": "ok", "service": settings.app_name}
