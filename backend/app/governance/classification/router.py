"""Classification HTTP routes.

TODO: add grading endpoints backed by ClassificationService.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/classification", tags=["classification"])
