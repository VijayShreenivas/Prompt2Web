"""
Prompt2Web AI Studio - Backend Entry Point
FastAPI application with CORS, router registration, and lifespan management.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import setup_logging
from app.api.routes import generate, project

# Initialize structured logging
setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown hooks."""
    import logging
    logger = logging.getLogger("prompt2web")
    logger.info("Starting Prompt2Web AI Studio backend...")
    logger.info(f"   Environment : {settings.ENVIRONMENT}")
    logger.info(f"   AI Provider : {settings.DEFAULT_AI_PROVIDER}")
    yield
    logger.info("Shutting down Prompt2Web AI Studio backend. Cleaning up preview instances...")
    from app.services.preview import preview_manager
    preview_manager.cleanup()
    logger.info("Cleanup complete.")


app = FastAPI(
    title="Prompt2Web AI Studio API",
    description="Production-grade API for AI-powered website generation.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS Middleware
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(generate.router, prefix="/api/v1", tags=["Generation"])
app.include_router(project.router,  prefix="/api/v1", tags=["Projects"])

from fastapi.staticfiles import StaticFiles
import os

# Ensure the generated directory exists
os.makedirs(settings.GENERATED_DIR, exist_ok=True)
# Mount the generated folder to serve static HTML projects directly
app.mount("/projects", StaticFiles(directory=settings.GENERATED_DIR), name="projects")


@app.get("/health", tags=["Health"])
async def health_check():
    """Quick health-check endpoint for load balancers and monitoring."""
    return JSONResponse({"status": "ok", "version": "1.0.0"})
