from typing import Annotated

from faststream import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.faststream.consumer.service import PaymentConsumerService
from src.apps.faststream.consumer.webhook import WebhookService
from src.apps.outbox.dependencies import get_outbox_repo
from src.apps.outbox.repository import OutboxRepository
from src.apps.payment.dependencies import get_payment_repo
from src.apps.payment.repository import PaymentRepository
from src.utils.database import db

"""
Dependency injection for the payment repository.
"""
PaymentRepoDep = Annotated[PaymentRepository, Depends(get_payment_repo)]

"""
Dependency injection for the outbox repository.
"""
OutboxRepoDep = Annotated[OutboxRepository, Depends(get_outbox_repo)]


def get_webhook_service() -> WebhookService:
    """
    Dependency for the webhook service.
    """
    return WebhookService()


"""
Dependency injection for the webhook service.
"""
WebhookDep = Annotated[WebhookService, Depends(get_webhook_service)]


def get_payment_consumer_service(
    payment_repo: PaymentRepoDep,
    webhook: WebhookDep,
) -> PaymentConsumerService:
    """
    Dependency for the payment consumer service.
    """
    return PaymentConsumerService(payment_repo, webhook)


"""
Dependency injection for the payment consumer service.
"""
PaymentConsumerDep = Annotated[
    PaymentConsumerService, Depends(get_payment_consumer_service)
]

"""
Dependency injection for the database session.
"""
SessionDep = Annotated[AsyncSession, Depends(db.get_session)]
