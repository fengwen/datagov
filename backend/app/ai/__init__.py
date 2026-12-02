"""AI capability extension point.

Add concrete providers (LLM, embeddings, auto-classifiers, ...) here and expose
them through ai.service.get_ai_provider().
"""

from app.ai.base import AIProvider
from app.ai.service import get_ai_provider

__all__ = ["AIProvider", "get_ai_provider"]
