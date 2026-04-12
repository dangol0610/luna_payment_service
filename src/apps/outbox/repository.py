from uuid import UUID

from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from apps.outbox.models import OutboxMessage, OutboxMessageStatus


class OutboxRepository:
    """Repository for the outbox pattern."""

    async def create_outbox_message(
        self,
        session: AsyncSession,
        payment_id: UUID,
        event_type: str,
        payload: dict,
    ):
        stmt = (
            insert(OutboxMessage)
            .values(
                payment_id=payment_id,
                event_type=event_type,
                payload=payload,
            )
            .returning(OutboxMessage)
        )
        result = await session.execute(stmt)
        return result.scalar_one()

    async def get_pending_messages(self, session: AsyncSession) -> list[OutboxMessage]:
        stmt = (
            select(OutboxMessage)
            .where(OutboxMessage.status == OutboxMessageStatus.PENDING)
            .order_by(OutboxMessage.created_at)
            .limit(20)
            .with_for_update(skip_locked=True)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def mark_published(self, session: AsyncSession, message_id: UUID) -> None:
        stmt = (
            update(OutboxMessage)
            .where(OutboxMessage.id == message_id)
            .values(status=OutboxMessageStatus.PUBLISHED, published_at=func.now())
        )
        await session.execute(stmt)

    async def mark_failed(
        self,
        session: AsyncSession,
        message_id: UUID,
        error_msg: str,
    ) -> None:
        stmt = (
            update(OutboxMessage)
            .where(OutboxMessage.id == message_id)
            .values(
                status=OutboxMessageStatus.FAILED,
                published_at=func.now(),
                error_msg=error_msg,
                retry_count=OutboxMessage.retry_count + 1,
            )
        )
        await session.execute(stmt)
