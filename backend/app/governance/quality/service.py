"""Data-quality service contract.

TODO: define rule models, a check runner and result storage.
"""

from typing import Any, Protocol


class DataQualityService(Protocol):
    """Define and execute data-quality checks."""

    def run_check(self, dataset_id: str, rule_id: str) -> dict[str, Any]:
        """Run one rule against a dataset and return its result."""
        ...

    def list_results(self, dataset_id: str) -> list[dict[str, Any]]:
        """Return historical check results for a dataset."""
        ...
