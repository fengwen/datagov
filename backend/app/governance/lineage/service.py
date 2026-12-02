"""Lineage service contract.

TODO: decide graph storage (adjacency table or dedicated graph store).
"""

from typing import Any, Protocol


class LineageService(Protocol):
    """Traverse relationships between data assets."""

    def upstream(self, asset_id: str) -> list[dict[str, Any]]:
        """Return assets this asset depends on."""
        ...

    def downstream(self, asset_id: str) -> list[dict[str, Any]]:
        """Return assets that depend on this asset."""
        ...
