from uuid import UUID

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.outbox.repository import OutboxRepository
from src.apps.payment.repository import PaymentRepository
from src.apps.payment.schemas import CreatePaymentDTO, PaymentResponse


class PaymentService:
    """Service for payment operations. It interacts with the payment repository and outbox repository."""

    def __init__(self, payment_repo: PaymentRepository, outbox_repo: OutboxRepository):
        self.payment_repo = payment_repo
        self.outbox_repo = outbox_repo

    async def create_payment(
        self,
        session: AsyncSession,
        idempotency_key: UUID,
        payment_data: CreatePaymentDTO,
    ) -> PaymentResponse:
        payment = await self.payment_repo.create_payment(
            session=session,
            payment_data=payment_data,
            idempotency_key=idempotency_key,
        )
        logger.info(f"Payment created: {payment.id}")

        outbox_message = await self.outbox_repo.create_outbox_message(
            session=session,
            payment_id=payment.id,
            event_type="payment.created",
            payload={"payment_id": str(payment.id)},
        )
        logger.info(f"Outbox message created: {outbox_message.id}")

        await session.commit()

        return PaymentResponse.model_validate(payment)
