from typing import Annotated

from faststream import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.faststream.consumer.service import PaymentConsumerService
from src.apps.payment.dependencies import get_payment_repo
from src.apps.payment.repository import PaymentRepository
from src.utils.database import db

PaymentRepoDep = Annotated[PaymentRepository, Depends(get_payment_repo)]


def get_payment_consumer_service(
    payment_repo: PaymentRepoDep,
) -> PaymentConsumerService:
    return PaymentConsumerService(payment_repo)


PaymentConsumerDep = Annotated[
    PaymentConsumerService, Depends(get_payment_consumer_service)
]

SessionDep = Annotated[AsyncSession, Depends(db.get_session)]
