from typing import Annotated

from fastapi import Depends

from src.apps.outbox.dependencies import OutboxRepositoryDependency
from src.apps.payment.repository import PaymentRepository
from src.apps.payment.service import PaymentService

"""Dependencies for the payment pattern."""


def get_payment_repo() -> PaymentRepository:
    """Dependency for the payment repository."""
    return PaymentRepository()


"""Dependency injection for the payment repository."""
PaymentRepositoryDependency = Annotated[PaymentRepository, Depends(get_payment_repo)]


def get_payment_service(
    payment_repo: PaymentRepositoryDependency,
    outbox_repo: OutboxRepositoryDependency,
) -> PaymentService:
    """Dependency for the payment service."""
    return PaymentService(payment_repo, outbox_repo)


"""Dependency injection for the payment service."""
PaymentServiceDependency = Annotated[PaymentService, Depends(get_payment_service)]
