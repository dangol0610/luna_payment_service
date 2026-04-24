from uuid import UUID

import httpx
from loguru import logger
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from src.apps.payment.models import PaymentStatus
from src.settings.settings import settings


class WebhookService:
    """
    Service for sending webhooks for payment status updates.
    """

    @retry(
        stop=stop_after_attempt(settings.WEBHOOK_MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
    )
    async def send(self, payment_id: UUID, status: PaymentStatus, webhook_url: str):
        """
        Sends a webhook for the given payment status update.
        Retries up to WEBHOOK_MAX_RETRIES times with exponential backoff.
        Retry if status is not 2XX and if the request fails.

        Args:
            payment_id (UUID): The ID of the payment.
            status (PaymentStatus): The status of the payment.
            webhook_url (str): The URL of the webhook endpoint.
        """
        payload = {
            "payment_id": str(payment_id),
            "status": status.value,
        }
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(url=webhook_url, json=payload)
            resp.raise_for_status()
            logger.info(f"Webhook sent successfully for payment_id={payment_id}")
