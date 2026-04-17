import asyncio
import random
from uuid import UUID

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from tenacity import RetryError

from src.apps.faststream.consumer.webhook import WebhookService
from src.apps.faststream.schemas import PaymentCreatedMessage
from src.apps.payment.models import PaymentStatus
from src.apps.payment.repository import PaymentRepository
from src.utils.exceptions import (
    DatabaseError,
    PaymentNotFoundError,
    PaymentProcessingError,
    WebhookDeliveryError,
)


class PaymentConsumerService:
    """
    Service for processing payments and sending webhooks.
    """

    def __init__(self, payment_repo: PaymentRepository, webhook: WebhookService):
        self.payment_repo = payment_repo
        self.webhook = webhook

    async def payment_process(self, msg: PaymentCreatedMessage, session: AsyncSession):
        """
        Processes a payment and sends a webhook for the status update.

        Args:
            msg (PaymentCreatedMessage): The payment creation message.
            session (AsyncSession): The database session.
        """
        try:
            payment = await self.payment_repo.get_payment_by_id(session, msg.payment_id)
            if not payment:
                raise PaymentNotFoundError(f"Payment {msg.payment_id} not found")

            delay = random.uniform(2, 5)
            await asyncio.sleep(delay)

            if random.random() < 0.1:
                await session.rollback()
                raise PaymentProcessingError(
                    f"Payment {msg.payment_id} failed to process"
                )

            await self.payment_repo.update_payment_status(
                session=session,
                payment_id=payment.id,
                status=PaymentStatus.SUCCEEDED,
            )
            await session.commit()
        except DatabaseError:
            logger.exception(
                f"Database error while processing payment {msg.payment_id}"
            )
            await session.rollback()
            raise
        try:
            await self.webhook.send(
                payment_id=payment.id,
                status=PaymentStatus.SUCCEEDED,
                webhook_url=payment.webhook_url,
            )
        except RetryError:
            logger.exception(
                f"Webhook delivery failed for payment {msg.payment_id} after retries"
            )
            raise WebhookDeliveryError(
                f"Webhook delivery failed for payment {msg.payment_id} after retries"
            )

    async def mark_finally_failed(
        self, payment_id: UUID, session: AsyncSession
    ) -> None:
        """
        Marks a payment as failed in the database.

        Args:
            payment_id (UUID): The ID of the payment.
            session (AsyncSession): The database session.
        """
        try:
            await self.payment_repo.update_payment_status(
                session=session,
                payment_id=payment_id,
                status=PaymentStatus.FAILED,
            )
            await session.commit()
            logger.warning(f"Payment {payment_id} marked as failed in DLQ")
        except DatabaseError:
            logger.exception(
                f"Database error while marking payment {payment_id} as failed"
            )
            await session.rollback()
            raise
