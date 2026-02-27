"""
Scheduler Service — runs background jobs:
  - Every morning: sends appointment summary to each doctor via WhatsApp
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime, timedelta
from app.db.models import Doctor, Appointment
from app.services.whatsapp_service import send_doctor_daily_report
import logging

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def send_morning_reports():
    """Send daily appointment summary to all active doctors."""
    logger.info("📅 Running morning appointment reports...")
    doctors = await Doctor.find(Doctor.is_active == True).to_list()

    for doctor in doctors:
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + timedelta(days=1)

        appointments = await Appointment.find(
            Appointment.doctor_id == doctor.doctor_id,
            Appointment.appointment_date >= today,
            Appointment.appointment_date < tomorrow,
            Appointment.status != "cancelled",
        ).sort("appointment_date").to_list()

        if not appointments:
            report = (
                f"🌅 Buenos días, Dr. {doctor.full_name}!\n\n"
                f"📋 No tiene citas programadas para hoy.\n\n"
                f"¡Que tenga un excelente día! 🩺"
            )
        else:
            lines = [f"🌅 Buenos días, Dr. {doctor.full_name}!\n", f"📋 Sus citas para hoy:\n"]
            for i, appt in enumerate(appointments, 1):
                time_str = appt.appointment_date.strftime("%H:%M")
                lines.append(
                    f"{i}. ⏰ {time_str} — {appt.patient_name or 'Paciente'}\n"
                    f"   Motivo: {appt.reason}\n"
                    f"   📞 {appt.patient_phone}"
                )
            lines.append(f"\n✅ Total: {len(appointments)} cita(s)")
            report = "\n".join(lines)

        await send_doctor_daily_report(doctor.whatsapp_number, report)


def start_scheduler():
    scheduler.add_job(
        send_morning_reports,
        CronTrigger(hour=8, minute=0),   # 8:00 AM daily
        id="morning_reports",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("✅ Scheduler started — morning reports at 08:00 daily")


def stop_scheduler():
    scheduler.shutdown()
