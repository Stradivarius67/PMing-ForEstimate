"""Эндпоинты AI-оценки проектов: корпус, шаблоны, генерация сметы."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.estimation import ingest, service
from app.estimation.schemas import (
    EstimateRequest,
    EstimateResponse,
    ExampleIn,
    ExampleOut,
    TemplateIn,
    TemplateOut,
)
from app.llm.client import LLMClient, LLMError
from app.models import EstimateExample, EstimateTemplate, User

router = APIRouter(prefix="/estimation", tags=["estimation"])


def get_llm() -> Iterator[LLMClient]:
    """Зависимость: клиент локальной LLM на время запроса."""
    client = LLMClient()
    try:
        yield client
    finally:
        client.close()


@router.post("/examples", response_model=ExampleOut, status_code=status.HTTP_201_CREATED)
def add_example(
    payload: ExampleIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    llm: LLMClient = Depends(get_llm),
):
    """Добавляет пример в корпус оценок (с эмбеддингом для поиска)."""
    try:
        return ingest.ingest_example(db, llm, payload)
    except LLMError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/examples", response_model=list[ExampleOut])
def list_examples(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Список примеров в корпусе."""
    return list(db.scalars(select(EstimateExample).order_by(EstimateExample.id.desc())).all())


@router.get("/templates", response_model=list[TemplateOut])
def list_templates(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Список MD-шаблонов сметы."""
    return list(db.scalars(select(EstimateTemplate).order_by(EstimateTemplate.id)).all())


@router.post("/templates", response_model=TemplateOut, status_code=status.HTTP_201_CREATED)
def create_template(
    payload: TemplateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Создаёт MD-шаблон сметы."""
    if db.scalar(select(EstimateTemplate).where(EstimateTemplate.name == payload.name)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Шаблон с таким именем существует")
    if payload.is_default:
        for existing in db.scalars(
            select(EstimateTemplate).where(EstimateTemplate.is_default.is_(True))
        ):
            existing.is_default = False
    template = EstimateTemplate(
        name=payload.name,
        description=payload.description,
        body=payload.body,
        is_default=payload.is_default,
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


@router.post("/estimate", response_model=EstimateResponse)
def estimate(
    payload: EstimateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    llm: LLMClient = Depends(get_llm),
):
    """Главный эндпоинт: по ТЗ возвращает готовую смету (markdown + числовой итог)."""
    try:
        return service.create_estimate(db, llm, payload, created_by_id=user.id)
    except LLMError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
