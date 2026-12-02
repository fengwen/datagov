"""Glossary HTTP routes.

TODO: add term CRUD endpoints backed by GlossaryService.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/glossary", tags=["glossary"])
