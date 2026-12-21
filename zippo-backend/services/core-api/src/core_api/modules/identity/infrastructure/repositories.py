"""SQLAlchemy repository adapters for the identity bounded context."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core_api.modules.identity.domain.models import (
    Address,
    PhoneVerification,
    Session,
    User,
    UserRole,
)
from core_api.modules.identity.infrastructure.models import (
    AddressORM,
    PhoneVerificationORM,
    SessionORM,
    UserORM,
    UserRoleORM,
)
from zippo_shared.domain.value_objects import GeoPoint, uuid7


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _as_utc_opt(dt: datetime | None) -> datetime | None:
    return _as_utc(dt) if dt is not None else None


class SqlAlchemyUserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: UUID) -> User | None:
        row = await self._session.get(UserORM, user_id)
        return self._to_domain(row) if row else None

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(UserORM).where(UserORM.email == email)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def save(self, user: User) -> None:
        row = await self._session.get(UserORM, user.id)
        now = datetime.now(UTC)
        if row is None:
            row = UserORM(
                id=user.id,
                email=user.email,
                password_hash=user.password_hash,
                full_name=user.full_name,
                phone=user.phone,
                phone_verified=user.phone_verified,
                is_active=user.is_active,
                created_at=user.created_at or now,
                roles=[
                    UserRoleORM(id=uuid7(), user_id=user.id, role=r.value, granted_at=now)
                    for r in user.roles
                ],
            )
            self._session.add(row)
        else:
            row.email = user.email
            row.password_hash = user.password_hash
            row.full_name = user.full_name
            row.phone = user.phone
            row.phone_verified = user.phone_verified
            row.is_active = user.is_active
            existing_roles = {r.role for r in row.roles}
            desired_roles = {r.value for r in user.roles}
            for role_name in desired_roles - existing_roles:
                row.roles.append(
                    UserRoleORM(id=uuid7(), user_id=user.id, role=role_name, granted_at=now)
                )
            row.roles[:] = [r for r in row.roles if r.role in desired_roles]
        await self._session.flush()

    @staticmethod
    def _to_domain(row: UserORM) -> User:
        return User(
            id=row.id,
            email=row.email,
            password_hash=row.password_hash,
            full_name=row.full_name,
            phone=row.phone,
            phone_verified=row.phone_verified,
            is_active=row.is_active,
            roles={UserRole(r.role) for r in row.roles},
            created_at=_as_utc(row.created_at),
        )


class SqlAlchemySessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_token_hash(self, token_hash: str) -> Session | None:
        stmt = select(SessionORM).where(SessionORM.refresh_token_hash == token_hash)
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(row) if row else None

    async def list_by_user(self, user_id: UUID) -> list[Session]:
        stmt = (
            select(SessionORM)
            .where(SessionORM.user_id == user_id)
            .order_by(SessionORM.created_at.desc())
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def get_by_id(self, session_id: UUID) -> Session | None:
        row = await self._session.get(SessionORM, session_id)
        return self._to_domain(row) if row else None

    async def save(self, session_entity: Session) -> None:
        row = await self._session.get(SessionORM, session_entity.id)
        if row is None:
            row = SessionORM(
                id=session_entity.id,
                user_id=session_entity.user_id,
                refresh_token_hash=session_entity.refresh_token_hash,
                device_label=session_entity.device_label,
                revoked_at=session_entity.revoked_at,
                expires_at=session_entity.expires_at,
                created_at=session_entity.created_at or datetime.now(UTC),
            )
            self._session.add(row)
        else:
            row.revoked_at = session_entity.revoked_at
            row.expires_at = session_entity.expires_at
        await self._session.flush()

    @staticmethod
    def _to_domain(row: SessionORM) -> Session:
        return Session(
            id=row.id,
            user_id=row.user_id,
            refresh_token_hash=row.refresh_token_hash,
            device_label=row.device_label,
            expires_at=_as_utc(row.expires_at),
            revoked_at=_as_utc_opt(row.revoked_at),
            created_at=_as_utc(row.created_at),
        )


class SqlAlchemyPhoneVerificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_latest_for_user(self, user_id: UUID) -> PhoneVerification | None:
        stmt = (
            select(PhoneVerificationORM)
            .where(PhoneVerificationORM.user_id == user_id)
            .order_by(PhoneVerificationORM.created_at.desc())
            .limit(1)
        )
        row = (await self._session.execute(stmt)).scalar_one_or_none()
        if row is None:
            return None
        return PhoneVerification(
            id=row.id,
            user_id=row.user_id,
            phone=row.phone,
            otp_hash=row.otp_hash,
            expires_at=_as_utc(row.expires_at),
            verified_at=_as_utc_opt(row.verified_at),
        )

    async def save(self, verification: PhoneVerification) -> None:
        row = await self._session.get(PhoneVerificationORM, verification.id)
        if row is None:
            row = PhoneVerificationORM(
                id=verification.id,
                user_id=verification.user_id,
                phone=verification.phone,
                otp_hash=verification.otp_hash,
                verified_at=verification.verified_at,
                expires_at=verification.expires_at,
                created_at=datetime.now(UTC),
            )
            self._session.add(row)
        else:
            row.verified_at = verification.verified_at
        await self._session.flush()


class SqlAlchemyAddressRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_user(self, user_id: UUID) -> list[Address]:
        stmt = select(AddressORM).where(AddressORM.user_id == user_id)
        rows = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(r) for r in rows]

    async def get_by_id(self, address_id: UUID) -> Address | None:
        row = await self._session.get(AddressORM, address_id)
        return self._to_domain(row) if row else None

    async def save(self, address: Address) -> None:
        row = AddressORM(
            id=address.id,
            user_id=address.user_id,
            label=address.label,
            barangay=address.barangay,
            street_line=address.street_line,
            landmark=address.landmark,
            lat=address.point.lat,
            lng=address.point.lng,
            created_at=datetime.now(UTC),
        )
        self._session.add(row)
        await self._session.flush()

    @staticmethod
    def _to_domain(row: AddressORM) -> Address:
        return Address(
            id=row.id,
            user_id=row.user_id,
            label=row.label,
            barangay=row.barangay,
            street_line=row.street_line,
            landmark=row.landmark,
            point=GeoPoint(lat=row.lat, lng=row.lng),
        )


class LoggingSmsOtpAdapter:
    """Development/staging SMS OTP adapter storing last sent OTP for test observability."""

    def __init__(self) -> None:
        self.last_otps: dict[str, str] = {}

    async def send_otp(self, phone: str, code: str) -> None:
        self.last_otps[phone] = code
