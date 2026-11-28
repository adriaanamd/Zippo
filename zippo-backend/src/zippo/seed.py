"""Idempotent staging/development seed script for Olongapo City (PRD 17)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from zippo.config import get_settings
from zippo.modules.admin.domain import ConfigVersion, FeatureFlag
from zippo.modules.admin.infrastructure import (
    SqlAlchemyConfigVersionRepository,
    SqlAlchemyFeatureFlagRepository,
)
from zippo.modules.catalog.domain.models import Product, ProductTier, Vendor, VendorHours
from zippo.modules.catalog.infrastructure.models import VendorORM
from zippo.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorRepository,
)
from zippo.modules.dispatch.domain.models import Rider, RiderShift, ServiceZone, ShiftStatus
from zippo.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyRiderRepository,
    SqlAlchemyRiderShiftRepository,
    SqlAlchemyServiceZoneRepository,
)
from zippo.modules.identity.domain.models import User, UserRole
from zippo.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from zippo.modules.identity.infrastructure.security import Argon2PasswordHasher
from zippo.shared.domain.value_objects import GeoPoint, Money, uuid7
from zippo.shared.infrastructure.database import build_engine, build_session_factory


async def seed_staging_data(session: AsyncSession) -> None:
    """Populate realistic Olongapo City vendors, products, zones, riders, and configs."""
    existing = (await session.execute(select(VendorORM).limit(1))).scalar_one_or_none()
    if existing is not None:
        return

    hasher = Argon2PasswordHasher()
    pw_hash = hasher.hash("ZippoStagingPass!2026")
    now = datetime.now(UTC)

    user_repo = SqlAlchemyUserRepository(session)
    vendor_repo = SqlAlchemyVendorRepository(session)
    product_repo = SqlAlchemyProductRepository(session)
    rider_repo = SqlAlchemyRiderRepository(session)
    shift_repo = SqlAlchemyRiderShiftRepository(session)
    zone_repo = SqlAlchemyServiceZoneRepository(session)

    # Service zones (Olongapo City districts)
    for name, fee, poly in [
        (
            "Central Olongapo",
            6000,
            [(14.820, 120.270), (14.848, 120.270), (14.848, 120.298), (14.820, 120.298)],
        ),
        (
            "Barretto & Kalaklan",
            8000,
            [(14.835, 120.250), (14.868, 120.250), (14.868, 120.280), (14.835, 120.280)],
        ),
    ]:
        await zone_repo.save(
            ServiceZone(id=uuid7(), name=name, base_fee=Money(centavos=fee), polygon=poly)
        )

    # Ops Admin
    admin_id = uuid7()
    await user_repo.save(
        User(
            id=admin_id,
            email="ops@zippo.local",
            password_hash=pw_hash,
            full_name="Ana Ops",
            phone="+639170000001",
            phone_verified=True,
            roles={UserRole.OPS_ADMIN, UserRole.SUPER_ADMIN},
            created_at=now,
        )
    )

    # Sample Buyer
    await user_repo.save(
        User(
            id=uuid7(),
            email="mika@zippo.local",
            password_hash=pw_hash,
            full_name="Mika Santos",
            phone="+639171232048",
            phone_verified=True,
            roles={UserRole.BUYER},
            created_at=now,
        )
    )

    # Vendors & Products aligned with Olongapo local shops
    vendors_spec = [
        ("Harbor Blooms", "East Bajac-Bajac", 14.8350, 120.2830),
        ("Mila's Bakehouse", "West Bajac-Bajac", 14.8320, 120.2810),
        ("Subic Cacao Co.", "Kalaklan", 14.8410, 120.2730),
        ("Sunday Studio", "Barretto", 14.8535, 120.2640),
    ]
    vendor_ids: dict[str, object] = {}
    for idx, (shop, area, lat, lng) in enumerate(vendors_spec):
        owner_id = uuid7()
        await user_repo.save(
            User(
                id=owner_id,
                email=f"vendor{idx + 1}@zippo.local",
                password_hash=pw_hash,
                full_name=f"{shop} Owner",
                phone=f"+63917000010{idx}",
                phone_verified=True,
                roles={UserRole.VENDOR_OWNER},
                created_at=now,
            )
        )
        v = Vendor(
            id=uuid7(),
            owner_user_id=owner_id,
            shop_name=shop,
            description=f"Local Olongapo shop in {area}",
            area=area,
            address_line=f"{10 + idx * 4} Rizal Ave, {area}",
            point=GeoPoint(lat=lat, lng=lng),
            is_local=True,
            hours=[
                VendorHours(weekday=d, open_time=time(7, 0), close_time=time(21, 0))
                for d in range(7)
            ],
        )
        v.approve()
        await vendor_repo.save(v)
        vendor_ids[shop] = v.id

    products_spec = [
        (
            "Harbor Blooms",
            "Flowers",
            "Blush Garden Bouquet",
            48000,
            45,
            ProductTier.STANDARD,
            False,
            "",
        ),
        (
            "Mila's Bakehouse",
            "Cakes",
            "Celebration Mini Cake",
            52000,
            120,
            ProductTier.STANDARD,
            True,
            "Wheat, dairy, eggs",
        ),
        (
            "Subic Cacao Co.",
            "Chocolates",
            "Cacao Keepsake Box",
            39500,
            30,
            ProductTier.BUDGET,
            True,
            "Dairy, tree nuts",
        ),
        (
            "Sunday Studio",
            "Gift Sets",
            "Slow Morning Set",
            78000,
            60,
            ProductTier.PREMIUM,
            False,
            "",
        ),
        (
            "Harbor Blooms",
            "Flowers",
            "Classic Red Roses",
            92000,
            60,
            ProductTier.PREMIUM,
            False,
            "",
        ),
        (
            "Mila's Bakehouse",
            "Pastries",
            "Butter Cookie Tin",
            26000,
            15,
            ProductTier.BUDGET,
            True,
            "Wheat, dairy",
        ),
    ]
    for shop, cat, name, price_c, prep, tier, is_food, allergen in products_spec:
        await product_repo.save(
            Product(
                id=uuid7(),
                vendor_id=vendor_ids[shop],  # type: ignore[arg-type]
                category_name=cat,
                name=name,
                description=f"Curated {cat.lower()} gift from {shop}",
                price=Money(centavos=price_c),
                lead_time_minutes=prep,
                stock_qty=12,
                tier=tier,
                is_food=is_food,
                allergen_info=allergen,
                occasion_tags=["Birthday", "Anniversary", "Thank you", "Congratulations"],
                recipient_tags=["Close friend", "Partner", "Parent", "Colleague"],
                style_tags=["warm", "classic"],
                created_at=now,
            )
        )

    # Verified Online Riders
    for idx, r_name in enumerate(["Marco Dela Cruz", "Paolo Reyes"]):
        uid = uuid7()
        await user_repo.save(
            User(
                id=uid,
                email=f"rider{idx + 1}@zippo.local",
                password_hash=pw_hash,
                full_name=r_name,
                phone=f"+63918000020{idx}",
                phone_verified=True,
                roles={UserRole.RIDER},
                created_at=now,
            )
        )
        rider = Rider(id=uuid7(), user_id=uid, full_name=r_name)
        rider.verify()
        await rider_repo.save(rider)
        await shift_repo.save(
            RiderShift(id=uuid7(), rider_id=rider.id, status=ShiftStatus.ONLINE, started_at=now)
        )

    await SqlAlchemyConfigVersionRepository(session).save(
        ConfigVersion(
            id=uuid7(),
            version_tag="v1.4",
            payload={"offer_timeout_seconds": 45, "cod_cap_centavos": 150000},
            created_by=admin_id,
            created_at=now,
        )
    )
    await SqlAlchemyFeatureFlagRepository(session).save(
        FeatureFlag(key="m2.content_recommender", enabled=True, updated_at=now)
    )
    await session.commit()


async def main() -> None:
    settings = get_settings()
    engine = build_engine(settings.database_url)
    factory = build_session_factory(engine)
    try:
        async with factory() as session:
            await seed_staging_data(session)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
