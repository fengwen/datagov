"""Shared Pydantic schema building blocks."""

from datetime import datetime, timezone
from typing import Annotated

from pydantic import BeforeValidator


def _ensure_utc(value: datetime) -> datetime:
    """Return ``value`` as a UTC-aware datetime.

    MySQL's ``DateTime(timezone=True)`` does not persist an offset, so rows read
    back are tz-naive even though they were written in UTC. Naive values are
    tagged as UTC; aware values are converted so every API timestamp serializes
    with an explicit offset (``+00:00``).
    """
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


# A datetime field that always serializes as UTC-aware, whether the source value
# came from the database (naive), a seed script, or a test (aware).
UtcDateTime = Annotated[datetime, BeforeValidator(_ensure_utc)]
