from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.payment.models import Payment, PaymentStatus
from src.apps.payment.schemas import CreatePaymentDTO
from src.utils.exceptions import DatabaseError, PaymentNotFoundError


class PaymentRepository:
    """Repository for payment operations."""

    async def create_payment(
        self,
        session: AsyncSession,
        payment_data: CreatePaymentDTO,
        idempotency_key: UUID,
    ) -> Payment | None:
        """Create a new payment."""
        try:
            stmt = (
                insert(Payment)
                .values(
                    amount=payment_data.amount,
                    currency=payment_data.currency,
                    description=payment_data.description,
                    webhook_url=payment_data.webhook_url,
                    meta=payment_data.meta,
                    idempotency_key=idempotency_key,
                )
                .on_conflict_do_nothing(index_elements=[Payment.idempotency_key])
                .returning(Payment)
            )
            result = await session.execute(stmt)
        except SQLAlchemyError:
            raise DatabaseError
        return result.scalar_one_or_none()

    async def get_payment_by_id(
        self,
        session: AsyncSession,
        payment_id: UUID,
    ) -> Payment | None:
        """Get a payment by payment ID."""
        try:
            result = await session.execute(
                select(Payment).where(Payment.id == payment_id)
            )
        except SQLAlchemyError:
            raise DatabaseError
        return result.scalar_one_or_none()

    async def get_payment_by_idempotency_key(
        self,
        session: AsyncSession,
        idempotency_key: UUID,
    ) -> Payment | None:
        """Get a payment by idempotency key."""
        try:
            result = await session.execute(
                select(Payment).where(Payment.idempotency_key == idempotency_key)
            )
        except SQLAlchemyError:
            raise DatabaseError
        return result.scalar_one_or_none()

    async def update_payment_status(
        self,
        session: AsyncSession,
        payment_id: UUID,
        status: PaymentStatus,
    ) -> Payment:
        """Update the status of a payment."""
        try:
            if not await self.get_payment_by_id(session, payment_id):
                raise PaymentNotFoundError
            stmt = (
                update(Payment)
                .where(Payment.id == payment_id)
                .values(status=status, processed_at=func.now())
                .returning(Payment)
            )
            result = await session.execute(stmt)
        except PaymentNotFoundError:
            raise
        except SQLAlchemyError:
            raise DatabaseError
        return result.scalar_one()
