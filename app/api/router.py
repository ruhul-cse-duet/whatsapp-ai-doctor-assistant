from fastapi import APIRouter
from app.api.routes import auth, whatsapp, calendar, usage, conversations

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(whatsapp.router)
api_router.include_router(calendar.router)
api_router.include_router(usage.router)
api_router.include_router(conversations.router)
