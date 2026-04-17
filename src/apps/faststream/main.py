import asyncio
from contextlib import asynccontextmanager

from faststream import FastStream
from faststream.rabbit import RabbitBroker
from loguru import logger

from src.apps.faststream.consumer.handler import payments_router
from src.apps.faststream.publisher.relay_process import start_relay_process
from src.settings.settings import settings
from src.utils.database import db

"""
Main FastStream app module.
"""

"""
RabbitMQ broker instance.
"""
broker = RabbitBroker(
    url=settings.rabbitmq_url,
    reconnect_interval=5,
)

broker.include_router(payments_router)


@asynccontextmanager
async def lifespan():
    """
    Lifespan context manager for the FastStream app.
    Initialize database connection, start outbox relay process.
    """

    await db.init()
    logger.info("Database initialized")

    relay_task = asyncio.create_task(start_relay_process(broker))
    logger.info("Relay process started")

    yield

    relay_task.cancel()
    logger.info("Relay process cancelled")
    await db.close()
    logger.info("Database closed")


"""
FastStream app instance.
"""
app = FastStream(broker, lifespan=lifespan)
