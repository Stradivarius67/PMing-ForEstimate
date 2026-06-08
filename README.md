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

## Лицензия

[MIT](LICENSE).
