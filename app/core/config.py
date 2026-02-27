from pydantic_settings import BaseSettings
from typing import Literal


class Settings(BaseSettings):
    APP_NAME: str = "WhatsApp AI Doctor Assistant"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # JWT
    SECRET_KEY: str = "change-this-super-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27017"   # default for local/test environments
    MONGODB_DB_NAME: str = "whatsapp_doctor_db"

    # AI Provider
    AI_PROVIDER: Literal["openai", "local"] = "local"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    LOCAL_LLM_BASE_URL: str = "http://localhost:1234/v1"
    LOCAL_LLM_API_KEY: str = "lm-studio"
    LOCAL_LLM_MODEL: str = "local-model"

    # Twilio WhatsApp
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = "whatsapp:+14155238886"

    # Google Calendar
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/calendar/oauth-callback"

    # SaaS Plans
    PLAN_BASIC_DAILY_TOKENS: int = 1_000_000
    PLAN_PRO_DAILY_TOKENS: int = 2_000_000

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
