"""Tests for the security-overview aggregation endpoint.

Covers acceptance criterion 3 (three correct groups, totals agree with the asset
count, ``unknown`` is its own bucket) and criterion 4 (with data, empty DB,
unknown/illegal values, response structure). Runs on in-memory SQLite via the
``get_db`` override, so no MySQL is needed.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.governance.catalog.models import Asset
from app.main import app

CATEGORIES = ["customer", "transaction", "finance", "marketing", "log", "unknown"]
CLASSIFICATIONS = ["public", "internal", "confidential", "secret", "unknown"]


@pytest.fixture()
def client() -> Iterator[TestClient]:
    """Yield a TestClient backed by a fresh in-memory SQLite database."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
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


def _add(db: Session, asset_id: str, data_category: str | None, classification: str | None) -> None:
    """Insert one bare asset with the two dimensions the overview splits by."""
    db.add(
        Asset(
            id=asset_id,
            name=asset_id,
            asset_type="table",
            source="mysql",
            location=f"datagov.public.{asset_id}",
            classification=classification,
            data_category=data_category,
            tags=[],
        )
    )


def _overview(client: TestClient) -> dict:
    response = client.get("/api/v1/catalog/assets/security-overview")
    assert response.status_code == 200
    return response.json()


def _counts(rows: list[dict], key: str) -> dict[str, int]:
    return {row[key]: row["count"] for row in rows}


def test_empty_database_returns_zeroed_buckets(client: TestClient) -> None:
    """An empty catalog yields total 0, every enum bucket present at 0, pct 0."""
    body = _overview(client)
    assert body["total"] == 0
    assert body["unknown_category"] == 0
    assert body["unknown_classification"] == 0
    # Buckets are always emitted (enum order + unknown) so the UI never guesses.
    assert [row["category"] for row in body["by_category"]] == CATEGORIES
    assert [row["classification"] for row in body["by_classification"]] == CLASSIFICATIONS
    assert all(row["count"] == 0 and row["pct"] == 0 for row in body["by_category"])
    assert all(row["count"] == 0 and row["pct"] == 0 for row in body["by_classification"])
    assert len(body["matrix"]) == len(CATEGORIES) * len(CLASSIFICATIONS)
    assert all(cell["count"] == 0 for cell in body["matrix"])


def test_seed_data_three_groups_and_totals(client: TestClient) -> None:
    """The shipped demo assets produce three groups that all sum to the total."""
    # Import the real seed mapping so this tracks scripts/seed_demo.py.
    from scripts.seed_demo import ASSETS

    session_dep = app.dependency_overrides[get_db]
    db = next(session_dep())
    try:
        db.add_all(Asset(**row) for row in ASSETS)
        db.commit()
        expected_total = db.scalar(select(func.count()).select_from(Asset))
    finally:
        db.close()

    body = _overview(client)
    assert body["total"] == expected_total == 8

    by_cat = _counts(body["by_category"], "category")
    by_cls = _counts(body["by_classification"], "classification")

    # Customer clusters high-risk: 3 customer assets, all confidential/secret.
    assert by_cat["customer"] == 3
    assert by_cat["log"] == 1
    assert by_cat["marketing"] == 2
    assert by_cat["transaction"] == 1
    assert by_cat["finance"] == 1
    assert by_cat["unknown"] == 0
    assert by_cls == {
        "public": 1,
        "internal": 3,
        "confidential": 2,
        "secret": 2,
        "unknown": 0,
    }

    # Each group's bucket counts sum to the asset total (unknown included).
    assert sum(row["count"] for row in body["by_category"]) == body["total"]
    assert sum(row["count"] for row in body["by_classification"]) == body["total"]
    assert sum(cell["count"] for cell in body["matrix"]) == body["total"]

    # The matrix disagrees with neither margin: category column-sums and
    # classification row-sums reproduce the two one-dimensional views.
    matrix = {(c["category"], c["classification"]): c["count"] for c in body["matrix"]}
    for category in CATEGORIES:
        col = sum(matrix[(category, cls)] for cls in CLASSIFICATIONS)
        assert col == by_cat[category], category
    for classification in CLASSIFICATIONS:
        row = sum(matrix[(cat, classification)] for cat in CATEGORIES)
        assert row == by_cls[classification], classification
    # Spot-check the high-risk corner.
    assert matrix[("customer", "confidential")] == 2
    assert matrix[("customer", "secret")] == 1
    assert matrix[("log", "secret")] == 1


def test_percentages_are_share_of_total(client: TestClient) -> None:
    """pct is count/total (rounded to 2dp), independent per view."""
    session_dep = app.dependency_overrides[get_db]
    db = next(session_dep())
    try:
        # 4 assets: 3 customer, 1 log; 2 secret, 1 internal, 1 NULL classification.
        _add(db, "a1", "customer", "secret")
        _add(db, "a2", "customer", "secret")
        _add(db, "a3", "customer", "internal")
        _add(db, "a4", "log", None)
        db.commit()
    finally:
        db.close()

    body = _overview(client)
    by_cat = {row["category"]: row for row in body["by_category"]}
    by_cls = {row["classification"]: row for row in body["by_classification"]}
    assert body["total"] == 4
    assert by_cat["customer"]["count"] == 3
    assert by_cat["customer"]["pct"] == 75.0
    assert by_cls["secret"]["count"] == 2
    assert by_cls["secret"]["pct"] == 50.0
    # The NULL classification lands in unknown, with its own share.
    assert by_cls["unknown"]["count"] == 1
    assert by_cls["unknown"]["pct"] == 25.0


def test_unknown_and_illegal_values_bucket_to_unknown(client: TestClient) -> None:
    """NULL, empty and off-enum values collapse to ``unknown`` but still count."""
    session_dep = app.dependency_overrides[get_db]
    db = next(session_dep())
    try:
        _add(db, "ok", "customer", "confidential")  # both known
        _add(db, "null_cat", None, "secret")  # unknown category only
        _add(db, "empty_cat", "", "internal")  # empty category -> unknown
        _add(db, "illegal_cat", "sports", "public")  # off-enum category -> unknown
        _add(db, "illegal_cls", "log", "TOP_SECRET")  # off-enum classification
        _add(db, "both_null", None, None)  # unknown on both axes
        db.commit()
    finally:
        db.close()

    body = _overview(client)
    assert body["total"] == 6
    by_cat = _counts(body["by_category"], "category")
    by_cls = _counts(body["by_classification"], "classification")

    # Unknown category: null_cat, empty_cat, illegal_cat, both_null = 4.
    assert body["unknown_category"] == 4
    assert by_cat["unknown"] == 4
    assert by_cat["customer"] == 1
    # Unknown classification: illegal_cls, both_null = 2.
    assert body["unknown_classification"] == 2
    assert by_cls["unknown"] == 2
    assert by_cls["secret"] == 1  # null_cat is still secret
    assert by_cls["public"] == 1

    # Totals still reconcile despite dirty values.
    assert sum(row["count"] for row in body["by_category"]) == body["total"]
    assert sum(row["count"] for row in body["by_classification"]) == body["total"]
    assert sum(cell["count"] for cell in body["matrix"]) == body["total"]


def test_response_structure(client: TestClient) -> None:
    """The payload exposes the documented keys and matrix shape."""
    session_dep = app.dependency_overrides[get_db]
    db = next(session_dep())
    try:
        _add(db, "a1", "finance", "internal")
        db.commit()
    finally:
        db.close()

    body = _overview(client)
    assert set(body) == {
        "total",
        "unknown_category",
        "unknown_classification",
        "by_category",
        "by_classification",
        "matrix",
    }
    assert isinstance(body["total"], int)
    for row in body["by_category"]:
        assert set(row) == {"category", "count", "pct"}
        assert isinstance(row["count"], int)
        assert isinstance(row["pct"], float)
    for row in body["by_classification"]:
        assert set(row) == {"classification", "count", "pct"}
    for cell in body["matrix"]:
        assert set(cell) == {"category", "classification", "count"}
    # Full cartesian product of (categories + unknown) x (classifications + unknown).
    combos = {(c["category"], c["classification"]) for c in body["matrix"]}
    assert combos == {(c, k) for c in CATEGORIES for k in CLASSIFICATIONS}


def test_route_not_shadowed_by_asset_id_param(client: TestClient) -> None:
    """The literal route wins over ``/assets/{asset_id}`` (no 404-as-asset)."""
    # If the param route swallowed the path, this would be a 404 asset lookup.
    response = client.get("/api/v1/catalog/assets/security-overview")
    assert response.status_code == 200
    assert "matrix" in response.json()


def test_list_exposes_data_category(client: TestClient) -> None:
    """Asset summaries carry data_category so the catalog table can show it."""
    session_dep = app.dependency_overrides[get_db]
    db = next(session_dep())
    try:
        _add(db, "a1", "customer", "confidential")
        db.commit()
    finally:
        db.close()

    body = client.get("/api/v1/catalog/assets").json()
    item = next(i for i in body["items"] if i["id"] == "a1")
    assert item["data_category"] == "customer"
