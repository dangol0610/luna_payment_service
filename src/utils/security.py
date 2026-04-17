from typing import Annotated

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from src.settings.settings import settings

"""Security utilities for the FastStream app."""

api_key_header = APIKeyHeader(name="X-API-Key")


async def validate_api_key(api_key: str = Security(api_key_header)):
    """Validate the API key provided in the request header."""
    if api_key != settings.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API Key"
        )


"""Dependency injection for API key security."""
SecurityDependency = Annotated[str, Security(validate_api_key)]
