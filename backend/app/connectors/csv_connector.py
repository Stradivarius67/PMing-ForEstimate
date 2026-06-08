"""CSV-коннектор: парсинг выгрузки, валидация колонок и маппинг полей."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterator
from datetime import datetime

from pydantic import BaseModel

from app.connectors.base import Connector, MemberDTO, WorkItemDTO, register_connector
from app.models.enums import SourceType, WorkItemType


class ColumnMapping(BaseModel):
    """Сопоставление логических полей с именами колонок CSV.

    Значение каждого поля — имя колонки в файле. ``title`` и ``status``
    обязательны; остальные опциональны (``None`` — колонки нет).
    """

    title: str = "title"
    status: str = "status"
    external_id: str | None = "id"
    external_key: str | None = "key"
    type: str | None = "type"
    assignee: str | None = "assignee"
    assignee_email: str | None = None
    story_points: str | None = "story_points"
    sprint: str | None = "sprint"
    team: str | None = "team"
    created_at: str | None = "created_at"
    closed_at: str | None = "closed_at"

    #: Поля, помимо title/status (все опциональные).
    _OPTIONAL_FIELDS = (
        "external_id",
        "external_key",
        "type",
        "assignee",
        "assignee_email",
        "story_points",
        "sprint",
        "team",
        "created_at",
        "closed_at",
    )

    def required_columns(self) -> list[str]:
        return [self.title, self.status]

    def optional_columns(self) -> list[str]:
        """Все заявленные опциональные колонки (включая значения по умолчанию)."""
        return [getattr(self, f) for f in self._OPTIONAL_FIELDS if getattr(self, f)]

    def explicit_optional_columns(self) -> list[str]:
        """Опциональные колонки, заданные пользователем явно (не по умолчанию).

        Их отсутствие в файле — ошибка; отсутствие дефолтных — нет.
        """
        return [
            getattr(self, f)
            for f in self._OPTIONAL_FIELDS
            if f in self.model_fields_set and getattr(self, f)
        ]


class CsvValidationError(ValueError):
    """Ошибка структуры CSV (нет обязательных колонок и т.п.)."""


# Распространённые форматы дат во входных выгрузках.
_DATE_FORMATS = (
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d",
    "%d.%m.%Y",
    "%m/%d/%Y",
)


def _parse_datetime(value: str | None) -> datetime | None:
    if not value or not value.strip():
        return None
    raw = value.strip()
    # Поддержка суффикса Z (UTC).
    iso_candidate = raw.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(iso_candidate)
    except ValueError:
        pass
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    raise ValueError(f"не удалось распознать дату: {value!r}")


def _parse_float(value: str | None) -> float | None:
    if not value or not value.strip():
        return None
    return float(value.strip().replace(",", "."))


def _parse_type(value: str | None) -> WorkItemType:
    if not value or not value.strip():
        return WorkItemType.TASK
    normalized = value.strip().lower()
    for member in WorkItemType:
        if member.value == normalized:
            return member
    return WorkItemType.OTHER


@register_connector
class CsvConnector(Connector):
    """Загрузка рабочих элементов из CSV-строки по заданному маппингу."""

    source = SourceType.CSV

    def __init__(self, content: str | bytes, mapping: ColumnMapping | None = None) -> None:
        if isinstance(content, bytes):
            content = content.decode("utf-8-sig")
        self._content = content
        self._mapping = mapping or ColumnMapping()
        #: Ошибки уровня строк, накопленные при последнем :meth:`fetch`.
        self.row_errors: list[str] = []

    def _reader(self) -> csv.DictReader:
        return csv.DictReader(io.StringIO(self._content))

    def validate(self) -> list[str]:
        """Проверяет наличие обязательных и заявленных колонок.

        Возвращает список имён колонок. Бросает :class:`CsvValidationError`,
        если каких-то колонок нет в заголовке файла.
        """
        reader = self._reader()
        header = reader.fieldnames
        if not header:
            raise CsvValidationError("CSV пустой или не содержит заголовка")

        present = set(header)
        missing_required = [c for c in self._mapping.required_columns() if c not in present]
        if missing_required:
            raise CsvValidationError(
                "Отсутствуют обязательные колонки: " + ", ".join(missing_required)
            )

        # Явно заданные пользователем колонки обязаны существовать; дефолтные,
        # которых нет в файле, просто игнорируются при парсинге.
        missing_explicit = [
            c for c in self._mapping.explicit_optional_columns() if c not in present
        ]
        if missing_explicit:
            raise CsvValidationError(
                "В маппинге указаны отсутствующие колонки: " + ", ".join(missing_explicit)
            )
        return list(header)

    def _row_to_dto(self, row: dict[str, str]) -> WorkItemDTO:
        m = self._mapping

        def cell(col: str | None) -> str | None:
            return row.get(col) if col else None

        assignee: MemberDTO | None = None
        name = cell(m.assignee)
        email = cell(m.assignee_email)
        if (name and name.strip()) or (email and email.strip()):
            assignee = MemberDTO(
                name=(name or email or "").strip(),
                email=email.strip() if email else None,
            )

        return WorkItemDTO(
            external_id=(cell(m.external_id) or None),
            external_key=(cell(m.external_key) or None),
            title=(cell(m.title) or "").strip(),
            type=_parse_type(cell(m.type)),
            raw_status=(cell(m.status) or "").strip(),
            story_points=_parse_float(cell(m.story_points)),
            created_at=_parse_datetime(cell(m.created_at)),
            closed_at=_parse_datetime(cell(m.closed_at)),
            assignee=assignee,
            sprint_name=(cell(m.sprint) or None),
            team_name=(cell(m.team) or None),
        )

    def fetch(self) -> Iterator[WorkItemDTO]:
        self.validate()
        self.row_errors = []
        for line_no, row in enumerate(self._reader(), start=2):  # строка 1 — заголовок
            try:
                dto = self._row_to_dto(row)
                if not dto.title:
                    raise ValueError("пустой заголовок (title)")
                yield dto
            except ValueError as exc:
                self.row_errors.append(f"строка {line_no}: {exc}")
