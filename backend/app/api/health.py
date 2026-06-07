"""Health-check эндпоинты для проверки живости сервиса."""

from fastapi import APIRouter
from pydantic import BaseModel

from app import __version__

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Ответ health-check."""

    status: str
    version: str


@router.get("/health", response_model=HealthResponse, summary="Проверка живости сервиса")
async def health() -> HealthResponse:
    """Возвращает статус сервиса. Используется liveness/readiness-пробами."""
    return HealthResponse(status="ok", version=__version__)
