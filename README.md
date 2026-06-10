# PM Metrics

Приложение для сбора и визуализации продуктовых и проектных метрик (PM Metrics).

## Структура монорепо

| Каталог          | Назначение                                                        |
| ---------------- | ----------------------------------------------------------------- |
| `backend/`       | API-сервер на FastAPI (Python).                                   |
| `frontend/`      | Веб-клиент на React + Vite + TypeScript.                          |
| `streamlit_mvp/` | Быстрый MVP-прототип дашборда на Streamlit (для ранней проверки). |
| `infra/`         | Инфраструктура: `docker-compose`, конфиги окружения.             |
| `.github/`       | CI/CD пайплайны (GitHub Actions).                                 |

## Технологический стек

- **Backend:** Python 3.12, FastAPI, Uvicorn, SQLAlchemy (Postgres), Redis.
- **Frontend:** React 18, Vite, TypeScript, React Router.
- **MVP:** Streamlit.
- **Инфраструктура:** Docker, docker-compose, Postgres, Redis.
- **Качество кода:** ruff, black (Python); eslint, prettier (TS); pre-commit.

## Быстрый старт (разработка)

### Через docker-compose

```bash
cd infra
docker compose up --build
```

Поднимутся: backend (`:8000`), frontend (`:5173`), Postgres (`:5432`), Redis (`:6379`).

### Локально, по сервисам

**Backend:**

```bash
cd backend
python -m venv .venv && . .venv/Scripts/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --reload
```

Проверка: `GET http://localhost:8000/health`.

Интерактивная OpenAPI-документация: `http://localhost:8000/docs` (Swagger UI) и
`http://localhost:8000/redoc`. Метрики — под `/metrics/*`, дашборды — `/dashboards`.

**Фоновый воркер (синхронизация коннекторов через Redis):**

```bash
cd backend
python -m app.worker   # требует запущенный Redis
```

Постановка задачи в очередь — через `app.tasks.enqueue_sync(source, project_key, params)`.

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

**Streamlit MVP:**

```bash
cd streamlit_mvp
pip install -r requirements.txt
streamlit run app.py
```

## Качество кода

Установить хуки pre-commit:

```bash
pip install pre-commit
pre-commit install
```

Запустить проверки вручную:

```bash
pre-commit run --all-files
```

## Документация

- [Определения метрик](docs/metrics.md) — формулы, канонические стадии.
- [API](docs/api.md) — аутентификация, эндпоинты, примеры (плюс live `/docs`).
- [Гайд пользователя](docs/user-guide.md) — вход, проекты, импорт, дашборд, экспорт.

## Self-hosted развёртывание

### Требования

- Docker + Docker Compose v2.
- Домен/обратный прокси (опционально) для HTTPS.

### Окружения и секреты

Конфигурация задаётся через переменные окружения (см. `backend/.env.example` и
`infra/.env.production.example`). Ключевые переменные:

| Переменная        | Назначение                                              |
| ----------------- | ------------------------------------------------------- |
| `DATABASE_URL`    | строка подключения к Postgres (`postgresql+psycopg://`) |
| `REDIS_URL`       | подключение к Redis (кеш + очередь)                     |
| `SECRET_KEY`      | секрет для подписи JWT — **обязательно** сменить в проде |
| `LOG_LEVEL`       | уровень логирования (`INFO`/`DEBUG`/`WARNING`)          |
| `SENTRY_DSN`      | DSN Sentry; если задан — включается трекинг ошибок      |

Сгенерировать секрет: `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

**Никогда не коммитьте** реальные `.env`-файлы — в репозитории только `*.example`.
В CI/CD секреты задаются через GitHub Environments (`production`): `DATABASE_URL`,
`DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, `DEPLOY_PATH`.

### Запуск в продакшене

```bash
cd infra
cp .env.production.example .env.production   # заполнить секреты
docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file .env.production pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file .env.production up -d
```

Поднимаются: `backend`, `worker` (фоновая синхронизация), `frontend` (nginx со
статикой), `postgres`, `redis`. Прод-оверрей использует готовые образы из GHCR,
включает `restart: always` и не публикует порты БД/Redis наружу.

### Миграции БД

Применяются автоматически в CD-пайплайне (job `migrate`), либо вручную:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm backend alembic upgrade head
```

### Мониторинг

- **Liveness:** `GET /health` — жив ли процесс (для k8s/Docker healthcheck).
- **Readiness:** `GET /health/ready` — проверяет Postgres (обязателен, иначе 503)
  и Redis (опционален). Удобно для проб готовности и балансировщика.
- **Логи:** структурированные, уровень через `LOG_LEVEL`; собираются стандартным
  драйвером логов Docker (`docker compose logs -f`).
- **Sentry:** при заданном `SENTRY_DSN` ошибки и трейсы уходят в Sentry.

### CI/CD

- **CI** (`.github/workflows/ci.yml`): на каждый PR — линт и тесты (backend + frontend).
- **CD** (`.github/workflows/cd.yml`): на push в `main`/тег `v*` — сборка и публикация
  образов backend/frontend в GHCR, прогон миграций, деплой на сервер по SSH.

## Лицензия

[MIT](LICENSE).
