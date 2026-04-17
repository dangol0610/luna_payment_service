from datetime import datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import DECIMAL, JSON, DateTime, String, func
from sqlalchemy import UUID as UUIDType
from sqlalchemy import Enum as EnumType
from sqlalchemy.orm import Mapped, mapped_column

from src.utils.database import Base


class CurrencyEnum(Enum):
    """
    Enum representing the supported currencies.
    """

    USD = "USD"
    EUR = "EUR"
    RUB = "RUB"


class PaymentStatus(Enum):
    """
    Enum representing the possible statuses of a payment.
    """

    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Payment(Base):
    """
    Model representing a payment.
    """

    __tablename__ = "payments"

    id: Mapped[UUID] = mapped_column(UUIDType, primary_key=True, default=uuid4)
    amount: Mapped[Decimal] = mapped_column(DECIMAL(15, 2), nullable=False)
    currency: Mapped[CurrencyEnum] = mapped_column(
        EnumType(CurrencyEnum),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(String(255), nullable=True)
    meta: Mapped[dict] = mapped_column(JSON, nullable=True)
    status: Mapped[PaymentStatus] = mapped_column(
        EnumType(PaymentStatus),
        nullable=False,
        default=PaymentStatus.PENDING,
    )
    idempotency_key: Mapped[UUID] = mapped_column(
        UUIDType,
        nullable=False,
        unique=True,
        default=uuid4,
    )
    webhook_url: Mapped[str] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
