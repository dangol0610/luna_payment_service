from uuid import UUID

from sqlalchemy import func, insert, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.outbox.models import OutboxMessage, OutboxMessageStatus
from src.utils.exceptions import DatabaseError


class OutboxRepository:
    """Repository for the outbox pattern."""

    async def create_outbox_message(
        self,
        session: AsyncSession,
        payment_id: UUID,
        event_type: str,
        payload: dict,
    ):
        """Create an outbox message."""
        try:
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
        except SQLAlchemyError:
            raise DatabaseError
        return result.scalar_one()

    async def get_pending_messages(self, session: AsyncSession) -> list[OutboxMessage]:
        try:
            """Get pending messages from the outbox. Uses FOR UPDATE SKIP LOCKED to avoid blocking."""
            stmt = (
                select(OutboxMessage)
                .where(OutboxMessage.status == OutboxMessageStatus.PENDING)
                .order_by(OutboxMessage.created_at)
                .limit(20)
                .with_for_update(skip_locked=True)
            )
            result = await session.execute(stmt)
        except SQLAlchemyError:
            raise DatabaseError
        return list(result.scalars().all())

    async def mark_published(self, session: AsyncSession, message_id: UUID) -> None:
        """Mark a message as published."""
        try:
            stmt = (
                update(OutboxMessage)
                .where(OutboxMessage.id == message_id)
                .values(status=OutboxMessageStatus.PUBLISHED, published_at=func.now())
            )
            await session.execute(stmt)
        except SQLAlchemyError:
            raise DatabaseError

    async def mark_failed(
        self,
        session: AsyncSession,
        message_id: UUID,
        error_msg: str,
    ) -> None:
        """Mark a message as failed."""
        try:
            stmt = (
                update(OutboxMessage)
                .where(OutboxMessage.id == message_id)
                .values(
                    status=OutboxMessageStatus.FAILED,
                    error_message=error_msg,
                )
            )
            await session.execute(stmt)
        except SQLAlchemyError:
            raise DatabaseError

    async def increment_retry_count(
        self,
        session: AsyncSession,
        message_id: UUID,
    ) -> None:
        """Increment the retry count for a message."""
        try:
            stmt = (
                update(OutboxMessage)
                .where(OutboxMessage.id == message_id)
                .values(retry_count=OutboxMessage.retry_count + 1)
            )
            await session.execute(stmt)
        except SQLAlchemyError:
            raise DatabaseError
