"""FastAPI application entry point.

Run locally with:
    uvicorn app.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import health
from app.config import settings
from app.governance import catalog, classification, glossary, lineage, quality

app = FastAPI(title=settings.app_name, version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Liveness probe is intentionally unprefixed for infrastructure probes.
app.include_router(health.router)

# Domain routers are empty placeholders wired at the versioned API prefix.
for module in (catalog, classification, glossary, lineage, quality):
    app.include_router(module.router, prefix=settings.api_prefix)


@app.get("/")
def root() -> dict[str, str]:
    """Small landing payload pointing at the docs."""
    return {"name": settings.app_name, "docs": "/docs", "health": "/health"}
