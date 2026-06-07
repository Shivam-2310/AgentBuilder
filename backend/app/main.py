import logging
import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import init_db
from app.models import *  # noqa: F401,F403 — ensure all models are imported for table creation
from app.plugins.registry import PluginRegistry
from app.routers import (
    auth,
    users,
    agents,
    orchestrator,
    build,
    knowledge,
    branding,
    analytics,
    providers,
    plugins,
    public,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — runs startup/shutdown tasks."""
    # Startup
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database initialized successfully.")

    logger.info("Discovering agent plugins...")
    PluginRegistry.discover()
    logger.info("Plugin discovery complete — %d plugins loaded", len(PluginRegistry.list_all()))

    yield
    # Shutdown (add cleanup here later)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI Agent Builder Platform API",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global Exception Handler ──────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Log full traceback for any unhandled exception."""
    logger.error(
        "Unhandled exception on %s %s:\n%s",
        request.method,
        request.url.path,
        "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(agents.router, prefix="/api/v1")
app.include_router(orchestrator.router, prefix="/api/v1")
app.include_router(build.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1")
app.include_router(branding.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(providers.router, prefix="/api/v1")
app.include_router(plugins.router, prefix="/api/v1")
app.include_router(public.router)  # Public routes have their own prefix


# ── Health Check ──────────────────────────────────────────────────────────────
@app.get("/api/v1/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "plugins_loaded": len(PluginRegistry.list_all()),
    }
