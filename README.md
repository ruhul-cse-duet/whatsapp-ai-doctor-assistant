# 🩺 WhatsApp AI Doctor Assistant — SaaS Platform

> A production-ready SaaS platform where doctors connect their personal WhatsApp to an AI assistant that handles patient conversations, schedules appointments, and syncs with Google Calendar — all without the patient knowing they're talking to an AI.

---

## 📋 Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [SaaS Plans](#saas-plans)
- [API Endpoints](#api-endpoints)
- [Patient Conversation Flow](#patient-conversation-flow)
- [AI Service Details](#ai-service-details)
- [Setup & Installation](#setup--installation)
- [Environment Variables](#environment-variables)
- [Running Locally (LM Studio)](#running-locally-lm-studio)
- [Running in Production (OpenAI)](#running-in-production-openai)
- [Google Calendar Integration](#google-calendar-integration)
- [Twilio WhatsApp Integration](#twilio-whatsapp-integration)
- [Docker Deployment](#docker-deployment)
- [Team Responsibilities](#team-responsibilities)

---

## Overview

This platform allows doctors to register on a SaaS website, pick a daily token plan, and instantly get an AI-powered WhatsApp assistant. The AI:

- Responds to patients in **Spanish and English** (auto-detects language)
- **Never reveals it is an AI** — acts as a human assistant named "Asistente"
- Detects appointment requests and **automatically schedules them**
- Adds appointments to the **doctor's Google Calendar**
- Sends the doctor a **morning WhatsApp report** with the day's schedule
- Tracks **daily token usage** per doctor for SaaS billing

---

## System Architecture

```
┌──────────────────────────────────────────────────────────┐
│                   SAAS DOCTOR WEBSITE                    │
│   (UI/UX + Frontend Team)                                │
│   Doctor registers → picks plan → connects WhatsApp      │
└─────────────────────┬────────────────────────────────────┘
                      │ REST API (JWT Auth)
┌─────────────────────▼────────────────────────────────────┐
│              FASTAPI BACKEND  (AI Developer)             │
│                                                          │
│  /api/v1/auth/*           → Doctor Auth (JWT)            │
│  /api/v1/whatsapp/webhook → Twilio → AI → Reply          │
│  /api/v1/calendar/*       → Google Calendar OAuth        │
│  /api/v1/conversations/*  → Patient Chat History         │
│  /api/v1/usage/*          → Token SaaS Tracking          │
│                                                          │
│  APScheduler → 8:00 AM daily morning report              │
└──────┬───────────────┬──────────────────┬────────────────┘
       │               │                  │
  ┌────▼────┐   ┌──────▼──────┐   ┌───────▼──────┐
  │ MongoDB │   │ LM Studio   │   │   Twilio     │
  │  Atlas  │   │  (local) OR │   │  WhatsApp    │
  │ (cloud) │   │  OpenAI     │   │    API       │
  └─────────┘   │  (prod)     │   └──────────────┘
                └─────────────┘
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| API Framework | FastAPI (Python) |
| Database | MongoDB Atlas + Beanie ODM |
| AI (Local Testing) | LM Studio (OpenAI-compatible API) |
| AI (Production) | OpenAI GPT-4o |
| WhatsApp | Twilio WhatsApp API |
| Calendar | Google Calendar API (OAuth2) |
| Auth | JWT (python-jose + bcrypt) |
| Scheduler | APScheduler (AsyncIO) |
| Container | Docker |
| Language | Python 3.12+ |

---

## Project Structure

```
whatsapp-ai-doctor-assistant/
│
├── main.py                        # FastAPI app entry point
├── requirements.txt               # All Python dependencies
├── .env                           # Local environment variables (git-ignored)
├── .env.example                   # Template for .env
├── Dockerfile                     # Docker container config
│
├── app/
│   ├── core/
│   │   ├── config.py              # Pydantic settings (reads .env)
│   │   └── security.py            # JWT creation/verification + bcrypt
│   │
│   ├── db/
│   │   ├── database.py            # MongoDB init via Beanie
│   │   └── models.py              # Doctor, Conversation, Appointment, TokenUsage
│   │
│   ├── schemas/
│   │   └── schemas.py             # Pydantic request/response models
│   │
│   ├── api/
│   │   ├── router.py              # Main API router
│   │   └── routes/
│   │       ├── auth.py            # Register, Login, Profile CRUD
│   │       ├── whatsapp.py        # Twilio webhook → AI → reply
│   │       ├── calendar.py        # Google OAuth + appointment management
│   │       ├── conversations.py   # View/clear patient conversations
│   │       └── usage.py           # Token tracking dashboard
│   │
│   └── services/
│       ├── ai_service.py          # LLM calls, token tracking, appointment extraction
│       ├── whatsapp_service.py    # Twilio send message
│       ├── calendar_service.py    # Google Calendar event creation
│       └── scheduler_service.py  # APScheduler morning report cron
│
└── tests/
    └── test_ai_service.py         # AI service unit tests
```

---

## SaaS Plans

| Plan | Daily Token Limit | Target |
|------|-----------------|--------|
| **Basic** | 1,000,000 tokens/day | Small clinics |
| **Pro** | 2,000,000 tokens/day | High-volume doctors |

When a doctor's daily token limit is reached, the AI replies with a polite "not available" message until the next day.

---

## API Endpoints

### 🔐 Authentication
```
POST   /api/v1/auth/register     Create doctor account (picks plan: basic/pro)
POST   /api/v1/auth/login        Login → returns JWT token
GET    /api/v1/auth/me           Get doctor profile
PATCH  /api/v1/auth/me           Update AI settings (persona name, language, etc.)
```

### 📱 WhatsApp
```
POST   /api/v1/whatsapp/webhook  Twilio webhook — receives patient messages (not called by frontend)
```

### 📅 Calendar
```
GET    /api/v1/calendar/connect                    Get Google OAuth URL
GET    /api/v1/calendar/oauth-callback             Google redirects here after auth
GET    /api/v1/calendar/status                     Check if calendar is connected
GET    /api/v1/calendar/appointments               List appointments (optional: ?date=YYYY-MM-DD)
POST   /api/v1/calendar/appointments/manual        Create appointment manually
PATCH  /api/v1/calendar/appointments/{id}/cancel   Cancel appointment
```

### 💬 Conversations
```
GET    /api/v1/conversations/           List all patient conversations
GET    /api/v1/conversations/{phone}    Get full chat history with a patient
DELETE /api/v1/conversations/{phone}    Clear conversation history
```

### 📊 Token Usage
```
GET    /api/v1/usage/today      Today's token usage (for plan dashboard)
GET    /api/v1/usage/history    Last 30 days usage chart data
```

### ❤️ Health
```
GET    /           Service info
GET    /health     Health check
GET    /docs       Swagger UI (interactive API docs)
GET    /redoc      ReDoc API docs
```

---

## Patient Conversation Flow

```
1. Patient sends WhatsApp message
         ↓
2. Twilio receives → POST /api/v1/whatsapp/webhook
         ↓
3. Find Doctor by WhatsApp number (MongoDB lookup)
         ↓
4. Check Token limit (Basic 1M / Pro 2M per day)
         ↓
5. Load conversation history (last 20 messages for context)
         ↓
6. Build bilingual System Prompt:
     - "You are [Asistente], human assistant for Dr. X"
     - NEVER reveal you are an AI
     - Reply in patient's language (ES/EN auto-detect)
     - Extract appointment intent as hidden JSON
         ↓
7. Call LM Studio (local) or OpenAI GPT-4o (production)
         ↓
8. Parse AI response:
     - Extract hidden <APPOINTMENT_DATA> JSON block
     - Clean reply (remove the JSON block from patient message)
         ↓
9. If appointment confirmed:
     → Save Appointment to MongoDB
     → Create Google Calendar event (if doctor connected)
         ↓
10. Save conversation to MongoDB
11. Record token usage
12. Send clean reply to patient via Twilio WhatsApp
```

---

## AI Service Details

### Bilingual System Prompt
The AI assistant is given this persona:
- **Name:** configurable per doctor (default: "Asistente")
- **Behavior:** Professional, empathetic human assistant for the doctor
- **Language:** Auto-detects Spanish/English from patient's message
- **Restrictions:** Cannot diagnose or prescribe; always defers to doctor

### Appointment Extraction (Hidden JSON Trick)
When the AI detects appointment intent, it appends a hidden block to its response:

```
<APPOINTMENT_DATA>
{
  "wants_appointment": true,
  "patient_name": "Juan García",
  "preferred_datetime": "2025-03-15T10:00:00",
  "reason": "Dolor de cabeza",
  "confirmed": true
}
</APPOINTMENT_DATA>
```

This block is **stripped before sending to the patient**. The backend parses it to create the appointment automatically.

### Dual AI Provider Mode
```python
# .env setting controls which provider is used:
AI_PROVIDER=local    # → LM Studio at http://localhost:1234/v1
AI_PROVIDER=openai   # → OpenAI API with GPT-4o
```

---

## Setup & Installation

### Prerequisites
- Python 3.12+
- MongoDB Atlas account (free tier works)
- LM Studio (for local testing)
- Twilio account (for WhatsApp)
- Google Cloud Console project (for Calendar)

### 1. Clone & Install
```bash
cd "whatsapp ai doctor assistant"
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/Mac
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
copy .env.example .env        # Windows
# cp .env.example .env        # Linux/Mac
```
Then edit `.env` with your credentials (see [Environment Variables](#environment-variables)).

### 3. Run the Server
```bash
uvicorn main:app --reload --port 8000
```

### 4. Open API Docs
```
http://localhost:8000/docs
```

---

## Environment Variables

```env
# ── APP ──────────────────────────────────────
APP_NAME="WhatsApp AI Doctor Assistant"
SECRET_KEY="your-super-secret-key-min-32-chars"
DEBUG=True

# ── MONGODB ──────────────────────────────────
MONGODB_URL="mongodb+srv://user:password@cluster.mongodb.net/"
MONGODB_DB_NAME="whatsapp_doctor_db"

# ── AI PROVIDER ──────────────────────────────
AI_PROVIDER="local"              # "local" or "openai"
OPENAI_API_KEY="sk-..."          # Required if AI_PROVIDER=openai
OPENAI_MODEL="gpt-4o"
LOCAL_LLM_BASE_URL="http://localhost:1234/v1"
LOCAL_LLM_API_KEY="lm-studio"
LOCAL_LLM_MODEL="local-model"    # Must match model name in LM Studio

# ── TWILIO WHATSAPP ───────────────────────────
TWILIO_ACCOUNT_SID="ACxxxxxxxxxxxxxxxx"
TWILIO_AUTH_TOKEN="xxxxxxxxxxxxxxxx"
TWILIO_WHATSAPP_FROM="whatsapp:+14155238886"

# ── GOOGLE CALENDAR ───────────────────────────
GOOGLE_CLIENT_ID="xxxx.apps.googleusercontent.com"
GOOGLE_CLIENT_SECRET="GOCSPX-xxxxxxxx"
GOOGLE_REDIRECT_URI="http://localhost:8000/api/v1/calendar/oauth-callback"

# ── SAAS PLANS ────────────────────────────────
PLAN_BASIC_DAILY_TOKENS=1000000
PLAN_PRO_DAILY_TOKENS=2000000
```

---

## Running Locally (LM Studio)

1. **Download LM Studio** from [lmstudio.ai](https://lmstudio.ai)
2. Download a Spanish-capable model (recommended: `Llama-3-8B-Instruct` or `Mistral-7B-Instruct`)
3. Go to **Local Server** tab → click **Start Server** (default port: 1234)
4. Set in `.env`:
   ```env
   AI_PROVIDER=local
   LOCAL_LLM_BASE_URL=http://localhost:1234/v1
   LOCAL_LLM_MODEL=<model name shown in LM Studio>
   ```
5. Run: `uvicorn main:app --reload`
6. Test: `python test_local.py`

---

## Running in Production (OpenAI)

1. Get an OpenAI API key from [platform.openai.com](https://platform.openai.com)
2. Set in `.env`:
   ```env
   AI_PROVIDER=openai
   OPENAI_API_KEY=sk-your-real-key-here
   OPENAI_MODEL=gpt-4o
   ```
3. No other changes needed — same codebase runs both modes.

---

## Google Calendar Integration

### Setup in Google Cloud Console
1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project
3. Enable **Google Calendar API**
4. Create **OAuth 2.0 credentials** (Web application)
5. Add redirect URI: `https://your-domain.com/api/v1/calendar/oauth-callback`
6. Copy `Client ID` and `Client Secret` to `.env`

### Doctor Connects Calendar
1. Doctor calls `GET /api/v1/calendar/connect` → gets OAuth URL
2. Frontend redirects doctor to that URL
3. Doctor approves access in Google
4. Google redirects to `/api/v1/calendar/oauth-callback`
5. Token saved to doctor's MongoDB document
6. All future appointments auto-created in their Google Calendar ✅

---

## Twilio WhatsApp Integration

### Setup
1. Create account at [twilio.com](https://twilio.com)
2. Go to **Messaging → Try it out → Send a WhatsApp message**
3. Note your Sandbox number (e.g., `+14155238886`)
4. Set Webhook URL in Twilio Console:
   ```
   https://your-domain.com/api/v1/whatsapp/webhook
   ```
5. For production: apply for **WhatsApp Business API** (takes review time)

### How Doctor's Number Maps to Twilio
Each doctor registers with their `whatsapp_number` (e.g., `+34612345678`). When a patient messages the **Twilio number**, the webhook receives the doctor's number in the `To` field — this is how we look up which doctor the message belongs to.

> **Note:** In production with multiple doctors, each doctor needs their own Twilio WhatsApp number, or you use a shared Twilio number with routing logic based on the patient's stored doctor association.

---

## Docker Deployment

```bash
# Build image
docker build -t whatsapp-ai-doctor .

# Run with env file
docker run -p 8000:8000 --env-file .env whatsapp-ai-doctor

# Or deploy to Render / Railway / AWS ECS
# Just set all environment variables in the platform's dashboard
```

For **Render** or **Railway** deployment:
1. Connect GitHub repo
2. Set all `.env` variables in the platform dashboard
3. Set start command: `uvicorn main:app --host 0.0.0.0 --port 8000`
4. Update Twilio webhook URL and Google OAuth redirect URI to your live domain

---

## Team Responsibilities

| Team | Responsibilities |
|------|----------------|
| **UI/UX** | Doctor dashboard design, registration flow, appointment view, usage charts |
| **Frontend** | React/Next.js website, call auth API, show calendar, token usage widget |
| **Backend** | Integrate this FastAPI service, handle CORS, manage deployments |
| **AI Developer** | This FastAPI project — all AI logic, WhatsApp webhook, Calendar integration |

### API Contract for Frontend/Backend Team
- **Base URL (dev):** `http://localhost:8000/api/v1`
- **Base URL (prod):** `https://your-domain.com/api/v1`
- **Auth:** `Authorization: Bearer <JWT token>` header on all protected routes
- **Interactive Docs:** `/docs` (Swagger UI) — use this to test all endpoints
- **Content-Type:** `application/json` for all requests

---

## Morning Report Sample

Every day at **8:00 AM**, each active doctor receives a WhatsApp message like this:

```
🌅 Buenos días, Dr. García!

📋 Sus citas para hoy:

1. ⏰ 09:00 — Juan Martínez
   Motivo: Dolor de espalda
   📞 +34612345678

2. ⏰ 11:30 — María López
   Motivo: Revisión general
   📞 +34698765432

3. ⏰ 16:00 — Carlos Ruiz
   Motivo: Consulta de seguimiento
   📞 +34611223344

✅ Total: 3 cita(s)
```

---

## MongoDB Collections

| Collection | Description |
|------------|-------------|
| `doctors` | Doctor accounts, AI settings, Google Calendar tokens |
| `conversations` | Full chat history per patient-doctor pair |
| `appointments` | All scheduled appointments with Google Calendar event IDs |
| `token_usage` | Daily token consumption per doctor for SaaS billing |

---

*Built with ❤️ for Spanish-speaking medical professionals.*
