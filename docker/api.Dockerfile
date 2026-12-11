# STATUS: UNTESTED — Docker is not installed on the EvoTune build/test machine.
# Verify locally with `docker compose build api` before relying on this image.

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    EVOTUNE_HOST=0.0.0.0 \
    EVOTUNE_PORT=8000 \
    EVOTUNE_DB_URL=sqlite:////app/data/evotune.db

WORKDIR /app

# Create a non-root user for runtime execution.
RUN useradd --create-home --shell /bin/bash evotune

# Copy package metadata and source required to install EvoTune.
COPY pyproject.toml alembic.ini LICENSE NOTICE ./
COPY evotune ./evotune

RUN pip install --no-cache-dir . && \
    mkdir -p /app/data && \
    chown -R evotune:evotune /app

USER evotune

EXPOSE 8000

CMD ["evotune-api"]
