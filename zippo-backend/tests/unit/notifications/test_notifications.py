"""Unit tests for NotificationService escalation, opt-out, and job queue worker."""

from datetime import UTC, datetime

import pytest

from core_api.modules.identity.domain.models import User
from core_api.modules.identity.infrastructure.repositories import SqlAlchemyUserRepository
from worker_service.notifications.application import NotificationService
from worker_service.notifications.domain import NotificationChannel, NotificationStatus
from worker_service.notifications.infrastructure import (
    PostgresJobQueueAdapter,
    SqlAlchemyNotificationRepository,
    StubNotificationSender,
)
from zippo_shared.infrastructure.database import Base, build_engine, build_session_factory
from zippo_shared.infrastructure.system_clock import FixedClock, Uuid7Generator


@pytest.mark.asyncio
async def test_notification_escalation_opt_out_and_job_dedupe() -> None:
    engine = build_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = build_session_factory(engine)
    ids = Uuid7Generator()
    user_id = ids.next_id()
    now = datetime(2026, 11, 28, 9, 0, tzinfo=UTC)

    async with factory() as session:
        await SqlAlchemyUserRepository(session).save(
            User(id=user_id, email="mila@zippo.ph", password_hash="h", full_name="Mila")
        )
        repo = SqlAlchemyNotificationRepository(session)
        jobs = PostgresJobQueueAdapter(session)
        sender = StubNotificationSender(failing_channels={NotificationChannel.PUSH})
        svc = NotificationService(
            repo=repo,
            sender=sender,
            jobs=jobs,
            clock=FixedClock(now),
            ids=ids,
        )

        # Push fails -> escalates to SMS and succeeds
        recs = await svc.send_vendor_order_alert_with_escalation(
            vendor_owner_id=user_id,
            order_id=ids.next_id(),
        )
        assert [r.channel for r in recs] == [NotificationChannel.PUSH, NotificationChannel.SMS]
        assert recs[-1].status == NotificationStatus.DELIVERED

        # Opt-out suppresses occasion reminders
        await repo.set_opt_out(user_id=user_id, purpose="occasion_reminders", opted_out=True)
        rem = await svc.send_occasion_reminder(
            user_id=user_id,
            occasion="Birthday",
            recipient_name="Nanay",
        )
        assert rem.status == NotificationStatus.SUPPRESSED_OPT_OUT

        # Deduplicated job queue
        j1 = await svc.enqueue_notification_job(
            user_id=user_id,
            channel=NotificationChannel.EMAIL,
            template="order.receipt",
            payload={"order_code": "ZP-240118"},
            dedupe_key="receipt-ZP-240118",
        )
        j2 = await svc.enqueue_notification_job(
            user_id=user_id,
            channel=NotificationChannel.EMAIL,
            template="order.receipt",
            payload={"order_code": "ZP-240118"},
            dedupe_key="receipt-ZP-240118",
        )
        assert j1.id == j2.id
        assert await svc.process_next_job() is True
        assert await svc.process_next_job() is False
        await session.commit()

    await engine.dispose()
