"""
Auth Routes — Doctor registration and login.
"""
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from app.schemas.schemas import DoctorRegister, DoctorLogin, TokenResponse, DoctorProfile, DoctorUpdate
from app.db.models import Doctor
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_doctor(token: str = Depends(oauth2_scheme)) -> Doctor:
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    doctor = await Doctor.find_one(Doctor.doctor_id == payload.get("sub"))
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    if not doctor.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")
    return doctor


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(data: DoctorRegister):
    """Register a new doctor account on the SaaS platform."""
    existing = await Doctor.find_one(Doctor.email == data.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    doctor = Doctor(
        full_name=data.full_name,
        email=data.email,
        hashed_password=hash_password(data.password),
        specialty=data.specialty,
        phone_number=data.phone_number,
        whatsapp_number=data.whatsapp_number,
        plan=data.plan,
        preferred_language=data.preferred_language,
        ai_persona_name=data.ai_persona_name,
    )
    await doctor.insert()

    token = create_access_token({"sub": doctor.doctor_id})
    return TokenResponse(
        access_token=token,
        doctor_id=doctor.doctor_id,
        plan=doctor.plan,
    )


@router.post("/login", response_model=TokenResponse)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Doctor login — returns JWT access token."""
    doctor = await Doctor.find_one(Doctor.email == form_data.username)
    if not doctor or not verify_password(form_data.password, doctor.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": doctor.doctor_id})
    return TokenResponse(
        access_token=token,
        doctor_id=doctor.doctor_id,
        plan=doctor.plan,
    )


@router.get("/me", response_model=DoctorProfile)
async def get_profile(doctor: Doctor = Depends(get_current_doctor)):
    """Get current doctor profile."""
    return DoctorProfile(
        doctor_id=doctor.doctor_id,
        full_name=doctor.full_name,
        email=str(doctor.email),
        specialty=doctor.specialty,
        phone_number=doctor.phone_number,
        whatsapp_number=doctor.whatsapp_number,
        plan=doctor.plan,
        ai_enabled=doctor.ai_enabled,
        ai_persona_name=doctor.ai_persona_name,
        preferred_language=doctor.preferred_language,
        morning_report_time=doctor.morning_report_time,
        created_at=doctor.created_at,
    )


@router.patch("/me", response_model=DoctorProfile)
async def update_profile(data: DoctorUpdate, doctor: Doctor = Depends(get_current_doctor)):
    """Update doctor's AI assistant settings."""
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(doctor, field, value)
    from datetime import datetime
    doctor.updated_at = datetime.utcnow()
    await doctor.save()
    return await get_profile(doctor)
