"""API tests for asset catalog and quality results.

These run against an in-memory SQLite database (via the ``get_db`` dependency
override), so they never touch the MySQL instance used in development. SQLAlchemy
JSON and the FK both compile on SQLite, which keeps the tests portable.
"""

from collections.abc import Iterator
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.governance.catalog.models import Asset
from app.governance.quality.models import QualityResult
from app.main import app


@pytest.fixture()
def client() -> Iterator[TestClient]:
    """Yield a TestClient backed by a fresh in-memory SQLite database."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # Importing the models (via app.main) already registered their tables.
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Iterator[Session]:
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _seed_assets(db: Session) -> None:
    """Insert two assets and three quality results (one asset has two)."""
    db.add_all(
        [
            Asset(
                id="asset.mysql.users",
                name="users",
                asset_type="table",
                source="mysql",
                location="datagov.public.users",
                owner="alice",
                description="User accounts",
                classification="confidential",
                tags=["pii"],
                row_count=100,
            ),
            Asset(
                id="asset.s3.logs",
                name="logs",
                asset_type="file",
                source="s3",
                location="s3://bucket/logs",
                owner="bob",
                description="Raw logs",
                classification="internal",
                tags=[],
                row_count=200,
            ),
        ]
    )
    db.add_all(
        [
            QualityResult(
                asset_id="asset.mysql.users",
                rule_name="email_not_null",
                dimension="completeness",
                status="failed",
                score=Decimal("80.00"),
                details="some nulls",
                checked_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            ),
            QualityResult(
                asset_id="asset.mysql.users",
                rule_name="id_unique",
                dimension="uniqueness",
                status="passed",
                score=Decimal("99.50"),
                details=None,
                checked_at=datetime(2026, 2, 1, tzinfo=timezone.utc),
            ),
            QualityResult(
                asset_id="asset.s3.logs",
                rule_name="ts_fresh",
                dimension="timeliness",
                status="warning",
                score=Decimal("72.00"),
                details="slightly stale",
                checked_at=datetime(2026, 1, 15, tzinfo=timezone.utc),
            ),
        ]
    )
    db.commit()


@pytest.fixture()
def seeded(client: TestClient) -> TestClient:
    """Populate the test database through the same session the API uses."""
    session_dep = app.dependency_overrides[get_db]
    db = next(session_dep())
    try:
        _seed_assets(db)
    finally:
        db.close()
    return client


def test_list_assets_empty(client: TestClient) -> None:
    response = client.get("/api/v1/catalog/assets")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


def test_list_assets_includes_latest_score(seeded: TestClient) -> None:
    response = seeded.get("/api/v1/catalog/assets")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    by_id = {item["id"]: item for item in body["items"]}
    # users has two results; the newest (2026-02-01, score 99.5) must win.
    assert by_id["asset.mysql.users"]["latest_score"] == pytest.approx(99.5)
    assert by_id["asset.s3.logs"]["latest_score"] == pytest.approx(72.0)
    # Summary exposes the fields the overview table renders.
    assert by_id["asset.mysql.users"]["owner"] == "alice"
    assert by_id["asset.mysql.users"]["row_count"] == 100


def test_list_assets_pagination(seeded: TestClient) -> None:
    response = seeded.get("/api/v1/catalog/assets", params={"limit": 1, "offset": 1})
    body = response.json()
    assert body["total"] == 2
    assert len(body["items"]) == 1


def test_get_asset_detail(seeded: TestClient) -> None:
    response = seeded.get("/api/v1/catalog/assets/asset.mysql.users")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "users"
    assert body["location"] == "datagov.public.users"
    assert body["description"] == "User accounts"
    assert body["latest_score"] == pytest.approx(99.5)
    assert "created_at" in body
    assert "updated_at" in body


def test_get_asset_not_found(seeded: TestClient) -> None:
    response = seeded.get("/api/v1/catalog/assets/asset.missing")
    assert response.status_code == 404


def test_quality_results_sorted_desc_and_scoped(seeded: TestClient) -> None:
    response = seeded.get("/api/v1/quality/assets/asset.mysql.users/results")
    assert response.status_code == 200
    results = response.json()
    # Only users' two results, newest first.
    assert [row["rule_name"] for row in results] == ["id_unique", "email_not_null"]
    assert all(row["asset_id"] == "asset.mysql.users" for row in results)
    assert results[0]["checked_at"] > results[1]["checked_at"]


def test_quality_results_empty(seeded: TestClient) -> None:
    response = seeded.get("/api/v1/quality/assets/asset.missing/results")
    assert response.status_code == 200
    assert response.json() == []
