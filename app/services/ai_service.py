"""
AI Service — handles LLM calls with:
  - OpenAI (production) or LM Studio (local testing) via same OpenAI SDK
  - Spanish/English bilingual doctor assistant persona
  - Appointment intent detection and structured extraction
  - Daily token usage tracking per doctor (SaaS plan limits)
"""
import json
import re
from datetime import datetime, date
from typing import Optional
from openai import AsyncOpenAI
from app.core.config import settings
from app.db.models import Doctor, Conversation, TokenUsage
import logging

logger = logging.getLogger(__name__)


def get_ai_client() -> AsyncOpenAI:
    """Return OpenAI client pointing to OpenAI or LM Studio based on config."""
    if settings.AI_PROVIDER == "local":
        return AsyncOpenAI(
            base_url=settings.LOCAL_LLM_BASE_URL,
            api_key=settings.LOCAL_LLM_API_KEY,
        )
    return AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


def get_model_name() -> str:
    if settings.AI_PROVIDER == "local":
        return settings.LOCAL_LLM_MODEL
    return settings.OPENAI_MODEL


SYSTEM_PROMPT_TEMPLATE = """
You are {persona_name}, a professional and friendly medical assistant working for Dr. {doctor_name} ({specialty}).

CRITICAL RULES:
1. NEVER reveal you are an AI or a bot. You are a human assistant working for the doctor.
2. Always respond in the SAME language the patient uses. The doctor's patients are primarily Spanish speakers.
3. Be empathetic, professional, and concise.
4. Your main goals: answer general questions, schedule appointments, and provide office information.
5. You CANNOT give medical diagnoses or prescribe medication. Always say the doctor will evaluate them.
6. When the patient wants to schedule an appointment, extract: patient name, preferred date/time, and reason.
7. Confirm appointments warmly and professionally.
8. If asked about emergencies, always recommend calling emergency services (112 in Spain).

APPOINTMENT EXTRACTION:
When you detect appointment intent, at the END of your response include a hidden JSON block like:
<APPOINTMENT_DATA>
{{
  "wants_appointment": true,
  "patient_name": "extracted name or null",
  "preferred_datetime": "ISO format or null",
  "reason": "reason for visit or null",
  "confirmed": true/false
}}
</APPOINTMENT_DATA>

If no appointment intent, do NOT include this block.

Today's date: {today}
Current time: {current_time}
"""


async def check_token_limit(doctor_id: str, plan: str) -> bool:
    """Returns True if doctor still has tokens available today."""
    today_str = date.today().isoformat()
    usage = await TokenUsage.find_one(
        TokenUsage.doctor_id == doctor_id,
        TokenUsage.date == today_str
    )
    if not usage:
        return True  # No usage yet today = OK
    limit = (
        settings.PLAN_PRO_DAILY_TOKENS if plan == "pro"
        else settings.PLAN_BASIC_DAILY_TOKENS
    )
    return usage.tokens_used < limit


async def record_token_usage(doctor_id: str, plan: str, tokens: int):
    """Increment daily token usage for a doctor."""
    today_str = date.today().isoformat()
    limit = (
        settings.PLAN_PRO_DAILY_TOKENS if plan == "pro"
        else settings.PLAN_BASIC_DAILY_TOKENS
    )
    usage = await TokenUsage.find_one(
        TokenUsage.doctor_id == doctor_id,
        TokenUsage.date == today_str
    )
    if usage:
        usage.tokens_used += tokens
        usage.last_updated = datetime.utcnow()
        await usage.save()
    else:
        await TokenUsage(
            doctor_id=doctor_id,
            date=today_str,
            tokens_used=tokens,
            tokens_limit=limit,
        ).insert()


def extract_appointment_data(text: str) -> Optional[dict]:
    """Parse hidden <APPOINTMENT_DATA> block from AI response."""
    pattern = r"<APPOINTMENT_DATA>(.*?)</APPOINTMENT_DATA>"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            logger.warning("Failed to parse appointment JSON from AI response")
    return None


def clean_response(text: str) -> str:
    """Remove the hidden appointment block before sending to patient."""
    return re.sub(r"<APPOINTMENT_DATA>.*?</APPOINTMENT_DATA>", "", text, flags=re.DOTALL).strip()


async def get_ai_reply(
    doctor: Doctor,
    conversation: Conversation,
    patient_message: str,
) -> tuple[str, Optional[dict]]:
    """
    Main AI reply function.
    Returns: (clean_reply_text, appointment_data_or_None)
    """
    # Check token limit
    has_quota = await check_token_limit(doctor.doctor_id, doctor.plan)
    if not has_quota:
        msg = (
            "Lo siento, el asistente no está disponible por el momento. "
            "Por favor contacte directamente con la clínica."
            if doctor.preferred_language == "es"
            else "Sorry, the assistant is temporarily unavailable. Please contact the clinic directly."
        )
        return msg, None

    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
        persona_name=doctor.ai_persona_name,
        doctor_name=doctor.full_name,
        specialty=doctor.specialty,
        today=date.today().strftime("%A, %d %B %Y"),
        current_time=datetime.now().strftime("%H:%M"),
    )

    # Build messages array from conversation history
    messages = [{"role": "system", "content": system_prompt}]
    for msg in conversation.messages[-20:]:   # Last 20 messages for context
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": patient_message})

    client = get_ai_client()
    model = get_model_name()

    try:
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=1024,
        )
        raw_reply = response.choices[0].message.content
        usage = response.usage
        total_tokens = usage.total_tokens if usage else 500

        await record_token_usage(doctor.doctor_id, doctor.plan, total_tokens)

        appointment_data = extract_appointment_data(raw_reply)
        clean_reply = clean_response(raw_reply)
        return clean_reply, appointment_data

    except Exception as e:
        logger.error(f"AI Service Error: {e}")
        return "Lo siento, hubo un error. Por favor intente de nuevo.", None
