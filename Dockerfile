
# syntax=docker/dockerfile:1.7

# ==========================================
# Stage 1: Dependencies
# ==========================================
FROM python:3.12-slim AS dependencies

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.13.6 /uv /uvx /bin/

WORKDIR /app

# uv configuration
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_CACHE_DIR=/root/.cache/uv

# Copy dependency files
COPY pyproject.toml uv.lock .python-version ./

# Install locked dependencies
RUN --mount=type=cache,target=/root/.cache/uv,sharing=locked \
    uv sync --frozen --no-install-project


# ==========================================
# Stage 2: Development Runtime
# ==========================================
FROM python:3.12-slim AS runtime

WORKDIR /app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Copy virtual environment
COPY --from=dependencies /opt/venv /opt/venv

# Copy application source
COPY . .

# Expose application and debugger ports
EXPOSE 8000 5678 5679

# Development server
CMD ["python", "-Xfrozen_modules=off", "-m", "debugpy", "--listen", "0.0.0.0:5678", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "/app"]
