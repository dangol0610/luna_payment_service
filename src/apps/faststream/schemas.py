from uuid import UUID

from pydantic import BaseModel


class PaymentCreatedMessage(BaseModel):
    """Schema for the payment created message."""

    payment_id: UUID
