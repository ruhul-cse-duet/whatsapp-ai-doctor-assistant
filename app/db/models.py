from beanie import Document, Indexed
from pydantic import EmailStr, Field
from typing import Optional, List, Literal
from datetime import datetime
import uuid


class Doctor(Document):
    """Doctor account - created when doctor registers on the SaaS platform."""
    doctor_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    full_name: str
    email: Indexed(EmailStr, unique=True)
    hashed_password: str
    specialty: str
    phone_number: str                          # Doctor's personal WhatsApp number e.g. +34612345678
    whatsapp_number: str                       # Same as phone or a dedicated WA business number
    plan: Literal["basic", "pro"] = "basic"   # basic=1M tokens/day, pro=2M tokens/day
    is_active: bool = True
    ai_enabled: bool = True
    ai_persona_name: str = "Asistente"        # Name the AI uses in chat (Spanish default)
    preferred_language: str = "es"            # "es" Spanish, "en" English
    google_calendar_token: Optional[dict] = None   # OAuth token stored here
    google_calendar_id: str = "primary"
    morning_report_time: str = "08:00"        # Daily morning schedule report time
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "doctors"


class Conversation(Document):
    """Tracks full conversation history per patient-doctor pair."""
    conversation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    doctor_id: str
    patient_phone: str                         # Patient's WhatsApp number
    patient_name: Optional[str] = None
    messages: List[dict] = []                  # [{role, content, timestamp}]
    language: str = "es"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "conversations"


class Appointment(Document):
    """Appointments created by the AI assistant."""
    appointment_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    doctor_id: str
    patient_phone: str
    patient_name: Optional[str] = None
    appointment_date: datetime
    duration_minutes: int = 30
    reason: str
    google_event_id: Optional[str] = None     # Google Calendar event ID after creation
    status: Literal["scheduled", "confirmed", "cancelled"] = "scheduled"
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "appointments"


class TokenUsage(Document):
    """Tracks daily token usage per doctor for SaaS billing/limiting."""
    doctor_id: str
    date: str                                  # Format: "YYYY-MM-DD"
    tokens_used: int = 0
    tokens_limit: int = 1_000_000
    last_updated: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "token_usage"
