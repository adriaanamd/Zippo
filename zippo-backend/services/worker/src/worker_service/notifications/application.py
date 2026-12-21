"""Notification dispatch, vendor alert escalation (push->SMS->ops call), and job runner."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from worker_service.notifications.domain import (
    BackgroundJob,
    JobQueuePort,
    NotificationChannel,
    NotificationRecord,
    NotificationRepository,
    NotificationSenderPort,
    NotificationStatus,
)
from zippo_shared.application.ports import Clock, IdGenerator


class NotificationService:
    """Implements FR-NOT-01, FR-NOT-02 escalation, and FR-NOT-03 opt-out checks."""

    def __init__(
        self,
        *,
        repo: NotificationRepository,
        sender: NotificationSenderPort,
        jobs: JobQueuePort,
        clock: Clock,
        ids: IdGenerator,
    ) -> None:
        self._repo = repo
        self._sender = sender
        self._jobs = jobs
        self._clock = clock
        self._ids = ids

    async def send_transactional(
        self,
        *,
        user_id: UUID,
        channel: NotificationChannel,
        template: str,
        payload: dict[str, Any],
    ) -> NotificationRecord:
        ok = await self._sender.send(
            user_id=user_id,
            channel=channel,
            template=template,
            payload=payload,
        )
        rec = NotificationRecord(
            id=self._ids.next_id(),
            user_id=user_id,
            channel=channel,
            template=template,
            status=NotificationStatus.DELIVERED if ok else NotificationStatus.RETRYING,
            payload=payload,
            created_at=self._clock.now(),
        )
        await self._repo.save(rec)
        return rec

    async def send_vendor_order_alert_with_escalation(
        self,
        *,
        vendor_owner_id: UUID,
        order_id: UUID,
    ) -> list[NotificationRecord]:
        """FR-NOT-02: push -> SMS -> ops call escalation path."""
        records: list[NotificationRecord] = []
        for channel in (
            NotificationChannel.PUSH,
            NotificationChannel.SMS,
            NotificationChannel.OPS_CALL,
        ):
            rec = await self.send_transactional(
                user_id=vendor_owner_id,
                channel=channel,
                template="vendor.new_order_alert",
                payload={"order_id": str(order_id)},
            )
            records.append(rec)
            if rec.status == NotificationStatus.DELIVERED:
                break
        return records

    async def send_occasion_reminder(
        self,
        *,
        user_id: UUID,
        occasion: str,
        recipient_name: str,
    ) -> NotificationRecord:
        """FR-NOT-03: honor marketing/reminder opt-out preferences."""
        if await self._repo.is_opted_out(user_id=user_id, purpose="occasion_reminders"):
            rec = NotificationRecord(
                id=self._ids.next_id(),
                user_id=user_id,
                channel=NotificationChannel.EMAIL,
                template="buyer.occasion_reminder",
                status=NotificationStatus.SUPPRESSED_OPT_OUT,
                payload={"occasion": occasion, "recipient_name": recipient_name},
                created_at=self._clock.now(),
            )
            await self._repo.save(rec)
            return rec
        return await self.send_transactional(
            user_id=user_id,
            channel=NotificationChannel.EMAIL,
            template="buyer.occasion_reminder",
            payload={"occasion": occasion, "recipient_name": recipient_name},
        )

    async def enqueue_notification_job(
        self,
        *,
        user_id: UUID,
        channel: NotificationChannel,
        template: str,
        payload: dict[str, Any],
        dedupe_key: str,
    ) -> BackgroundJob:
        return await self._jobs.enqueue(
            job_type="send_notification",
            payload={
                "user_id": str(user_id),
                "channel": channel.value,
                "template": template,
                "data": payload,
            },
            dedupe_key=dedupe_key,
        )

    async def process_next_job(self) -> bool:
        job = await self._jobs.claim_next_due()
        if job is None:
            return False
        try:
            if job.job_type == "send_notification":
                await self.send_transactional(
                    user_id=UUID(str(job.payload["user_id"])),
                    channel=NotificationChannel(str(job.payload["channel"])),
                    template=str(job.payload["template"]),
                    payload=dict(job.payload.get("data", {})),
                )
            await self._jobs.mark_done(job.id)
        except Exception as exc:
            await self._jobs.mark_failed(job.id, str(exc))
        return True
