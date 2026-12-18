# syntax=docker/dockerfile:1
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
RUN pip install --no-cache-dir "uv>=0.11,<0.12"
WORKDIR /app/services/api

# Dependencies first (cached layer), from the committed lockfile.
COPY services/api/pyproject.toml services/api/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY services/api/ ./
COPY schemas/ /app/schemas/
RUN uv sync --frozen --no-dev

RUN useradd --system --uid 10001 moi && chown -R moi /app
USER moi
ENV PATH="/app/services/api/.venv/bin:$PATH"
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
