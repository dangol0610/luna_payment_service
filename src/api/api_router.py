from fastapi import APIRouter

from src.apps.payment.routers import router as payment_router

"""API router for the FastStream app."""
router = APIRouter(prefix="/api/v1")
router.include_router(payment_router)
