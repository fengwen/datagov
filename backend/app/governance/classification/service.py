"""Classification service contract.

TODO: define the grading scheme (e.g. public/internal/confidential/restricted).
"""

from typing import Any, Protocol


class ClassificationService(Protocol):
    """Assign and retrieve sensitivity grades for data assets."""

    def classify(self, asset_id: str) -> dict[str, Any]:
        """Produce a grade for an asset, with a rationale."""
        ...

    def get_grade(self, asset_id: str) -> str | None:
        """Return the stored grade for an asset, if any."""
        ...
