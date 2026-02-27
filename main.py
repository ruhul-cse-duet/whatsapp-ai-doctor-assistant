"""
WhatsApp AI Doctor Assistant — FastAPI Application Entry Point

Architecture:
  POST /api/v1/auth/register       → Doctor registers (picks plan: basic/pro)
  POST /api/v1/auth/login          → Doctor logs in, gets JWT
  GET  /api/v1/auth/me             → Get doctor profile
  PATCH /api/v1/auth/me            → Update AI settings

  POST /api/v1/whatsapp/webhook    → Twilio webhook (patient messages)

  GET  /api/v1/calendar/connect    → Get Google OAuth URL
  GET  /api/v1/calendar/oauth-callback → Handle Google OAuth redirect
  GET  /api/v1/calendar/appointments   → List appointments
  POST /api/v1/calendar/appointments/manual → Create appointment manually

  GET  /api/v1/conversations/      → List all patient conversations
  GET  /api/v1/conversations/{phone} → Get conversation with patient

  GET  /api/v1/usage/today         → Today's token usage
  GET  /api/v1/usage/history       → Last 30 days token history
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.db.database import init_db
from app.api.router import api_router
from app.services.scheduler_service import start_scheduler, stop_scheduler
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("🚀 Starting WhatsApp AI Doctor Assistant API...")
    await init_db()
    start_scheduler()
    yield
    stop_scheduler()
    logger.info("👋 Shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "SaaS WhatsApp AI Doctor Assistant API. "
        "Doctors connect their WhatsApp, patients chat with an AI that schedules appointments."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS — allow frontend dashboard to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # In production: set to your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "ai_provider": settings.AI_PROVIDER,
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "healthy"}
