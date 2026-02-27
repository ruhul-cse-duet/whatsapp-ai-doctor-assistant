"""
WhatsApp Webhook Route — receives messages from Twilio, processes via AI, responds to patient.

HOW IT WORKS:
1. Patient sends WhatsApp message to doctor's Twilio number
2. Twilio calls POST /api/v1/whatsapp/webhook with doctor's number in "To" field
3. We look up which doctor owns that number
4. We get/create conversation history for that patient
5. AI generates reply (bilingual, persona-based)
6. If appointment detected → create Appointment doc + Google Calendar event
7. Reply sent back to patient via Twilio
"""
from fastapi import APIRouter, Request, Form, HTTPException, Response
from datetime import datetime
from app.db.models import Doctor, Conversation, Appointment
from app.services.ai_service import get_ai_reply
from app.services.whatsapp_service import send_whatsapp_message
from app.services.calendar_service import create_calendar_event
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/whatsapp", tags=["WhatsApp"])


@router.post("/webhook")
async def whatsapp_webhook(
    request: Request,
    From: str = Form(...),
    To: str = Form(...),
    Body: str = Form(...),
):
    """
    Twilio WhatsApp webhook endpoint.
    Configure this URL in Twilio console as your WhatsApp sandbox webhook.
    """
    patient_phone = From.replace("whatsapp:", "")
    doctor_wa_number = To.replace("whatsapp:", "")

    logger.info(f"📱 Message from {patient_phone} → doctor WA: {doctor_wa_number}")

    # Find doctor by their WhatsApp number
    doctor = await Doctor.find_one(Doctor.whatsapp_number == doctor_wa_number)
    if not doctor:
        logger.warning(f"No doctor found for WA number: {doctor_wa_number}")
        return Response(content="", media_type="text/xml")

    if not doctor.ai_enabled:
        return Response(content="", media_type="text/xml")

    # Get or create conversation
    conversation = await Conversation.find_one(
        Conversation.doctor_id == doctor.doctor_id,
        Conversation.patient_phone == patient_phone,
    )
    if not conversation:
        conversation = Conversation(
            doctor_id=doctor.doctor_id,
            patient_phone=patient_phone,
            language=doctor.preferred_language,
        )
        await conversation.insert()

    # Get AI reply
    ai_reply, appointment_data = await get_ai_reply(doctor, conversation, Body)

    # Save message history
    now = datetime.utcnow().isoformat()
    conversation.messages.append({"role": "user", "content": Body, "timestamp": now})
    conversation.messages.append({"role": "assistant", "content": ai_reply, "timestamp": now})
    conversation.updated_at = datetime.utcnow()
    await conversation.save()

    # Handle appointment creation
    if appointment_data and appointment_data.get("confirmed") and appointment_data.get("wants_appointment"):
        await _create_appointment(doctor, patient_phone, appointment_data)

    # Send reply via Twilio
    await send_whatsapp_message(patient_phone, ai_reply)

    # Return empty TwiML (we already sent via API, not TwiML response)
    return Response(
        content='<?xml version="1.0" encoding="UTF-8"?><Response></Response>',
        media_type="text/xml"
    )


async def _create_appointment(doctor: Doctor, patient_phone: str, data: dict):
    """Create appointment in DB and Google Calendar."""
    try:
        appt_datetime = None
        if data.get("preferred_datetime"):
            try:
                appt_datetime = datetime.fromisoformat(data["preferred_datetime"])
            except ValueError:
                pass

        if not appt_datetime:
            logger.warning("Appointment detected but no valid datetime extracted")
            return

        appointment = Appointment(
            doctor_id=doctor.doctor_id,
            patient_phone=patient_phone,
            patient_name=data.get("patient_name"),
            appointment_date=appt_datetime,
            reason=data.get("reason") or "Consulta general",
            status="scheduled",
        )
        await appointment.insert()

        # Add to Google Calendar if doctor has connected it
        if doctor.google_calendar_token:
            event_id = await create_calendar_event(
                token_dict=doctor.google_calendar_token,
                calendar_id=doctor.google_calendar_id,
                patient_name=data.get("patient_name") or "Paciente",
                patient_phone=patient_phone,
                appointment_datetime=appt_datetime,
                duration_minutes=30,
                reason=data.get("reason") or "Consulta general",
            )
            if event_id:
                appointment.google_event_id = event_id
                await appointment.save()

        logger.info(f"✅ Appointment created: {appointment.appointment_id}")
    except Exception as e:
        logger.error(f"❌ Error creating appointment: {e}")
