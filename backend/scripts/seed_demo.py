"""Seed demo assets and quality results.

Idempotent: existing quality results and assets are deleted first, so running
this repeatedly yields the same dataset.

Run from ``backend/`` with the virtualenv active::

    python -m scripts.seed_demo

Honours ``DATABASE_URL`` (loaded by ``app.config``); against the default
``docker compose`` MySQL it just works after ``alembic upgrade head``.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.db.session import SessionLocal
from app.governance.catalog.models import Asset
from app.governance.quality.models import QualityResult

NOW = datetime.now(timezone.utc)


def _ts(days: int = 0, hours: int = 0) -> datetime:
    """Return a timestamp ``days``/``hours`` before the seed run."""
    return NOW - timedelta(days=days, hours=hours)


# Eight assets spanning every asset_type, several classifications and owners.
# ``data_category`` is the data-security business category (customer /
# transaction / finance / marketing / log). The hand-curated mapping keeps the
# security matrix informative: customer data clusters high-risk (confidential /
# secret), logs are all secret, while transaction/marketing sit lower.
ASSETS: list[dict] = [
    {
        "id": "asset.mysql.users_profile",
        "name": "users_profile",
        "asset_type": "table",
        "source": "mysql",
        "location": "datagov.public.users_profile",
        "owner": "alice",
        "description": "Core user profile records: identity, contact and status.",
        "classification": "confidential",
        "data_category": "customer",
        "tags": ["pii", "core", "customer"],
        "row_count": 152340,
    },
    {
        "id": "asset.mysql.orders",
        "name": "orders",
        "asset_type": "table",
        "source": "mysql",
        "location": "datagov.public.orders",
        "owner": "bob",
        "description": "Transactional order header rows.",
        "classification": "internal",
        "data_category": "transaction",
        "tags": ["sales", "finance"],
        "row_count": 987654,
    },
    {
        "id": "asset.hive.sales_daily",
        "name": "sales_daily",
        "asset_type": "table",
        "source": "hive",
        "location": "warehouse.sales.sales_daily",
        "owner": "carol",
        "description": "Daily aggregated sales fact table.",
        "classification": "internal",
        "data_category": "finance",
        "tags": ["sales", "warehouse", "daily"],
        "row_count": 43821,
    },
    {
        "id": "asset.hive.customer_360_view",
        "name": "customer_360_view",
        "asset_type": "view",
        "source": "hive",
        "location": "warehouse.customer.customer_360_view",
        "owner": "alice",
        "description": "Denormalized per-customer 360 view across systems.",
        "classification": "secret",
        "data_category": "customer",
        "tags": ["customer", "360", "pii"],
        "row_count": 240112,
    },
    {
        "id": "asset.s3.marketing_events",
        "name": "marketing_events",
        "asset_type": "file",
        "source": "s3",
        "location": "s3://datagov-prod/marketing/events/*.parquet",
        "owner": "dave",
        "description": "Raw marketing campaign event stream (Parquet).",
        "classification": "internal",
        "data_category": "marketing",
        "tags": ["marketing", "events", "parquet"],
        "row_count": 12003300,
    },
    {
        "id": "asset.s3.raw_app_logs",
        "name": "raw_app_logs",
        "asset_type": "file",
        "source": "s3",
        "location": "s3://datagov-prod/logs/app/*.json.gz",
        "owner": "erin",
        "description": "Application server access logs, gzip-compressed JSON.",
        "classification": "secret",
        "data_category": "log",
        "tags": ["logs", "ops"],
        "row_count": 54022100,
    },
    {
        "id": "asset.api.crm_contacts",
        "name": "crm_contacts",
        "asset_type": "api",
        "source": "api",
        "location": "https://crm.internal/api/v1/contacts",
        "owner": "frank",
        "description": "CRM contacts feed consumed over REST.",
        "classification": "confidential",
        "data_category": "customer",
        "tags": ["crm", "contacts", "pii"],
        "row_count": 76543,
    },
    {
        "id": "asset.mysql.product_catalog",
        "name": "product_catalog",
        "asset_type": "table",
        "source": "mysql",
        "location": "datagov.public.product_catalog",
        "owner": "bob",
        "description": "Public product master data; safe for external exposure.",
        "classification": "public",
        "data_category": "marketing",
        "tags": ["product", "master"],
        "row_count": 12345,
    },
]

# Each entry: (asset_id, rule_name, dimension, status, score, details, days_ago)
QUALITY_RESULTS: list[tuple] = [
    # users_profile — one failing, one passing, one warning (three dimensions).
    ("asset.mysql.users_profile", "email_not_null", "completeness", "failed", "82.50",
     "1,203 rows missing email", 2),
    ("asset.mysql.users_profile", "user_id_unique", "uniqueness", "passed", "99.90",
     None, 3),
    ("asset.mysql.users_profile", "phone_format_valid", "validity", "warning", "88.00",
     "412 rows with non-E.164 phone numbers", 1),
    # orders — passing and failing.
    ("asset.mysql.orders", "order_id_unique", "uniqueness", "passed", "100.00",
     None, 1),
    ("asset.mysql.orders", "order_date_fresh", "timeliness", "failed", "61.00",
     "Latest partition is 3 days stale", 4),
    # sales_daily — passing.
    ("asset.hive.sales_daily", "revenue_not_null", "completeness", "passed", "98.20",
     None, 2),
    ("asset.hive.sales_daily", "order_date_fresh", "timeliness", "passed", "95.00",
     None, 1),
    # customer_360_view — warning + passing.
    ("asset.hive.customer_360_view", "consent_flag_present", "completeness", "warning",
     "73.40", "8,910 customers without a consent flag", 5),
    ("asset.hive.customer_360_view", "email_format_valid", "validity", "passed", "91.70",
     None, 2),
    # marketing_events — failing.
    ("asset.s3.marketing_events", "event_ts_fresh", "timeliness", "failed", "45.30",
     "Ingest lag over 24h on 2 of 7 shards", 3),
    # raw_app_logs — passing.
    ("asset.s3.raw_app_logs", "status_code_valid", "validity", "passed", "99.10",
     None, 1),
    # crm_contacts — warning.
    ("asset.api.crm_contacts", "contact_email_complete", "completeness", "warning",
     "84.60", "15% of contacts lack an email address", 2),
    # product_catalog — passing.
    ("asset.mysql.product_catalog", "sku_unique", "uniqueness", "passed", "100.00",
     None, 6),
]


def seed() -> None:
    """Reset and re-insert the demo dataset."""
    with SessionLocal() as session:
        # Idempotent reset: children first to satisfy the foreign key.
        session.query(QualityResult).delete()
        session.query(Asset).delete()
        session.flush()

        session.add_all(Asset(**row) for row in ASSETS)

        session.add_all(
            QualityResult(
                asset_id=asset_id,
                rule_name=rule,
                dimension=dimension,
                status=status,
                score=Decimal(score),
                details=details,
                checked_at=_ts(days=days_ago),
            )
            for asset_id, rule, dimension, status, score, details, days_ago
            in QUALITY_RESULTS
        )

        session.commit()

    print(f"Seeded {len(ASSETS)} assets and {len(QUALITY_RESULTS)} quality results.")


if __name__ == "__main__":
    seed()
