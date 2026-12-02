"""Glossary service contract.

TODO: define term models (definition, owner, synonyms, links to catalog assets).
"""

from typing import Any, Protocol


class GlossaryService(Protocol):
    """Manage the business glossary."""

    def list_terms(self, *, limit: int = 50) -> list[dict[str, Any]]:
        """Return a page of glossary terms."""
        ...

    def get_term(self, term_id: str) -> dict[str, Any] | None:
        """Return one term by id, or None when absent."""
        ...
