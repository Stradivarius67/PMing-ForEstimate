"""Общие зависимости FastAPI: сессия БД и фильтры метрик."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import jwt
from fastapi import Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db  # re-export для роутеров
from app.models import ProjectMember, User

__all__ = [
    "get_db",
    "MetricFilters",
    "common_filters",
    "get_current_user",
    "ensure_project_access",
    "verified_filters",
]

_bearer = HTTPBearer(auto_error=True)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """Извлекает пользователя из Bearer-JWT. 401 при невалидном токене."""
    credentials_error = HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        detail="Недействительный или просроченный токен",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise credentials_error from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_error
    return user


def ensure_project_access(db: Session, user: User, project_id: int) -> ProjectMember | None:
    """Проверяет доступ пользователя к проекту. 403 при отсутствии членства."""
    if user.is_superuser:
        return None
    member = db.scalar(
        select(ProjectMember).where(
            ProjectMember.user_id == user.id,
            ProjectMember.project_id == project_id,
        )
    )
    if member is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Нет доступа к проекту")
    return member


@dataclass
class MetricFilters:
    """Общие фильтры запросов метрик."""

    project_id: int
    team_id: int | None = None
    sprint_id: int | None = None
    date_from: date | None = None
    date_to: date | None = None

    def cache_params(self) -> dict[str, object]:
        """Параметры фильтра для ключа кеша (без project_id — он в ключе отдельно)."""
        return {
            "team_id": self.team_id,
            "sprint_id": self.sprint_id,
            "date_from": self.date_from,
            "date_to": self.date_to,
        }


def common_filters(
    project_id: int = Query(..., description="ID проекта"),
    team_id: int | None = Query(None, description="ID команды"),
    sprint_id: int | None = Query(None, description="ID спринта"),
    date_from: date | None = Query(None, description="Начало периода (по дате создания задачи)"),
    date_to: date | None = Query(None, description="Конец периода (по дате создания задачи)"),
) -> MetricFilters:
    return MetricFilters(
        project_id=project_id,
        team_id=team_id,
        sprint_id=sprint_id,
        date_from=date_from,
        date_to=date_to,
    )


def verified_filters(
    filters: MetricFilters = Depends(common_filters),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MetricFilters:
    """Как common_filters, но дополнительно проверяет доступ к проекту."""
    ensure_project_access(db, user, filters.project_id)
    return filters
