"""
Calendar Routes — Google Calendar OAuth flow + appointment management.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from datetime import datetime
from app.api.routes.auth import get_current_doctor
from app.db.models import Doctor, Appointment
from app.schemas.schemas import AppointmentCreate, AppointmentResponse
from app.services.calendar_service import get_authorization_url, exchange_code_for_token, create_calendar_event
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/calendar", tags=["Calendar"])


@router.get("/connect")
async def connect_google_calendar(doctor: Doctor = Depends(get_current_doctor)):
    """
    Step 1: Doctor clicks "Connect Google Calendar" on dashboard.
    Returns the Google OAuth URL to redirect doctor to.
    """
    auth_url = get_authorization_url(doctor.doctor_id)
    return {"auth_url": auth_url, "message": "Redirect the doctor to this URL"}


@router.get("/oauth-callback")
async def oauth_callback(
    code: str = Query(...),
    state: str = Query(...),  # state = doctor_id
):
    """
    Step 2: Google redirects here after doctor grants permission.
    We exchange the code for a token and store it.
    """
    token_dict = await exchange_code_for_token(code)

    doctor = await Doctor.find_one(Doctor.doctor_id == state)
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    doctor.google_calendar_token = token_dict
    await doctor.save()

    logger.info(f"✅ Google Calendar connected for doctor: {doctor.doctor_id}")
    return {"message": "Google Calendar connected successfully!", "doctor_id": state}


@router.get("/status")
async def calendar_status(doctor: Doctor = Depends(get_current_doctor)):
    """Check if doctor has Google Calendar connected."""
    return {
        "connected": doctor.google_calendar_token is not None,
        "calendar_id": doctor.google_calendar_id,
    }


@router.get("/appointments", response_model=list[AppointmentResponse])
async def get_appointments(
    date: str = Query(None, description="Filter by date YYYY-MM-DD"),
    doctor: Doctor = Depends(get_current_doctor),
):
    """Get doctor's appointments (all or by date)."""
    query = [Appointment.doctor_id == doctor.doctor_id]
    if date:
        try:
            day_start = datetime.strptime(date, "%Y-%m-%d")
            from datetime import timedelta
            day_end = day_start + timedelta(days=1)
            query.append(Appointment.appointment_date >= day_start)
            query.append(Appointment.appointment_date < day_end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")

    appointments = await Appointment.find(*query).sort("appointment_date").to_list()
    return [
        AppointmentResponse(
            appointment_id=a.appointment_id,
            doctor_id=a.doctor_id,
            patient_phone=a.patient_phone,
            patient_name=a.patient_name,
            appointment_date=a.appointment_date,
            duration_minutes=a.duration_minutes,
            reason=a.reason,
            status=a.status,
            google_event_id=a.google_event_id,
            created_at=a.created_at,
        )
        for a in appointments
    ]


@router.post("/appointments/manual", response_model=AppointmentResponse, status_code=201)
async def create_appointment_manual(
    data: AppointmentCreate,
    doctor: Doctor = Depends(get_current_doctor),
):
    """Manually create an appointment (from dashboard, not AI)."""
    appointment = Appointment(
        doctor_id=doctor.doctor_id,
        patient_phone=data.patient_phone,
        patient_name=data.patient_name,
        appointment_date=data.appointment_date,
        duration_minutes=data.duration_minutes,
        reason=data.reason,
        status="scheduled",
    )
    await appointment.insert()

    if doctor.google_calendar_token:
        event_id = await create_calendar_event(
            token_dict=doctor.google_calendar_token,
            calendar_id=doctor.google_calendar_id,
            patient_name=data.patient_name or "Paciente",
            patient_phone=data.patient_phone,
            appointment_datetime=data.appointment_date,
            duration_minutes=data.duration_minutes,
            reason=data.reason,
        )
        if event_id:
            appointment.google_event_id = event_id
            await appointment.save()

    return AppointmentResponse(**appointment.model_dump())


@router.patch("/appointments/{appointment_id}/cancel")
async def cancel_appointment(
    appointment_id: str,
    doctor: Doctor = Depends(get_current_doctor),
):
    appt = await Appointment.find_one(
        Appointment.appointment_id == appointment_id,
        Appointment.doctor_id == doctor.doctor_id,
    )
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    appt.status = "cancelled"
    await appt.save()
    return {"message": "Appointment cancelled", "appointment_id": appointment_id}
