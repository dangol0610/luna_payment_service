from uuid import UUID

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.payment.models import Payment
from src.apps.payment.schemas import CreatePaymentDTO


class PaymentRepository:
    """Repository for payment operations."""

    async def create_payment(
        self,
        session: AsyncSession,
        payment_data: CreatePaymentDTO,
        idempotency_key: UUID,
    ) -> Payment:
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
            .returning(Payment)
        )
        result = await session.execute(stmt)
        return result.scalar_one()
