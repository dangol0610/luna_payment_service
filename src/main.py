from contextlib import asynccontextmanager

from fastapi import FastAPI
from loguru import logger

from src.api.api_router import router as api_router
from src.utils.database import db
from src.utils.rabbitmq import publisher


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for the FastAPI application.
    Initializes the database and logs the status.
    """
    await db.init()
    logger.info("Database initialized")
    await publisher.connect()
    logger.info("RabbitMQ connected")
    yield
    await publisher.close()
    logger.info("RabbitMQ closed")
    await db.close()
    logger.info("Database closed")


app = FastAPI(
    title="Payment Service",
    description="",
    version="1.0",
    lifespan=lifespan,
)
app.include_router(api_router)
