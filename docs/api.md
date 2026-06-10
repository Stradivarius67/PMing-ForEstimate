# API

Базовый префикс в разработке — `/api` (Vite/nginx проксируют на backend).
Интерактивная документация: **`/docs`** (Swagger UI), **`/redoc`**, схема —
`/openapi.json`.

## Аутентификация

JWT (Bearer). Получите токен и передавайте его в заголовке
`Authorization: Bearer <token>`.

```bash
# Регистрация
curl -X POST /api/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"me@example.com","password":"supersecret"}'

# Вход -> { "access_token": "...", "token_type": "bearer" }
curl -X POST /api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"me@example.com","password":"supersecret"}'

# Текущий пользователь
curl /api/auth/me -H "Authorization: Bearer $TOKEN"
```

## Проекты и доступ

Доступ к данным разграничен по членству в проекте (`project_members`).
Создатель проекта становится владельцем.

| Метод | Путь                 | Описание                              |
| ----- | -------------------- | ------------------------------------- |
| GET   | `/projects`          | проекты, доступные пользователю       |
| POST  | `/projects`          | создать проект (стать владельцем)     |
| GET   | `/projects/{id}`     | проект (если есть доступ)             |

## Импорт данных

```bash
curl -X POST "/api/projects/1/import" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: text/csv" \
  --data-binary @tasks.csv
```

Обязательные колонки: `title`, `status`. Опциональные: `id`, `key`, `type`,
`assignee`, `story_points`, `sprint`, `team`, `created_at`, `closed_at`.
Ответ — отчёт `{ created, updated, total, row_errors }`.

## Метрики

Все эндпоинты требуют авторизации и доступа к проекту. Общие query-параметры:
`project_id` (обяз.), `team_id`, `sprint_id`, `date_from`, `date_to`.

| Путь                          | Доп. параметры              |
| ----------------------------- | --------------------------- |
| `/metrics/lead-time`          | —                           |
| `/metrics/cycle-time`         | —                           |
| `/metrics/velocity`           | —                           |
| `/metrics/burndown`           | `sprint_id`, `use_points`   |
| `/metrics/planned-vs-actual`  | —                           |
| `/metrics/defect-rate`        | —                           |
| `/metrics/sla`                | `target_days`, `include_open` |
| `/metrics/team-load`          | —                           |

```bash
curl "/api/metrics/lead-time?project_id=1&date_from=2026-01-01" \
  -H "Authorization: Bearer $TOKEN"
```

Агрегаты кешируются в Redis; кеш сбрасывается после импорта/синхронизации.

## Дашборды

| Метод  | Путь                          | Описание                       |
| ------ | ----------------------------- | ------------------------------ |
| GET    | `/dashboards/widget-catalog`  | каталог виджетов и их параметров |
| GET    | `/dashboards`                 | список (по доступным проектам) |
| POST   | `/dashboards`                 | создать пресет                 |
| GET    | `/dashboards/{id}`            | получить                        |
| PUT    | `/dashboards/{id}`            | обновить                        |
| DELETE | `/dashboards/{id}`            | удалить                         |

Конфиг дашборда: `{ "widgets": [ { "id", "type", "title?", "params" } ] }`.

## Здоровье

| Путь             | Назначение                                       |
| ---------------- | ------------------------------------------------ |
| `/health`        | liveness — жив ли процесс                         |
| `/health/ready`  | readiness — состояние Postgres (обяз.) и Redis    |
