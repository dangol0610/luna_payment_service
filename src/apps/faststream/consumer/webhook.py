import asyncio
from uuid import UUID

import httpx
from loguru import logger

from src.apps.payment.models import PaymentStatus
from src.utils.exceptions import WebhookDeliveryError


class WebhookService:
    """
    Service for sending webhooks for payment status updates.
    """

    def __init__(self, max_retries: int):
        self.max_retries = max_retries

    async def send(self, payment_id: UUID, status: PaymentStatus, webhook_url: str):
        """
        Sends a webhook for the given payment status update.

        Args:
            payment_id (UUID): The ID of the payment.
            status (PaymentStatus): The status of the payment.
            webhook_url (str): The URL of the webhook endpoint.
        """
        payload = {
            "payment_id": str(payment_id),
            "status": status.value,
        }
        for attempt in range(1, self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.post(url=webhook_url, json=payload)
                    resp.raise_for_status()
                    logger.info(
                        f"Webhook sent successfully for payment_id={payment_id}"
                    )
                    return
            except httpx.RequestError as e:
                logger.info(
                    f"Webhook failed for payment_id={payment_id}, attempt={attempt}: {e}"
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(2 ** (attempt - 1))

        raise WebhookDeliveryError(
            f"Failed to send webhook for payment_id={payment_id} after {self.max_retries} attempts"
        )
