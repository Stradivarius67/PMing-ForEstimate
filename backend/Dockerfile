# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Зависимости отдельным слоем для кеширования.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
# Конфиг и скрипты Alembic нужны, чтобы запускать миграции прямо из образа:
# CD-джоб `migrate`, dev-сервис `migrate` в compose и ручной `alembic upgrade head`.
COPY alembic.ini ./
COPY alembic ./alembic

EXPOSE 8000

# Healthcheck бьёт в /health эндпоинт.
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status==200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
