"""Idempotent staging/development seed script for Olongapo City (PRD 17)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core_api.modules.admin.domain import ConfigVersion, FeatureFlag
from core_api.modules.admin.infrastructure import (
    SqlAlchemyConfigVersionRepository,
    SqlAlchemyFeatureFlagRepository,
)
from core_api.modules.catalog.domain.models import (
    Product,
    ProductTier,
    Vendor,
    VendorHours,
    VendorMember,
)
from core_api.modules.catalog.infrastructure.models import VendorORM
from core_api.modules.catalog.infrastructure.repositories import (
    SqlAlchemyProductRepository,
    SqlAlchemyVendorMemberRepository,
    SqlAlchemyVendorRepository,
)
from core_api.modules.identity.domain.models import User, UserRole
from core_api.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from core_api.modules.identity.infrastructure.security import Argon2PasswordHasher
from mobility_api.modules.dispatch.domain.models import Rider, RiderShift, ServiceZone, ShiftStatus
from mobility_api.modules.dispatch.infrastructure.repositories import (
    SqlAlchemyRiderRepository,
    SqlAlchemyRiderShiftRepository,
    SqlAlchemyServiceZoneRepository,
)
from zippo_shared.config import get_settings
from zippo_shared.domain.value_objects import GeoPoint, Money, uuid7
from zippo_shared.infrastructure.database import build_engine, build_session_factory

DEMO_PASSWORDS = {
    "buyer": "ZippoBuyer!2026",
    "vendor_owner": "ZippoVendor!2026",
    "vendor_staff": "ZippoStaff!2026",
    "rider": "ZippoRider!2026",
    "ops_admin": "ZippoOps!2026",
    "super_admin": "ZippoSuperAdmin!2026",
}


async def _ensure_demo_user(
    repo: SqlAlchemyUserRepository,
    hasher: Argon2PasswordHasher,
    *,
    email: str,
    password: str,
    full_name: str,
    phone: str,
    roles: set[UserRole],
    now: datetime,
) -> User:
    user = await repo.get_by_email(email)
    if user is None:
        user = User(
            id=uuid7(),
            email=email,
            password_hash=hasher.hash(password),
            full_name=full_name,
            phone=phone,
            phone_verified=True,
            roles=roles,
            created_at=now,
        )
    else:
        user.password_hash = hasher.hash(password)
        user.full_name = full_name
        user.phone = phone
        user.phone_verified = True
        user.roles = roles
    await repo.save(user)
    return user


async def _ensure_role_accounts(
    repo: SqlAlchemyUserRepository,
    hasher: Argon2PasswordHasher,
    now: datetime,
) -> dict[str, User]:
    return {
        "buyer": await _ensure_demo_user(
            repo,
            hasher,
            email="mika@zippo.local",
            password=DEMO_PASSWORDS["buyer"],
            full_name="Mika Santos",
            phone="+639171232048",
            roles={UserRole.BUYER},
            now=now,
        ),
        "ops_admin": await _ensure_demo_user(
            repo,
            hasher,
            email="ops@zippo.local",
            password=DEMO_PASSWORDS["ops_admin"],
            full_name="Ana Ops",
            phone="+639170000001",
            roles={UserRole.OPS_ADMIN},
            now=now,
        ),
        "super_admin": await _ensure_demo_user(
            repo,
            hasher,
            email="superadmin@zippo.local",
            password=DEMO_PASSWORDS["super_admin"],
            full_name="Miguel Super Admin",
            phone="+639170000002",
            roles={UserRole.SUPER_ADMIN},
            now=now,
        ),
        "vendor_staff": await _ensure_demo_user(
            repo,
            hasher,
            email="vendor.staff@zippo.local",
            password=DEMO_PASSWORDS["vendor_staff"],
            full_name="Jamie Vendor Staff",
            phone="+639170000003",
            roles={UserRole.VENDOR_STAFF},
            now=now,
        ),
        "vendor_owner": await _ensure_demo_user(
            repo,
            hasher,
            email="vendor1@zippo.local",
            password=DEMO_PASSWORDS["vendor_owner"],
            full_name="Harbor Blooms Owner",
            phone="+639170000100",
            roles={UserRole.VENDOR_OWNER},
            now=now,
        ),
        "rider": await _ensure_demo_user(
            repo,
            hasher,
            email="rider1@zippo.local",
            password=DEMO_PASSWORDS["rider"],
            full_name="Marco Dela Cruz",
            phone="+639180000200",
            roles={UserRole.RIDER},
            now=now,
        ),
    }


async def _ensure_demo_vendor_staff(
    session: AsyncSession,
    accounts: dict[str, User],
) -> None:
    vendor = await SqlAlchemyVendorRepository(session).get_by_owner(accounts["vendor_owner"].id)
    if vendor is None:
        return
    await SqlAlchemyVendorMemberRepository(session).save(
        VendorMember(
            id=uuid7(),
            vendor_id=vendor.id,
            user_id=accounts["vendor_staff"].id,
            role=UserRole.VENDOR_STAFF.value,
        )
    )


async def seed_staging_data(session: AsyncSession) -> None:
    """Populate realistic Olongapo City vendors, products, zones, riders, and configs."""
    hasher = Argon2PasswordHasher()
    now = datetime.now(UTC)
    user_repo = SqlAlchemyUserRepository(session)
    existing = (await session.execute(select(VendorORM).limit(1))).scalar_one_or_none()
    if existing is not None:
        accounts = await _ensure_role_accounts(user_repo, hasher, now)
        await _ensure_demo_vendor_staff(session, accounts)
        await session.commit()
        return

    role_accounts = await _ensure_role_accounts(user_repo, hasher, now)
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

    admin_id = role_accounts["ops_admin"].id

    # Vendors & Products aligned with Olongapo local shops
    vendors_spec = [
        ("Harbor Blooms", "East Bajac-Bajac", 14.835, 120.283, "Flowers", "flowers", 8),
        ("Mila's Bakehouse", "West Bajac-Bajac", 14.832, 120.281, "Cakes", "cakes", 8),
        ("Subic Cacao Co.", "Kalaklan", 14.841, 120.273, "Chocolates", "chocolates", 8),
        ("Sunday Studio", "Barretto", 14.8535, 120.264, "Gift Sets", "gift-sets", 8),
        ("Green Corner Studio", "Magsaysay", 14.837, 120.286, "Gift Sets", "plants", 8),
        ("The Pantry Cart", "Downtown Olongapo", 14.838, 120.284, "Pastries", "pastries", 8),
        ("Amber & Wick", "East Tapinac", 14.844, 120.289, "Gift Sets", "gift-sets", 8),
        ("Seaside Sweets", "Olongapo West", 14.829, 120.274, "Cakes", "cakes", 8),
        ("Petal & Pine", "Gordon Heights", 14.847, 120.278, "Flowers", "flowers", 8),
        ("The Little Jar", "East Bajac-Bajac", 14.836, 120.282, "Chocolates", "chocolates", 8),
        ("Solace Tea & Things", "Barretto", 14.855, 120.262, "Gift Sets", "gift-sets", 7),
        ("Rosie's Oven", "Sta. Rita", 14.833, 120.287, "Pastries", "pastries", 7),
        ("Moss & Morning", "New Cabalan", 14.862, 120.275, "Gift Sets", "plants", 7),
        ("The Celebration Table", "West Bajac-Bajac", 14.831, 120.279, "Cakes", "cakes", 7),
        ("Cacao Tide", "Kalaklan", 14.842, 120.271, "Chocolates", "chocolates", 7),
        ("Paper Moon Keepsakes", "Central Olongapo", 14.839, 120.291, "Gift Sets", "gift-sets", 7),
        ("Isla Blooms", "Old Cabalan", 14.858, 120.286, "Flowers", "flowers", 7),
        ("Sunroom Bakes", "East Tapinac", 14.845, 120.288, "Pastries", "pastries", 7),
        ("Kinfolk Plant Bar", "Gordon Heights", 14.849, 120.279, "Gift Sets", "plants", 7),
        ("Good Day Gifting", "Central Olongapo", 14.840, 120.289, "Gift Sets", "gift-sets", 7),
    ]
    assert len(vendors_spec) == 20
    assert sum(spec[-1] for spec in vendors_spec) == 150
    vendor_ids: dict[str, object] = {}
    for idx, (shop, area, lat, lng, _category, _image_key, _item_count) in enumerate(vendors_spec):
        owner = await _ensure_demo_user(
            user_repo,
            hasher,
            email=f"vendor{idx + 1}@zippo.local",
            password=DEMO_PASSWORDS["vendor_owner"],
            full_name=f"{shop} Owner",
            phone=f"+63917000010{idx}",
            roles={UserRole.VENDOR_OWNER},
            now=now,
        )
        owner_id = owner.id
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
    await _ensure_demo_vendor_staff(session, role_accounts)

    name_parts = {
        "Flowers": (
            [
                "Blush",
                "Sunset",
                "Garden",
                "Rosy",
                "Meadow",
                "Coastal",
                "Petal",
                "Wild",
                "Golden",
                "Soft",
            ],
            ["Garden Bouquet", "Rose Posy", "Seasonal Stems"],
        ),
        "Cakes": (
            [
                "Celebration",
                "Velvet",
                "Citrus",
                "Strawberry",
                "Caramel",
                "Vanilla",
                "Berry",
                "Cocoa",
                "Sunshine",
                "Little",
            ],
            ["Mini Cake", "Layer Cake", "Party Cake"],
        ),
        "Chocolates": (
            [
                "Cacao",
                "Salted",
                "Dark",
                "Golden",
                "Hazelnut",
                "Sea Salt",
                "Truffle",
                "Malted",
                "Caramel",
                "Velvet",
            ],
            ["Keepsake Box", "Bonbon Set", "Cacao Tin"],
        ),
        "Gift Sets": (
            [
                "Slow Morning",
                "Soft Landing",
                "Sunday",
                "Green Room",
                "Little Ritual",
                "Good Energy",
                "Desk Day",
                "Homebody",
                "Fresh Start",
                "Kindred",
            ],
            ["Set", "Care Kit", "Bundle"],
        ),
        "Pastries": (
            [
                "Butter",
                "Morning",
                "Cinnamon",
                "Honey",
                "Golden",
                "Berry",
                "Coconut",
                "Classic",
                "Fresh",
                "Sunday",
            ],
            ["Cookie Tin", "Pastry Box", "Baker's Dozen"],
        ),
    }
    price_base = {
        "Flowers": 420,
        "Cakes": 480,
        "Chocolates": 295,
        "Gift Sets": 580,
        "Pastries": 220,
    }
    legacy_names = {
        ("Harbor Blooms", 0): "Blush Garden Bouquet",
        ("Mila's Bakehouse", 0): "Celebration Mini Cake",
        ("Subic Cacao Co.", 0): "Cacao Keepsake Box",
        ("Sunday Studio", 0): "Slow Morning Set",
        ("Harbor Blooms", 1): "Classic Red Roses",
        ("Mila's Bakehouse", 1): "Butter Cookie Tin",
    }
    products_spec: list[tuple[str, str, str, int, int, ProductTier, bool, str, str]] = []
    for vendor_idx, (
        shop,
        _area,
        _lat,
        _lng,
        category,
        image_key,
        item_count,
    ) in enumerate(vendors_spec):
        adjectives, products = name_parts[category]
        is_food = category in {"Cakes", "Chocolates", "Pastries"}
        for item_idx in range(item_count):
            name = legacy_names.get((shop, item_idx))
            if name is None:
                product_idx = item_idx // len(adjectives)
                name = f"{adjectives[item_idx % len(adjectives)]} {products[product_idx]}"
            item_category = "Pastries" if name == "Butter Cookie Tin" else category
            price_php = price_base[item_category] + item_idx * 55 + vendor_idx * 7
            prep = 30 + (item_idx % 4) * 30
            tier = (
                ProductTier.BUDGET
                if price_php < 400
                else ProductTier.PREMIUM if price_php > 850 else ProductTier.STANDARD
            )
            allergen = (
                "Contains wheat, dairy, eggs; may contain tree nuts" if is_food else ""
            )
            products_spec.append(
                (
                    shop,
                    item_category,
                    name,
                    price_php * 100,
                    prep,
                    tier,
                    is_food,
                    allergen,
                    image_key,
                )
            )
    assert len(products_spec) == 150

    for shop, cat, name, price_c, prep, tier, is_food, allergen, image_key in products_spec:
        await product_repo.save(
            Product(
                id=uuid7(),
                vendor_id=vendor_ids[shop],  # type: ignore[arg-type]
                category_name=cat,
                name=name,
                description=f"Curated {cat.lower()} gift from {shop}",
                image_url=f"/catalog/{image_key}.png",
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
        rider_user = await _ensure_demo_user(
            user_repo,
            hasher,
            email=f"rider{idx + 1}@zippo.local",
            password=DEMO_PASSWORDS["rider"],
            full_name=r_name,
            phone=f"+63918000020{idx}",
            roles={UserRole.RIDER},
            now=now,
        )
        rider = Rider(id=uuid7(), user_id=rider_user.id, full_name=r_name)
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
    engine = build_engine(
        settings.database_url,
        search_path=settings.db_search_path or "core,mobility,worker,public",
    )
    factory = build_session_factory(engine)
    try:
        async with factory() as session:
            await seed_staging_data(session)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
