from faststream.rabbit import RabbitRouter

from src.apps.faststream.consumer.dependencies import PaymentConsumerDep, SessionDep
from src.apps.faststream.schemas import PaymentCreatedMessage

payments_consumer_router = RabbitRouter()


@payments_consumer_router.subscriber("payment.created")
async def handle_payment_created(
    msg: PaymentCreatedMessage,
    payment_consumer: PaymentConsumerDep,
    session: SessionDep,
):
    await payment_consumer.payment_process(msg=msg, session=session)
