"""Health-check эндпоинты: liveness и readiness."""

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import __version__
from app.api.deps import get_db
from app.cache import get_cache_redis

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Ответ liveness-проверки."""

    status: str
    version: str


class ReadinessResponse(BaseModel):
    """Ответ readiness-проверки с состоянием зависимостей."""

    status: str
    checks: dict[str, bool]


@router.get("/health", response_model=HealthResponse, summary="Liveness — жив ли процесс")
async def health() -> HealthResponse:
    """Возвращает статус процесса. Для liveness-проб (k8s/Docker)."""
    return HealthResponse(status="ok", version=__version__)


@router.get("/health/ready", response_model=ReadinessResponse, summary="Readiness — готов ли")
def readiness(response: Response, db: Session = Depends(get_db)) -> ReadinessResponse:
    """Проверяет доступность БД и Redis.

    БД обязательна: если она недоступна — 503. Redis опционален (кеш деградирует
    мягко), его недоступность статус не роняет, но отражается в ``checks``.
    """
    checks: dict[str, bool] = {}

    try:
        db.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        checks["database"] = False

    try:
        checks["redis"] = bool(get_cache_redis().ping())
    except Exception:
        checks["redis"] = False

    ready = checks["database"]
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(status="ready" if ready else "unavailable", checks=checks)


@router.get("/health/llm", summary="Доступность локальной LLM и моделей")
def llm_health() -> dict:
    """Состояние локальной модели: доступность Ollama и наличие нужных моделей."""
    from app.llm.client import LLMClient  # локальный импорт: AI-слой опционален

    with LLMClient() as client:
        return client.health()
