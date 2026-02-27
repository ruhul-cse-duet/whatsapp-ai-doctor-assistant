"""
Google Calendar Service — creates calendar events for appointments.
OAuth2 flow + event creation.
"""
import json
from datetime import datetime, timedelta
from typing import Optional
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/calendar"]

CLIENT_CONFIG = {
    "web": {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "redirect_uris": [settings.GOOGLE_REDIRECT_URI],
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
    }
}


def get_oauth_flow() -> Flow:
    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=SCOPES)
    flow.redirect_uri = settings.GOOGLE_REDIRECT_URI
    return flow


def get_authorization_url(doctor_id: str) -> str:
    """Generate Google OAuth URL for the doctor."""
    flow = get_oauth_flow()
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        state=doctor_id,
        prompt="consent",
    )
    return auth_url


async def exchange_code_for_token(code: str) -> dict:
    """Exchange authorization code for token."""
    flow = get_oauth_flow()
    flow.fetch_token(code=code)
    creds = flow.credentials
    return {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": list(creds.scopes),
    }


def build_calendar_service(token_dict: dict):
    creds = Credentials(
        token=token_dict["token"],
        refresh_token=token_dict.get("refresh_token"),
        token_uri=token_dict["token_uri"],
        client_id=token_dict["client_id"],
        client_secret=token_dict["client_secret"],
        scopes=token_dict["scopes"],
    )
    return build("calendar", "v3", credentials=creds)


async def create_calendar_event(
    token_dict: dict,
    calendar_id: str,
    patient_name: str,
    patient_phone: str,
    appointment_datetime: datetime,
    duration_minutes: int,
    reason: str,
) -> Optional[str]:
    """Create a Google Calendar event. Returns event ID or None on failure."""
    try:
        service = build_calendar_service(token_dict)
        end_time = appointment_datetime + timedelta(minutes=duration_minutes)

        event = {
            "summary": f"🩺 Paciente: {patient_name}",
            "description": (
                f"Paciente: {patient_name}\n"
                f"Teléfono: {patient_phone}\n"
                f"Motivo: {reason}\n"
                f"Cita programada por asistente virtual"
            ),
            "start": {
                "dateTime": appointment_datetime.isoformat(),
                "timeZone": "Europe/Madrid",
            },
            "end": {
                "dateTime": end_time.isoformat(),
                "timeZone": "Europe/Madrid",
            },
            "reminders": {
                "useDefault": False,
                "overrides": [
                    {"method": "popup", "minutes": 30},
                    {"method": "email", "minutes": 60},
                ],
            },
        }

        created = service.events().insert(calendarId=calendar_id, body=event).execute()
        logger.info(f"✅ Calendar event created: {created.get('id')}")
        return created.get("id")
    except Exception as e:
        logger.error(f"❌ Calendar event error: {e}")
        return None
