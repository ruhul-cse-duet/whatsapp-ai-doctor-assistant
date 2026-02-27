from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
from app.db.models import Doctor, Conversation, Appointment, TokenUsage


async def init_db():
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    await init_beanie(
        database=client[settings.MONGODB_DB_NAME],
        document_models=[Doctor, Conversation, Appointment, TokenUsage],
    )
    print(f"✅ Connected to MongoDB: {settings.MONGODB_DB_NAME}")
