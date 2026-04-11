from fastapi import APIRouter

router = APIRouter(prefix="/payments")


@router.post("/")
async def create_payment():
    pass


@router.get("/{payment_id}")
async def get_payment(payment_id: str):
    pass
