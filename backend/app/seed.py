"""Наполнение БД демо-данными и суперпользователем.

Запуск::

    python -m app.seed            # создать суперпользователя и демо-проект
    python -m app.seed --reset    # пересоздать демо-проект заново

Идемпотентно: если демо-проект уже есть — выходит без изменений (с ``--reset``
удаляет прежний демо-проект и создаёт данные заново).

Создаёт:

* суперпользователя (``SEED_ADMIN_EMAIL`` / ``SEED_ADMIN_PASSWORD``,
  по умолчанию ``admin@example.com`` / ``admin12345``);
* демо-проект ``DEMO`` с командой, участниками, спринтами и историей задач
  (переходами статусов) — чтобы метрики и прогнозы считались на реальных данных.
"""

from __future__ import annotations

import argparse
import os
import random
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import session_scope
from app.models.enums import CanonicalStatus, SourceType, SprintState, WorkItemType
from app.models.member import Member
from app.models.project import Project
from app.models.sprint import Sprint
from app.models.status_transition import StatusTransition
from app.models.team import Team
from app.models.user import ProjectMember, ProjectRole, User
from app.models.work_item import WorkItem

DEMO_KEY = "DEMO"

# Человекочитаемый «сырой» статус источника для каждой канонической стадии.
_RAW_LABELS = {
    CanonicalStatus.BACKLOG: "Backlog",
    CanonicalStatus.TODO: "To Do",
    CanonicalStatus.IN_PROGRESS: "In Progress",
    CanonicalStatus.IN_REVIEW: "In Review",
    CanonicalStatus.DONE: "Done",
    CanonicalStatus.CANCELLED: "Cancelled",
}
_POINTS = [1, 2, 3, 5, 8]


def _dt(d: date, hour: int = 12) -> datetime:
    """Дату источника превращаем в timezone-aware datetime (UTC)."""
    return datetime.combine(d, time(hour=hour), tzinfo=UTC)


def ensure_admin(db: Session) -> User:
    """Создаёт суперпользователя, если его ещё нет."""
    email = os.getenv("SEED_ADMIN_EMAIL", "admin@example.com")
    password = os.getenv("SEED_ADMIN_PASSWORD", "admin12345")
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name="Demo Admin",
            is_superuser=True,
        )
        db.add(user)
        db.flush()
        print(f"  + суперпользователь {email} (пароль: {password})")
    else:
        print(f"  = суперпользователь {email} уже есть")
    return user


def _grant_owner(db: Session, user: User, project: Project) -> None:
    """Делает пользователя владельцем проекта (идемпотентно)."""
    existing = db.scalar(
        select(ProjectMember).where(
            ProjectMember.user_id == user.id,
            ProjectMember.project_id == project.id,
        )
    )
    if existing is None:
        db.add(ProjectMember(user_id=user.id, project_id=project.id, role=ProjectRole.OWNER))


def _add_item(
    db: Session,
    *,
    project: Project,
    team: Team,
    sprint: Sprint | None,
    assignee: Member | None,
    idx: int,
    status: CanonicalStatus,
    item_type: WorkItemType,
    points: float,
    created: datetime,
    started: datetime | None = None,
    done: datetime | None = None,
) -> None:
    """Создаёт задачу и её переходы статусов (TODO → in_progress → done)."""
    item = WorkItem(
        project_id=project.id,
        team_id=team.id,
        sprint_id=sprint.id if sprint else None,
        assignee_id=assignee.id if assignee else None,
        source=SourceType.MANUAL,
        external_id=f"{DEMO_KEY}-{idx}",
        external_key=f"{DEMO_KEY}-{idx}",
        title=f"{item_type.value.capitalize()} #{idx}",
        type=item_type,
        raw_status=_RAW_LABELS[status],
        canonical_status=status,
        story_points=points,
        created_at=created,
        closed_at=done,
    )
    db.add(item)
    db.flush()

    db.add(
        StatusTransition(
            work_item_id=item.id,
            to_status="To Do",
            to_canonical=CanonicalStatus.TODO,
            transitioned_at=created,
        )
    )
    if started is not None:
        db.add(
            StatusTransition(
                work_item_id=item.id,
                from_status="To Do",
                from_canonical=CanonicalStatus.TODO,
                to_status="In Progress",
                to_canonical=CanonicalStatus.IN_PROGRESS,
                transitioned_at=started,
            )
        )
    if done is not None:
        db.add(
            StatusTransition(
                work_item_id=item.id,
                from_status="In Progress",
                from_canonical=CanonicalStatus.IN_PROGRESS,
                to_status="Done",
                to_canonical=CanonicalStatus.DONE,
                transitioned_at=done,
            )
        )


def seed_demo(db: Session) -> Project:
    """Создаёт демо-проект с командой, спринтами и историей задач."""
    rng = random.Random(42)

    project = Project(key=DEMO_KEY, name="Demo Project", source=SourceType.MANUAL)
    db.add(project)
    db.flush()

    team = Team(project_id=project.id, name="Core")
    db.add(team)
    db.flush()
    members = [Member(team_id=team.id, name=name) for name in ("Alice", "Bob", "Carol")]
    db.add_all(members)
    db.flush()

    today = date.today()
    # Четыре спринта по 14 дней: три закрытых + текущий активный.
    sprints: list[Sprint] = []
    for i in range(4):
        start = today - timedelta(days=14 * (4 - i))
        state = SprintState.ACTIVE if i == 3 else SprintState.CLOSED
        sprint = Sprint(
            project_id=project.id,
            name=f"Sprint {i + 1}",
            state=state,
            start_date=start,
            end_date=start + timedelta(days=14),
        )
        db.add(sprint)
        sprints.append(sprint)
    db.flush()

    idx = 1
    for sprint in sprints:
        active = sprint.state == SprintState.ACTIVE
        for _ in range(12 if active else 10):
            item_type = (
                WorkItemType.BUG
                if rng.random() < 0.2
                else rng.choice([WorkItemType.STORY, WorkItemType.TASK])
            )
            points = rng.choice(_POINTS)
            assignee = rng.choice(members)
            created = _dt(sprint.start_date + timedelta(days=rng.randint(0, 3)))
            started = created + timedelta(days=rng.randint(1, 3))

            # В активном спринте часть задач ещё в работе; в закрытых — почти все done.
            done_prob = 0.45 if active else 0.85
            if rng.random() < done_prob:
                done = started + timedelta(days=rng.randint(1, 7))
                status = CanonicalStatus.DONE
            elif active and rng.random() < 0.5:
                done, status = None, CanonicalStatus.IN_REVIEW
            elif active:
                done, status = None, CanonicalStatus.TODO
                started = None  # ещё не начата
            else:
                done, status = None, CanonicalStatus.IN_PROGRESS

            _add_item(
                db,
                project=project,
                team=team,
                sprint=sprint,
                assignee=assignee,
                idx=idx,
                status=status,
                item_type=item_type,
                points=points,
                created=created,
                started=started,
                done=done,
            )
            idx += 1

    # Бэклог без спринта — остаток работы (вход для прогноза сроков).
    for _ in range(12):
        created = _dt(today - timedelta(days=rng.randint(1, 20)))
        _add_item(
            db,
            project=project,
            team=team,
            sprint=None,
            assignee=None,
            idx=idx,
            status=CanonicalStatus.TODO,
            item_type=rng.choice([WorkItemType.STORY, WorkItemType.TASK]),
            points=rng.choice(_POINTS),
            created=created,
        )
        idx += 1

    print(
        f"  + проект {DEMO_KEY}: {idx - 1} задач, "
        f"{len(sprints)} спринтов, {len(members)} участника"
    )
    return project


def main() -> None:
    parser = argparse.ArgumentParser(description="Наполнение БД демо-данными.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="удалить прежний демо-проект перед наполнением",
    )
    args = parser.parse_args()

    with session_scope() as db:
        admin = ensure_admin(db)
        existing = db.scalar(select(Project).where(Project.key == DEMO_KEY))
        if existing is not None and not args.reset:
            print(f"  = проект {DEMO_KEY} уже есть — пропуск (--reset для пересоздания)")
            _grant_owner(db, admin, existing)
            print("Готово.")
            return
        if existing is not None:
            db.delete(existing)
            db.flush()
            print(f"  - удалён прежний проект {DEMO_KEY}")
        project = seed_demo(db)
        _grant_owner(db, admin, project)
    print("Готово.")


if __name__ == "__main__":
    main()
