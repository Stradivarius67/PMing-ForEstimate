"""ORM-модели PM Metrics.

Импортируем все модели здесь, чтобы они регистрировались в `Base.metadata`
(нужно для Alembic autogenerate и создания таблиц в тестах).
"""

from app.models.dashboard import Dashboard
from app.models.enums import (
    CanonicalStatus,
    SourceType,
    SprintState,
    WorkItemType,
)
from app.models.estimate import Estimate, EstimateExample, EstimateTemplate
from app.models.member import Member
from app.models.project import Project
from app.models.sprint import Sprint
from app.models.status_transition import StatusTransition
from app.models.team import Team
from app.models.user import ProjectMember, ProjectRole, User
from app.models.work_item import WorkItem

__all__ = [
    "CanonicalStatus",
    "SourceType",
    "SprintState",
    "WorkItemType",
    "Dashboard",
    "Estimate",
    "EstimateExample",
    "EstimateTemplate",
    "Member",
    "Project",
    "Sprint",
    "StatusTransition",
    "Team",
    "User",
    "ProjectMember",
    "ProjectRole",
    "WorkItem",
]
