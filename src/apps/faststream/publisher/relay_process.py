import asyncio

from faststream.rabbit import RabbitBroker
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.faststream.schemas import PaymentCreatedMessage
from src.apps.outbox.models import OutboxMessage
from src.apps.outbox.repository import OutboxRepository
from src.settings.settings import settings
from src.utils.database import db
from src.utils.exceptions import DatabaseError

"""Relay process for publishing outbox messages to RabbitMQ."""


async def start_relay_process(broker: RabbitBroker) -> None:
    """
    Starts the outbox relay process.
    Its polling the outbox table for pending messages and publishes them to RabbitMQ.
    """
    if db.session_factory is None:
        logger.exception("db.session_factory is not set")
        raise DatabaseError("db.session_factory is not set")
    logger.info("Starting relay process")
    outbox_repo = OutboxRepository()
    while True:
        try:
            async with db.session_factory() as session:
                pending = await outbox_repo.get_pending_messages(session)
                for message in pending:
                    await process_outbox_message(
                        broker=broker,
                        session=session,
                        outbox_repo=outbox_repo,
                        message=message,
                    )
        except Exception as e:
            logger.critical(f"Outbox relay process critical error: {e}")
            await asyncio.sleep(5)
        await asyncio.sleep(1)


async def process_outbox_message(
    broker: RabbitBroker,
    session: AsyncSession,
    outbox_repo: OutboxRepository,
    message: OutboxMessage,
) -> None:
    """
    Process a single outbox message.
    Publishes it to RabbitMQ and marks it as published.
    On failure, gets back to the queue and retries up to MESSAGE_PUBLISH_MAX_RETRIES times.
    """
    try:
        await broker.publish(
            message=PaymentCreatedMessage(payment_id=message.payment_id),
            routing_key=message.event_type,
        )
        await outbox_repo.mark_published(session=session, message_id=message.id)
        await session.commit()
        logger.info(f"Outbox message {message.id} published")
    except Exception as e:
        try:
            await session.rollback()
            logger.warning(f"Error for outbox message {message.id} : {e}")
            if message.retry_count + 1 >= settings.MESSAGE_PUBLISH_MAX_RETRIES:
                await outbox_repo.mark_failed(
                    session=session,
                    message_id=message.id,
                    error_msg=str(e),
                )
            else:
                await outbox_repo.increment_retry_count(
                    session=session,
                    message_id=message.id,
                )
            await session.commit()
        except DatabaseError:
            await session.rollback()
            logger.critical(f"DB error handling outbox {message.id}")
