from contextlib import asynccontextmanager

from fastapi import FastAPI
from loguru import logger

from src.api.api_router import router as api_router
from src.utils.database import db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for the FastAPI application.
    Initializes the database and logs the status.
    """
    await db.init()
    logger.info("Database initialized")

    yield

    await db.close()
    logger.info("Database closed")


app = FastAPI(
    title="Payment Service",
    description="Service for processing payments",
    version="1.0",
    lifespan=lifespan,
)
app.include_router(api_router)
