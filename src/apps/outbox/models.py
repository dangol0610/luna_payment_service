from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, Integer, String, func
from sqlalchemy import UUID as UUIDType
from sqlalchemy import Enum as EnumType
from sqlalchemy.orm import Mapped, mapped_column

from src.utils.database import Base


class OutboxMessageStatus(Enum):
    """
    Enum representing the possible statuses of an outbox message.
    """

    PENDING = "pending"
    PUBLISHED = "published"
    FAILED = "failed"


class OutboxMessage(Base):
    """
    Model representing an outbox message.
    """

    __tablename__ = "outbox_messages"

    id: Mapped[UUID] = mapped_column(UUIDType, primary_key=True, default=uuid4)
    payment_id: Mapped[UUID] = mapped_column(UUIDType, nullable=False)
    event_type: Mapped[str] = mapped_column(String(255), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[OutboxMessageStatus] = mapped_column(
        EnumType(OutboxMessageStatus),
        default=OutboxMessageStatus.PENDING,
    )
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
