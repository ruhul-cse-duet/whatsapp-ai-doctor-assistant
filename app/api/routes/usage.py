"""
Token Usage Route — SaaS plan token tracking.
"""
from fastapi import APIRouter, Depends
from datetime import date
from app.api.routes.auth import get_current_doctor
from app.db.models import Doctor, TokenUsage
from app.schemas.schemas import TokenUsageResponse
from app.core.config import settings

router = APIRouter(prefix="/usage", tags=["Token Usage"])


@router.get("/today", response_model=TokenUsageResponse)
async def get_today_usage(doctor: Doctor = Depends(get_current_doctor)):
    """Get doctor's token usage for today."""
    today_str = date.today().isoformat()
    usage = await TokenUsage.find_one(
        TokenUsage.doctor_id == doctor.doctor_id,
        TokenUsage.date == today_str,
    )
    limit = (
        settings.PLAN_PRO_DAILY_TOKENS if doctor.plan == "pro"
        else settings.PLAN_BASIC_DAILY_TOKENS
    )
    used = usage.tokens_used if usage else 0
    return TokenUsageResponse(
        doctor_id=doctor.doctor_id,
        date=today_str,
        tokens_used=used,
        tokens_limit=limit,
        tokens_remaining=max(0, limit - used),
        usage_percent=round((used / limit) * 100, 2),
    )


@router.get("/history")
async def get_usage_history(doctor: Doctor = Depends(get_current_doctor)):
    """Get last 30 days of token usage."""
    usages = await TokenUsage.find(
        TokenUsage.doctor_id == doctor.doctor_id
    ).sort("-date").limit(30).to_list()
    return [
        {
            "date": u.date,
            "tokens_used": u.tokens_used,
            "tokens_limit": u.tokens_limit,
            "usage_percent": round((u.tokens_used / u.tokens_limit) * 100, 2),
        }
        for u in usages
    ]
