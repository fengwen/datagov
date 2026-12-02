"""Catalog service contract.

TODO: implement persistence with SQLAlchemy models and register them with Base.
"""

from typing import Any, Protocol


class CatalogService(Protocol):
    """Read/write access to the metadata catalog."""

    def list_datasets(self, *, limit: int = 50) -> list[dict[str, Any]]:
        """Return a page of dataset summaries."""
        ...

    def get_dataset(self, dataset_id: str) -> dict[str, Any] | None:
        """Return one dataset by id, or None when absent."""
        ...
