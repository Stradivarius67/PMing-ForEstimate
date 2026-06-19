"""Клиент локальной LLM и эмбеддингов (Ollama, HTTP API).

Минимальный синхронный клиент на ``httpx`` (как и коннекторы источников).
Используется агентом оценки (генерация сметы) и пайплайном RAG (эмбеддинги).
Для тестов HTTP-клиент можно подменить через параметр ``client``.
"""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import Settings, get_settings


class LLMError(RuntimeError):
    """Ошибка обращения к LLM или сервису эмбеддингов."""


class LLMClient:
    """Обёртка над Ollama: эмбеддинги (``/api/embed``) и чат (``/api/chat``)."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: httpx.Client | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._owns_client = client is None
        self._client = client or httpx.Client(
            base_url=self._settings.llm_base_url,
            timeout=self._settings.llm_timeout,
        )

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> LLMClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @property
    def model_name(self) -> str:
        """Имя текущей LLM-модели (для логирования/сохранения результата)."""
        return self._settings.llm_model

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Эмбеддинги для списка текстов."""
        data = self._post("/api/embed", {"model": self._settings.embed_model, "input": texts})
        embeddings = data.get("embeddings")
        if not embeddings:
            raise LLMError("Сервис эмбеддингов вернул пустой ответ")
        return embeddings

    def embed_one(self, text: str) -> list[float]:
        """Эмбеддинг одного текста."""
        return self.embed([text])[0]

    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        options: dict[str, Any] | None = None,
        format: str | dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Чат-запрос. Возвращает объект ``message`` из ответа модели."""
        payload: dict[str, Any] = {
            "model": self._settings.llm_model,
            "messages": messages,
            "stream": False,
        }
        if tools:
            payload["tools"] = tools
        if options:
            payload["options"] = options
        if format is not None:
            payload["format"] = format
        data = self._post("/api/chat", payload)
        message = data.get("message")
        if message is None:
            raise LLMError("Ответ модели без поля 'message'")
        return message

    def list_models(self) -> list[str]:
        """Список установленных в Ollama моделей."""
        data = self._get("/api/tags")
        return [m.get("name", "") for m in data.get("models", [])]

    def health(self) -> dict[str, Any]:
        """Доступность Ollama и наличие настроенных LLM/embed моделей."""
        try:
            models = self.list_models()
        except LLMError:
            return {
                "available": False,
                "models": [],
                "llm_present": False,
                "embed_present": False,
            }
        families = {name.split(":")[0] for name in models}
        return {
            "available": True,
            "models": models,
            "llm_present": self._settings.llm_model.split(":")[0] in families,
            "embed_present": self._settings.embed_model.split(":")[0] in families,
        }

    def _post(self, path: str, json: dict[str, Any]) -> dict[str, Any]:
        try:
            resp = self._client.post(path, json=json)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError as exc:
            raise LLMError(f"Запрос {path} к LLM не удался: {exc}") from exc

    def _get(self, path: str) -> dict[str, Any]:
        try:
            resp = self._client.get(path)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError as exc:
            raise LLMError(f"Запрос {path} к LLM не удался: {exc}") from exc
