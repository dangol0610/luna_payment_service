from typing import Annotated

from fastapi import Depends

from src.apps.outbox.repository import OutboxRepository

"""Dependencies for the outbox pattern."""


def get_outbox_repo() -> OutboxRepository:
    """Dependency for the outbox repository."""
    return OutboxRepository()


"""Dependency injection for the outbox repository."""
OutboxRepositoryDependency = Annotated[OutboxRepository, Depends(get_outbox_repo)]
