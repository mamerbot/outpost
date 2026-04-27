FROM python:3.11-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy pyproject.toml and lockfile first for caching
COPY pyproject.toml uv.lock .

# Install dependencies
RUN uv sync --frozen --no-install-project

# Copy source
COPY src/ src/
COPY .env.example .env

# Create non-root user
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

ENV PYTHONPATH=/app/src
ENV HERMES_ENDPOINT=http://localhost:8000

EXPOSE 7860

CMD ["uv", "run", "outpost", "serve", "--host", "0.0.0.0", "--port", "7860"]
