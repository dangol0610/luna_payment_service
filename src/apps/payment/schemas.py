from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from src.apps.payment.models import CurrencyEnum


class CreatePaymentDTO(BaseModel):
    """DTO for creating a payment."""

    amount: Decimal = Field(..., gt=0, description="Payment amount")
    currency: CurrencyEnum = Field(..., description="Payment currency")
    description: str = Field(..., max_length=255, description="Payment description")
    webhook_url: str = Field(
        ..., max_length=255, description="Webhook URL for payment notifications"
    )
    meta: dict | None = Field(
        default=None, description="Additional metadata for the payment"
    )

    model_config = ConfigDict(from_attributes=True)


class PaymentResponse(BaseModel):
    """DTO for the payment response."""

    id: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
