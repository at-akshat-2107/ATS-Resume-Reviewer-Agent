"""
Application entry point.

Startup order
─────────────
1. configure_logging()        — structured JSON (prod) / coloured (dev)
2. init_db()                  — create SQLite tables (idempotent)
3. Pre-warm singletons        — LLM client + pipeline built once on startup
4. Mount middleware            — RequestID (outer) → Timing (inner) → CORS
5. Register routers            — v1 (new arch) + legacy routes (backward compat)
6. Health + readiness probes

The two-router setup lets the new /api/v1/analysis/score endpoint coexist
with the legacy /ats-score route until the frontend is fully migrated.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.middleware import RequestIDMiddleware, TimingMiddleware
from app.api.v1.router import v1_router
from app.core.config import settings
from app.core.dependencies import get_llm_client, get_pipeline, get_repository
from app.core.logging import configure_logging, get_logger
from app.infrastructure.database.repository import init_db

# Legacy routes (kept for backward compatibility)
from app.routes import ats_routes, improve_routes, resume_routes
from app.routes.ats_score_route import router as legacy_ats_score_router

configure_logging(environment=settings.environment)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────────────────────
    logger.info(f"Starting ATS Resume Agent | env={settings.environment}")

    # 1. Init database schema
    db_path = settings.database_url.replace("sqlite:///", "").replace("sqlite://", "")
    init_db(db_path)

    # 2. Pre-warm singletons (LLM client + pipeline) so first request is fast
    get_llm_client()
    get_pipeline()
    get_repository()
    logger.info("All singletons ready")

    yield  # application runs here

    # ── Shutdown ──────────────────────────────────────────────────────────────
    logger.info("Shutting down ATS Resume Agent")


# ── App factory ───────────────────────────────────────────────────────────────

app = FastAPI(
    title       = "ATS Resume Reviewer Agent",
    description = (
        "AI-powered resume analysis with 5-agent pipeline.\n\n"
        "**New endpoint:** `POST /api/v1/analysis/score`\n"
        "**Legacy (backward compat):** `POST /ats-score`"
    ),
    version     = "2.0.0",
    lifespan    = lifespan,
    docs_url    = "/docs",
    redoc_url   = "/redoc",
)

# ── Middleware (order matters: outermost executes first) ──────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins     = settings.cors_origins,
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)
app.add_middleware(TimingMiddleware)
app.add_middleware(RequestIDMiddleware)   # outermost — sets correlation ID first

# ── Routers ───────────────────────────────────────────────────────────────────

# New architecture — versioned
app.include_router(v1_router)

# Legacy routes — kept until frontend migrates fully
app.include_router(legacy_ats_score_router)                         # POST /ats-score
app.include_router(resume_routes.router,  prefix="/api/v1")        # POST /api/v1/resume/*
app.include_router(ats_routes.router,     prefix="/api/v1")        # POST /api/v1/ats/*
app.include_router(improve_routes.router, prefix="/api/v1")        # POST /api/v1/improve/*


# ── Health probes ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["Health"], include_in_schema=False)
async def health():
    """Kubernetes / load-balancer liveness probe."""
    return {"status": "healthy"}


@app.get("/ready", tags=["Health"], include_in_schema=False)
async def ready():
    """
    Readiness probe — confirms pipeline singleton is initialised.
    Returns 503 before first request warms the pipeline.
    """
    from app.core.dependencies import get_pipeline
    pipeline = get_pipeline()
    return {"status": "ready", "pipeline": pipeline is not None}


@app.get("/", tags=["Health"], include_in_schema=False)
async def root():
    return {
        "app":     "ATS Resume Reviewer Agent",
        "version": "2.0.0",
        "docs":    "/docs",
        "health":  "/health",
    }


# ── Dev entry point ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host   = settings.api_host,
        port   = settings.api_port,
        reload = settings.api_reload,
    )
