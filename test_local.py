"""
Quick local test — simulates a patient WhatsApp conversation via AI service.
Run: python test_local.py   OR   pytest test_local.py

Requirements:
  - LM Studio running locally on port 1234
  - .env file with AI_PROVIDER=local
  - MongoDB NOT required (DB calls are mocked)
"""
import asyncio
import os
import sys
from unittest.mock import MagicMock, AsyncMock, patch
from datetime import datetime

# Force UTF-8 on Windows without replacing sys.stdout (which breaks pytest capture)
if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass  # reconfigure not available — safe to ignore

# Ensure project root is on path (needed when running via pytest)
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Load .env before importing app modules
from dotenv import load_dotenv
load_dotenv()

# Inject defaults for any missing env vars so Settings() doesn't crash
os.environ.setdefault("MONGODB_URL", "mongodb://localhost:27017")
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("AI_PROVIDER", "local")
os.environ.setdefault("LOCAL_LLM_BASE_URL", "http://localhost:1234/v1")
os.environ.setdefault("LOCAL_LLM_API_KEY", "lm-studio")
os.environ.setdefault("LOCAL_LLM_MODEL", "local-model")


async def run_conversation():
    """
    Simulate a multi-turn patient conversation through the AI service.
    MongoDB calls (check_token_limit, record_token_usage) are patched so
    no real database is needed during local testing.
    """

    # Build a mock Doctor (matches Doctor model fields)
    doctor = MagicMock()
    doctor.doctor_id          = "test-doctor-001"
    doctor.full_name          = "Garcia Lopez"
    doctor.specialty          = "Medicina General"
    doctor.plan               = "basic"
    doctor.preferred_language = "es"
    doctor.ai_persona_name    = "Sofia"

    # Build a mock Conversation (messages list grows each turn)
    conversation = MagicMock()
    conversation.messages = []

    patient_messages = [
        "Hola, me gustaria saber si el doctor esta disponible esta semana",
        "Si, necesito una cita. Soy Juan Perez y me duele el estomago desde hace 3 dias",
        "Puedo ir el miercoles a las 11 de la manana?",
        "Perfecto, confirmo la cita para el miercoles. Gracias",
    ]

    print("")
    print("=" * 62)
    print("[TEST] LOCAL AI TEST -- WhatsApp Doctor Assistant")
    print("  AI Provider : " + os.getenv("AI_PROVIDER", "local").upper())
    print("  LLM Endpoint: " + os.getenv("LOCAL_LLM_BASE_URL", "http://localhost:1234/v1"))
    print("  Doctor      : Dr. " + doctor.full_name + " (" + doctor.specialty + ")")
    print("  AI Persona  : " + doctor.ai_persona_name)
    print("=" * 62)

    from app.services.ai_service import get_ai_reply

    # Patch DB functions so no real MongoDB connection is needed
    with patch("app.services.ai_service.check_token_limit",  new=AsyncMock(return_value=True)), \
         patch("app.services.ai_service.record_token_usage", new=AsyncMock(return_value=None)):

        for i, msg in enumerate(patient_messages, 1):
            print("")
            print("[Patient " + str(i) + "]: " + msg)
            reply = ""
            try:
                reply, appt_data = await get_ai_reply(doctor, conversation, msg)
                print("[AI - " + doctor.ai_persona_name + "]: " + reply)
                if appt_data:
                    print("[APPOINTMENT DETECTED]:")
                    for k, v in appt_data.items():
                        print("   " + str(k) + ": " + str(v))
            except ConnectionRefusedError:
                print("[ERROR] Cannot connect to LM Studio.")
                print("   --> Start LM Studio and load a model on port 1234.")
            except Exception as e:
                print("[ERROR] " + type(e).__name__ + ": " + str(e))
                print("   --> Check LM Studio is running with a model loaded.")
            print("-" * 62)

            # Simulate saving turn to conversation history
            conversation.messages.extend([
                {
                    "role": "user",
                    "content": msg,
                    "timestamp": datetime.utcnow().isoformat()
                },
                {
                    "role": "assistant",
                    "content": reply,
                    "timestamp": datetime.utcnow().isoformat()
                },
            ])

    print("")
    print("[DONE] Test complete.")
    print("")


async def test_ai_service_locally():
    """Pytest entry point -- same as running the script directly."""
    await run_conversation()


if __name__ == "__main__":
    asyncio.run(run_conversation())
