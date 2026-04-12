from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, status

from src.apps.payment.schemas import CreatePaymentDTO, PaymentResponse
from src.utils.dependencies import SessionDependency

router = APIRouter(prefix="/payments")


@router.post("/", status_code=status.HTTP_202_ACCEPTED)
async def create_payment(
    idempotency_key: Annotated[UUID, Header(alias="Idempotency-Key")],
    payment_data: CreatePaymentDTO,
    session: SessionDependency,
):
    pass


@router.get("/{payment_id}")
async def get_payment(payment_id: str):
    pass
