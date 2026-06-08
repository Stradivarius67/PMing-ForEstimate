"""Сохранение нормализованных данных коннектора в БД.

Общая для всех коннекторов логика: upsert проектов, команд, спринтов,
исполнителей и рабочих элементов + вычисление канонических статусов.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.connectors.base import Connector, MemberDTO, WorkItemDTO
from app.models import Member, Project, Sprint, StatusTransition, Team, WorkItem
from app.models.enums import SourceType
from app.services.normalization import normalize_status


@dataclass
class IngestionReport:
    """Итог загрузки."""

    created: int = 0
    updated: int = 0
    errors: list[str] = field(default_factory=list)

    @property
    def total(self) -> int:
        return self.created + self.updated


def get_or_create_project(
    db: Session, key: str, name: str | None = None, source: SourceType = SourceType.MANUAL
) -> Project:
    """Находит проект по ключу или создаёт новый."""
    project = db.scalar(select(Project).where(Project.key == key))
    if project is None:
        project = Project(key=key, name=name or key, source=source)
        db.add(project)
        db.flush()
    return project


class _RefCache:
    """Кэш справочников (команды/спринты/исполнители) в рамках одной загрузки."""

    def __init__(self, db: Session, project: Project) -> None:
        self._db = db
        self._project = project
        self._teams: dict[str, Team] = {}
        self._sprints: dict[str, Sprint] = {}
        self._members: dict[str, Member] = {}

    def team(self, name: str | None) -> Team | None:
        if not name:
            return None
        if name not in self._teams:
            team = self._db.scalar(
                select(Team).where(Team.project_id == self._project.id, Team.name == name)
            )
            if team is None:
                team = Team(project_id=self._project.id, name=name)
                self._db.add(team)
                self._db.flush()
            self._teams[name] = team
        return self._teams[name]

    def sprint(self, name: str | None) -> Sprint | None:
        if not name:
            return None
        if name not in self._sprints:
            sprint = self._db.scalar(
                select(Sprint).where(Sprint.project_id == self._project.id, Sprint.name == name)
            )
            if sprint is None:
                sprint = Sprint(project_id=self._project.id, name=name)
                self._db.add(sprint)
                self._db.flush()
            self._sprints[name] = sprint
        return self._sprints[name]

    def member(self, dto: MemberDTO | None, team: Team | None) -> Member | None:
        if dto is None:
            return None
        # Ключ идентичности: external_id > email > name.
        key = dto.external_id or dto.email or dto.name
        if key not in self._members:
            member = self._lookup_member(dto)
            if member is None:
                member = Member(
                    name=dto.name,
                    email=dto.email,
                    external_id=dto.external_id,
                    team_id=team.id if team else None,
                )
                self._db.add(member)
                self._db.flush()
            elif team is not None and member.team_id is None:
                member.team_id = team.id
            self._members[key] = member
        return self._members[key]

    def _lookup_member(self, dto: MemberDTO) -> Member | None:
        if dto.external_id:
            found = self._db.scalar(select(Member).where(Member.external_id == dto.external_id))
            if found:
                return found
        if dto.email:
            found = self._db.scalar(select(Member).where(Member.email == dto.email))
            if found:
                return found
        return None


def _apply_dto(
    db: Session, item: WorkItem, dto: WorkItemDTO, cache: _RefCache, source: SourceType
) -> None:
    """Переносит поля DTO в ORM-объект и пересобирает переходы статусов."""
    team = cache.team(dto.team_name)
    sprint = cache.sprint(dto.sprint_name)
    member = cache.member(dto.assignee, team)

    item.source = source
    item.external_id = dto.external_id
    item.external_key = dto.external_key
    item.title = dto.title
    item.type = dto.type
    item.raw_status = dto.raw_status
    item.canonical_status = normalize_status(dto.raw_status)
    item.story_points = dto.story_points
    item.created_at = dto.created_at
    item.source_updated_at = dto.source_updated_at
    item.closed_at = dto.closed_at
    item.team_id = team.id if team else None
    item.sprint_id = sprint.id if sprint else None
    item.assignee_id = member.id if member else None

    # Переходы пересобираем целиком (источник — владелец истории).
    item.transitions.clear()
    for tr in sorted(dto.transitions, key=lambda t: t.transitioned_at):
        item.transitions.append(
            StatusTransition(
                from_status=tr.from_status,
                to_status=tr.to_status,
                from_canonical=normalize_status(tr.from_status) if tr.from_status else None,
                to_canonical=normalize_status(tr.to_status),
                transitioned_at=tr.transitioned_at,
            )
        )


def ingest(
    db: Session,
    project: Project,
    items: Iterable[WorkItemDTO],
    source: SourceType,
) -> IngestionReport:
    """Сохраняет элементы коннектора в проект.

    Upsert идёт по паре ``(source, external_id)``. Если ``external_id`` пуст,
    элемент всегда создаётся новым.
    """
    report = IngestionReport()
    cache = _RefCache(db, project)

    for dto in items:
        existing: WorkItem | None = None
        if dto.external_id is not None:
            existing = db.scalar(
                select(WorkItem).where(
                    WorkItem.source == source,
                    WorkItem.external_id == dto.external_id,
                )
            )

        if existing is None:
            item = WorkItem(project_id=project.id)
            _apply_dto(db, item, dto, cache, source)
            db.add(item)
            report.created += 1
        else:
            _apply_dto(db, existing, dto, cache, source)
            report.updated += 1

    db.flush()
    return report


def ingest_from_connector(db: Session, project: Project, connector: Connector) -> IngestionReport:
    """Удобная обёртка: тянет данные из коннектора и сохраняет их."""
    return ingest(db, project, connector.fetch(), connector.source)
