"""Эндпоинты проектов с разграничением доступа по членству."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api import schemas
from app.api.deps import ensure_project_access, get_current_user, get_db
from app.models import Project, ProjectMember, ProjectRole, User

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    key: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=255)


@router.get("", response_model=list[schemas.ProjectOut])
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Проекты, доступные пользователю (суперпользователю — все)."""
    if user.is_superuser:
        projects = db.scalars(select(Project).order_by(Project.id)).all()
        return [schemas.ProjectOut.model_validate(p) for p in projects]

    rows = db.execute(
        select(Project, ProjectMember.role)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == user.id)
        .order_by(Project.id)
    ).all()
    return [
        schemas.ProjectOut(id=p.id, key=p.key, name=p.name, role=role.value) for p, role in rows
    ]


@router.post("", response_model=schemas.ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Создаёт проект и делает текущего пользователя его владельцем."""
    if db.scalar(select(Project).where(Project.key == payload.key)) is not None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Проект с таким ключом существует")
    project = Project(key=payload.key, name=payload.name)
    db.add(project)
    db.flush()
    db.add(ProjectMember(user_id=user.id, project_id=project.id, role=ProjectRole.OWNER))
    db.commit()
    db.refresh(project)
    return schemas.ProjectOut(id=project.id, key=project.key, name=project.name, role="owner")


@router.get("/{project_id}", response_model=schemas.ProjectOut)
def get_project(
    project_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = ensure_project_access(db, user, project_id)
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Проект не найден")
    role = None if member is None else member.role.value
    return schemas.ProjectOut(id=project.id, key=project.key, name=project.name, role=role)
