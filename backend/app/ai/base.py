"""Provider-agnostic interface for AI capabilities."""

from typing import Any, Protocol


class AIProvider(Protocol):
    """Extension point for models used by governance workflows.

    TODO: decide on concrete capabilities (classification suggestions,
    quality-rule generation, glossary enrichment) before implementing a provider.
    """

    def analyze(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Return model output for the given payload."""
        ...
