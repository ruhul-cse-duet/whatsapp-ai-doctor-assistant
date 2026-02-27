"""
conftest.py — Pytest global setup.

Runs BEFORE any test module is collected, so:
  1. Project root is on sys.path (makes `from app.xxx import ...` work)
  2. All required env vars are set (so Settings() never raises ValidationError)
"""
import os
import sys

# ── 1. Add project root to sys.path ──────────────────────────────────────────
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# ── 2. Inject minimal env vars (won't override real .env values) ──────────────
_defaults = {
    "MONGODB_URL":           "mongodb://localhost:27017",
    "MONGODB_DB_NAME":       "whatsapp_doctor_db_test",
    "SECRET_KEY":            "test-secret-key-for-unit-tests-only",
    "AI_PROVIDER":           "local",
    "LOCAL_LLM_BASE_URL":    "http://localhost:1234/v1",
    "LOCAL_LLM_API_KEY":     "lm-studio",
    "LOCAL_LLM_MODEL":       "test-model",
    "OPENAI_API_KEY":        "sk-test",
    "TWILIO_ACCOUNT_SID":    "ACtest",
    "TWILIO_AUTH_TOKEN":     "test-token",
    "TWILIO_WHATSAPP_FROM":  "whatsapp:+14155238886",
    "GOOGLE_CLIENT_ID":      "test.apps.googleusercontent.com",
    "GOOGLE_CLIENT_SECRET":  "test-secret",
    "GOOGLE_REDIRECT_URI":   "http://localhost:8000/api/v1/calendar/oauth-callback",
}
for key, val in _defaults.items():
    os.environ.setdefault(key, val)
