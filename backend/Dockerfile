# ── Stage 1: builder ─────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build deps in a separate layer so it caches across re-builds
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential libmupdf-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ── Stage 2: runtime ─────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

# Security: run as non-root
RUN useradd --create-home --shell /bin/bash ats
WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application source
COPY --chown=ats:ats . .

# Create runtime directories
RUN mkdir -p uploads logs && chown -R ats:ats uploads logs

USER ats

# Environment defaults (override via docker-compose / Kubernetes secrets)
ENV ENVIRONMENT=production \
    API_HOST=0.0.0.0 \
    API_PORT=8000 \
    API_RELOAD=false \
    UPLOAD_DIR=/app/uploads

EXPOSE 8000

# Graceful shutdown: uvicorn handles SIGTERM via --graceful-timeout
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "2", \
     "--timeout-keep-alive", "30"]
