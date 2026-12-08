FROM ghcr.io/astral-sh/uv:0.9.18-python3.13-bookworm-slim
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN groupadd --gid 10001 alter && useradd --uid 10001 --gid 10001 --create-home alter
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv lock --check --offline \
    && UV_HTTP_TIMEOUT=120 UV_LINK_MODE=copy uv sync --frozen --no-install-project
COPY backend/ ./
USER alter
