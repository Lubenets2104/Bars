FROM python:3.14-slim AS base
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /backend
COPY --parents=true --exclude=.venv * ./

FROM base AS dev
RUN uv sync --frozen
CMD uv run alembic upgrade head && uv run uvicorn app.main:app --reload --host 0.0.0.0

FROM base AS prod
RUN uv sync --frozen --no-dev
CMD uv run alembic upgrade head && uv run uvicorn app.main:app --host 0.0.0.0

