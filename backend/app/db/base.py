"""Declarative base shared by all ORM models and Alembic autogeneration."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for SQLAlchemy 2.0 declarative models."""

    # TODO: add common columns (id, created_at, updated_at) once domain models land.
    pass
