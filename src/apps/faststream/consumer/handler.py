from faststream.rabbit import (
    RabbitMessage,
    RabbitRouter,
)
from loguru import logger

from src.apps.faststream.dependencies import PaymentConsumerDep, SessionDep
from src.apps.faststream.queues import dlq, dlx, payment_created
from src.apps.faststream.schemas import PaymentCreatedMessage
from src.utils.exceptions import (
    DatabaseError,
    PaymentNotFoundError,
    PaymentProcessingError,
    WebhookDeliveryError,
)

"""Router for the payment consumer."""
payments_router = RabbitRouter()


@payments_router.subscriber(
    queue=payment_created,
)
async def handle_payment_created(
    message_payload: PaymentCreatedMessage,
    raw_message: RabbitMessage,
    payment_consumer: PaymentConsumerDep,
    session: SessionDep,
):
    """
    Handles the payment created message from the payment created queue.
    Skip if the payment is not found. Retry on ProcessingError. Sent to DLQ after max retries.
    """
    try:
        await payment_consumer.payment_process(msg=message_payload, session=session)
    except PaymentNotFoundError:
        logger.warning(f"Payment not found: {message_payload.payment_id}, skipping")
    except PaymentProcessingError:
        await raw_message.nack()
    except WebhookDeliveryError:
        logger.exception(
            f"Webhook delivery failed for payment {message_payload.payment_id}"
        )
        await raw_message.nack()
    except DatabaseError:
        logger.exception(
            f"Database error while processing payment {message_payload.payment_id}"
        )
        await raw_message.nack()


@payments_router.subscriber(queue=dlq, exchange=dlx)
async def handle_dlq(
    msg: PaymentCreatedMessage,
    payment_consumer: PaymentConsumerDep,
    session: SessionDep,
):
    """
    Handles messages from the DLQ (dead-letter queue).
    Marks the payment as failed in the database.
    """
    try:
        logger.warning(f"Message in DLQ: {msg}")
        await payment_consumer.mark_finally_failed(msg.payment_id, session)
    except DatabaseError:
        logger.critical(
            f"DB UNAVAILABLE: Payment {msg.payment_id} stuck in DLQ. Manual fix required!"
        )
