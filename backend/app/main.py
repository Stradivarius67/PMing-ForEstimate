"""Точка входа FastAPI-приложения PM Metrics."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, dashboards, estimation, health, imports, metrics, projects
from app.core.config import get_settings
from app.core.observability import init_sentry, setup_logging

DESCRIPTION = """
API сервиса **PM Metrics** — продуктовые и проектные метрики.

* **metrics** — расчёт метрик (lead/cycle time, velocity, burndown, SLA и др.)
  с фильтрами по проекту, периоду, команде и спринту; агрегаты кешируются в Redis.
* **dashboards** — CRUD конфигураций дашбордов.
* **estimation** — AI-оценка проектов: корпус смет (RAG) + агент + расчёт итогов.
"""

TAGS_METADATA = [
    {"name": "health", "description": "Проверка живости сервиса."},
    {"name": "auth", "description": "Регистрация и вход (JWT)."},
    {"name": "projects", "description": "Проекты и доступ по членству."},
    {"name": "metrics", "description": "Эндпоинты метрик с фильтрами."},
    {"name": "dashboards", "description": "CRUD конфигураций дашбордов."},
    {"name": "estimation", "description": "AI-оценка проектов по корпусу и шаблону."},
]


def create_app() -> FastAPI:
    """Фабрика приложения: собирает FastAPI, middleware и роутеры."""
    settings = get_settings()
    setup_logging(settings)
    init_sentry(settings)

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=DESCRIPTION,
        openapi_tags=TAGS_METADATA,
        debug=settings.debug,
    )

    # CORS для локальной разработки фронтенда (Vite dev-server).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(projects.router)
    app.include_router(imports.router)
    app.include_router(metrics.router)
    app.include_router(dashboards.router)
    app.include_router(estimation.router)

    return app


app = create_app()
