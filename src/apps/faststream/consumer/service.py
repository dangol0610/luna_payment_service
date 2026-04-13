from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.faststream.schemas import PaymentCreatedMessage
from src.apps.payment.models import PaymentStatus
from src.apps.payment.repository import PaymentRepository


class PaymentConsumerService:
    def __init__(self, payment_repo: PaymentRepository):
        self.payment_repo = payment_repo

    async def payment_process(self, msg: PaymentCreatedMessage, session: AsyncSession):
        await self.payment_repo.update_payment_status(
            session=session,
            payment_id=msg.payment_id,
            status=PaymentStatus.SUCCEEDED,
        )
