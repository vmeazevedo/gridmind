from collections.abc import Callable
from typing import TypeVar

from fastapi import HTTPException, status

T = TypeVar("T")


def execute_service(operation: Callable[[], T]) -> T:
    """Translate unavailable dataset errors into HTTP 503 responses."""
    try:
        return operation()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GridMind dataset is unavailable.",
        ) from exc
