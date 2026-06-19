"""Конфигурация приложения, читаемая из переменных окружения."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения.

    Значения берутся из переменных окружения (или файла `.env`).
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "PM Metrics API"
    environment: str = "development"
    debug: bool = True

    # Подключения к внешним сервисам.
    database_url: str = "postgresql+psycopg://pm:pm@localhost:5432/pm_metrics"
    redis_url: str = "redis://localhost:6379/0"

    # CORS: разрешённые origin фронтенда (несколько — через запятую).
    cors_origins: str = "http://localhost:5173"

    # Кеширование агрегатов метрик в Redis.
    cache_enabled: bool = True
    metrics_cache_ttl: int = 300  # секунды

    # Локальная LLM (Ollama, HTTP API) и эмбеддинги для AI-оценки проектов.
    llm_base_url: str = "http://localhost:11434"
    llm_model: str = "qwen3:4b"
    embed_model: str = "bge-m3"
    embed_dim: int = 1024
    llm_timeout: float = 120.0

    # Аутентификация (JWT).
    secret_key: str = "change-me-in-production"  # переопределить через env в проде
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # сутки

    # Наблюдаемость.
    log_level: str = "INFO"
    sentry_dsn: str | None = None  # если задан — включается Sentry

    @property
    def cors_origins_list(self) -> list[str]:
        """Разрешённые CORS-origin списком (из строки через запятую)."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Возвращает закешированный экземпляр настроек."""
    return Settings()
