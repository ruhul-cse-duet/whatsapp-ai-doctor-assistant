from pydantic import BaseModel, EmailStr
from typing import Optional, Literal
from datetime import datetime


# ── Auth Schemas ─────────────────────────────
class DoctorRegister(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    specialty: str
    phone_number: str
    whatsapp_number: str
    plan: Literal["basic", "pro"] = "basic"
    preferred_language: str = "es"
    ai_persona_name: str = "Asistente"


class DoctorLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    doctor_id: str
    plan: str


# ── Doctor Profile ────────────────────────────
class DoctorUpdate(BaseModel):
    full_name: Optional[str] = None
    specialty: Optional[str] = None
    ai_persona_name: Optional[str] = None
    preferred_language: Optional[str] = None
    morning_report_time: Optional[str] = None
    ai_enabled: Optional[bool] = None


class DoctorProfile(BaseModel):
    doctor_id: str
    full_name: str
    email: str
    specialty: str
    phone_number: str
    whatsapp_number: str
    plan: str
    ai_enabled: bool
    ai_persona_name: str
    preferred_language: str
    morning_report_time: str
    created_at: datetime


# ── WhatsApp Webhook ──────────────────────────
class WhatsAppIncoming(BaseModel):
    """Twilio sends form data; we parse it into this schema."""
    From: str       # e.g. "whatsapp:+34612345678"
    To: str         # Doctor's Twilio WhatsApp number
    Body: str       # Message text from patient


# ── Appointment ───────────────────────────────
class AppointmentCreate(BaseModel):
    doctor_id: str
    patient_phone: str
    patient_name: Optional[str] = None
    appointment_date: datetime
    duration_minutes: int = 30
    reason: str


class AppointmentResponse(BaseModel):
    appointment_id: str
    doctor_id: str
    patient_phone: str
    patient_name: Optional[str]
    appointment_date: datetime
    duration_minutes: int
    reason: str
    status: str
    google_event_id: Optional[str]
    created_at: datetime


# ── Token Usage ───────────────────────────────
class TokenUsageResponse(BaseModel):
    doctor_id: str
    date: str
    tokens_used: int
    tokens_limit: int
    tokens_remaining: int
    usage_percent: float
