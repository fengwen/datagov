"""Traditional data-governance domain packages.

Each subpackage is a placeholder: it exposes an empty APIRouter and a service
interface. Implement features inside the subpackage that owns them.
"""

from app.governance import catalog, classification, glossary, lineage, quality

__all__ = ["catalog", "classification", "glossary", "lineage", "quality"]
