"""AI provider factory — intentionally not implemented yet."""

from app.ai.base import AIProvider


def get_ai_provider() -> AIProvider:
    """Return the configured AI provider.

    TODO: read a provider name from settings, instantiate it, and cache it.
    Raise a clear configuration error when no provider is selected.
    """
    raise NotImplementedError("No AI provider configured yet; see app/ai/base.py")
