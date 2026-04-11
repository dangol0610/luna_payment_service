from fastapi import HTTPException, Request

from src.main import app
from src.settings.settings import settings


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    api_key = request.headers.get("X-API-KEY")

    if not api_key:
        raise HTTPException(status_code=401, detail="API key missing")

    if api_key != settings.API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API key")

    response = await call_next(request)
    return response
