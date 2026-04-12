from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils.database import db
from src.utils.rabbitmq import RabbitPublisher, publisher


def get_rabbitmq_publisher() -> RabbitPublisher:
    return publisher


SessionDependency = Annotated[AsyncSession, Depends(db.get_session)]
RabbitPublisherDependency = Annotated[RabbitPublisher, Depends(get_rabbitmq_publisher)]
