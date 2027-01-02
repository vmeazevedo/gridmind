# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv
FROM python:3.11-slim-bookworm@sha256:239247b4474bd06f64928957080b8b3f0e6b889288c1d1c9cbe77ad489628254 AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src PATH="/app/.venv/bin:$PATH" HOME=/tmp

FROM base AS dependencies
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    UV_CACHE_DIR=/root/.cache/uv uv sync --locked --no-install-project --no-dev --extra dashboard --no-python-downloads

FROM base AS runtime
COPY --from=dependencies /app/.venv /app/.venv
COPY src/ src/
COPY scripts/ scripts/
COPY LICENSE README.md ./
USER 1000:1000
EXPOSE 8000 8501
CMD ["python", "-m", "uvicorn", "gridmind.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
