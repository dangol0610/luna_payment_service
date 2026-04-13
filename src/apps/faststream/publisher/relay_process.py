import asyncio

from aio_pika.exceptions import AMQPError
from faststream.rabbit import RabbitBroker
from loguru import logger

from src.apps.faststream.schemas import PaymentCreatedMessage
from src.apps.outbox.repository import OutboxRepository
from src.utils.database import db
from src.utils.exceptions import DatabaseError

"""Relay process for publishing outbox messages to RabbitMQ."""


async def start_relay_process(broker: RabbitBroker):
    """Starts the outbox relay process."""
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
                    try:
                        await broker.publish(
                            message=PaymentCreatedMessage(
                                payment_id=message.payment_id
                            ),
                            routing_key=message.event_type,
                        )
                        await outbox_repo.mark_published(
                            session=session,
                            message_id=message.id,
                        )
                        await session.commit()
                        logger.info(f"Published outbox message {message.id}")
                    except (AMQPError, DatabaseError) as e:
                        await session.rollback()
                        logger.warning(
                            f"Failed to publish outbox message {message.id}: {e}"
                        )
                    except Exception as e:
                        if message.retry_count >= 2:
                            await outbox_repo.mark_failed(
                                session=session,
                                message_id=message.id,
                                error_msg=str(e),
                            )
                            await session.commit()
                            logger.error(
                                f"Failed to publish outbox message {message.id}: {e}, marking as failed"
                            )
                        else:
                            await outbox_repo.increment_retry_count(
                                session=session,
                                message_id=message.id,
                            )
                            await session.commit()
                            logger.info(
                                f"Failed to publish outbox message {message.id}, retrying..."
                            )
        except Exception as e:
            logger.critical(f"Outbox relay process critical error: {e}")
            await asyncio.sleep(5)
        await asyncio.sleep(1)
