from typing import AsyncGenerator

from loguru import logger
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from src.settings.settings import settings


class Database:
    """
    Database class for managing database connections and sessions.
    """

    def __init__(self):
        self.engine: AsyncEngine | None = None
        self.session_factory: async_sessionmaker[AsyncSession] | None = None

    async def init(self):
        """
        Initialize the database engine and session factory.
        """
        self.engine = create_async_engine(
            url=settings.database_url,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_recycle=settings.DB_POOL_RECYCLE,
            pool_pre_ping=settings.DB_POOL_PRE_PING,
        )

        self.session_factory = async_sessionmaker(
            bind=self.engine,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )

    async def close(self):
        """
        Close the database engine.
        """
        if self.engine:
            await self.engine.dispose()
            logger.info("Database engine disposed")

    async def get_session(self) -> AsyncGenerator[AsyncSession]:
        """
        Get a new database session.
        """
        if self.session_factory:
            async with self.session_factory() as session:
                try:
                    yield session
                except Exception as e:
                    logger.error(f"Error in database session: {e}")
                    raise
                finally:
                    await session.close()
        else:
            raise RuntimeError("Session factory not initialized")


# Database instance
db = Database()


class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy models.
    """

    pass
