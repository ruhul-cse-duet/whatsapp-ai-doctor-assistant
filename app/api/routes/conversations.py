"""
Conversation Route — view patient conversation histories.
"""
from fastapi import APIRouter, Depends, HTTPException
from app.api.routes.auth import get_current_doctor
from app.db.models import Doctor, Conversation

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.get("/")
async def list_conversations(doctor: Doctor = Depends(get_current_doctor)):
    """List all patient conversations for this doctor."""
    conversations = await Conversation.find(
        Conversation.doctor_id == doctor.doctor_id
    ).sort("-updated_at").to_list()
    return [
        {
            "conversation_id": c.conversation_id,
            "patient_phone": c.patient_phone,
            "patient_name": c.patient_name,
            "message_count": len(c.messages),
            "last_updated": c.updated_at,
        }
        for c in conversations
    ]


@router.get("/{patient_phone}")
async def get_conversation(patient_phone: str, doctor: Doctor = Depends(get_current_doctor)):
    """Get full conversation history with a specific patient."""
    conv = await Conversation.find_one(
        Conversation.doctor_id == doctor.doctor_id,
        Conversation.patient_phone == patient_phone,
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {
        "conversation_id": conv.conversation_id,
        "patient_phone": conv.patient_phone,
        "patient_name": conv.patient_name,
        "messages": conv.messages,
        "created_at": conv.created_at,
        "updated_at": conv.updated_at,
    }


@router.delete("/{patient_phone}")
async def clear_conversation(patient_phone: str, doctor: Doctor = Depends(get_current_doctor)):
    """Clear conversation history with a patient (keeps record, clears messages)."""
    conv = await Conversation.find_one(
        Conversation.doctor_id == doctor.doctor_id,
        Conversation.patient_phone == patient_phone,
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conv.messages = []
    await conv.save()
    return {"message": "Conversation history cleared"}
