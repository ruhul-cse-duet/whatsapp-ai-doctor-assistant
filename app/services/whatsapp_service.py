"""
WhatsApp Service — sends messages via Twilio WhatsApp API.
"""
from twilio.rest import Client
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


def get_twilio_client() -> Client:
    return Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)


async def send_whatsapp_message(to_number: str, message: str) -> bool:
    """
    Send a WhatsApp message to a patient.
    to_number: e.g. "+34612345678" — we add "whatsapp:" prefix automatically.
    """
    try:
        client = get_twilio_client()
        to = f"whatsapp:{to_number}" if not to_number.startswith("whatsapp:") else to_number
        client.messages.create(
            from_=settings.TWILIO_WHATSAPP_FROM,
            to=to,
            body=message,
        )
        logger.info(f"✅ WhatsApp sent to {to_number}")
        return True
    except Exception as e:
        logger.error(f"❌ WhatsApp send error: {e}")
        return False


async def send_doctor_daily_report(doctor_whatsapp: str, report_text: str) -> bool:
    """Send morning appointment report to the doctor."""
    return await send_whatsapp_message(doctor_whatsapp, report_text)
