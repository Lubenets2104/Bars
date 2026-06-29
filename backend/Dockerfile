FROM python:3.14-slim AS base
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /backend
COPY pyproject.toml uv.lock ./

FROM base AS dev
RUN uv sync
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app
COPY storage ./storage
CMD uv run alembic upgrade head && uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

FROM base AS prod
RUN uv sync --no-dev
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app
COPY storage ./storage
CMD uv run alembic upgrade head && uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
