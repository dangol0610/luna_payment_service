from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.utils.database import db

"""Dependency injection for database sessions."""
SessionDependency = Annotated[AsyncSession, Depends(db.get_session)]
