"""API routers mounted by the application."""

from app.api.routes import health

routers = [health.router]

__all__ = ["routers"]
