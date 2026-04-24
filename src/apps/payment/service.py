from uuid import UUID

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.outbox.repository import OutboxRepository
from src.apps.payment.repository import PaymentRepository
from src.apps.payment.schemas import (
    CreatePaymentDTO,
    PaymentDetailResponse,
    PaymentResponse,
)
from src.utils.exceptions import DatabaseError, PaymentNotFoundError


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
        """Create a new payment or return an existing one based on the idempotency key."""
        try:
            payment = await self.payment_repo.create_payment(
                session=session,
                payment_data=payment_data,
                idempotency_key=idempotency_key,
            )
            if not payment:
                existing_payment = (
                    await self.payment_repo.get_payment_by_idempotency_key(
                        session=session,
                        idempotency_key=idempotency_key,
                    )
                )
                if existing_payment:
                    logger.info(
                        f"Payment found by idempotency_key: {existing_payment.id}"
                    )
                    return PaymentResponse.model_validate(existing_payment)
                else:
                    raise DatabaseError(
                        "Error creating payment, no existing payment found"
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
        except DatabaseError:
            await session.rollback()
            logger.exception("Database error occurred while creating payment")
            raise

        return PaymentResponse.model_validate(payment)

    async def get_payment_by_id(
        self,
        session: AsyncSession,
        payment_id: UUID,
    ) -> PaymentDetailResponse:
        """Get a payment by payment ID."""
        try:
            payment = await self.payment_repo.get_payment_by_id(
                session=session,
                payment_id=payment_id,
            )
            if payment is None:
                raise PaymentNotFoundError(f"Payment not found: {payment_id}")
        except DatabaseError:
            logger.exception("Database error occurred while getting payment")
            raise

        return PaymentDetailResponse.model_validate(payment)
