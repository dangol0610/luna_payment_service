from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, status
from fastapi.security import APIKeyHeader

from src.apps.payment.dependencies import PaymentServiceDependency
from src.apps.payment.schemas import (
    CreatePaymentDTO,
    PaymentDetailResponse,
    PaymentResponse,
)
from src.utils.dependencies import SessionDependency
from src.utils.exceptions import DatabaseError, PaymentNotFoundError
from src.utils.security import SecurityDependency

router = APIRouter(prefix="/payments", tags=["Payments"])

security = APIKeyHeader(name="X-API-Key")


@router.post("/", status_code=status.HTTP_202_ACCEPTED)
async def create_payment(
    idempotency_key: Annotated[UUID, Header(alias="Idempotency-Key")],
    payment_data: CreatePaymentDTO,
    session: SessionDependency,
    payment_service: PaymentServiceDependency,
    security: SecurityDependency,
) -> PaymentResponse:
    """Create a new payment or return an existing one based on the idempotency key. Requires API key authentication."""
    try:
        payment = await payment_service.create_payment(
            session=session,
            idempotency_key=idempotency_key,
            payment_data=payment_data,
        )
        return payment
    except DatabaseError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Database error"
        )


@router.get("/{payment_id}")
async def get_payment(
    payment_id: UUID,
    session: SessionDependency,
    payment_service: PaymentServiceDependency,
    security: SecurityDependency,
) -> PaymentDetailResponse:
    """Get a payment by payment ID. Requires API key authentication."""
    try:
        payment = await payment_service.get_payment_by_id(
            session=session,
            payment_id=payment_id,
        )
        return payment
    except PaymentNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Database error"
        )
