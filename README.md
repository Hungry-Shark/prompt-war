# ⚡ SlotWise — AI-Powered Smart Resource Allocator

> **Vertical:** Smart Resource Allocation  
> **Hackathon:** Google Cloud Hackathon 2024

SlotWise is an intelligent booking engine that uses AI agents to find, negotiate, and confirm appointments at salons, clinics, restaurants, and more — all through **WhatsApp**. No apps. No calls. No waiting.

---

## 🎯 Problem Statement

Service providers (salons, clinics, restaurants) have **empty slots going to waste**. Users waste time calling to book. No intelligent middle layer exists to connect supply with demand in real-time.

## 💡 Solution

A two-way AI agent system that:
1. **Receives** user booking requests via WhatsApp
2. **Understands** intent using Gemini 1.5 Flash
3. **Searches** nearby providers using Google Maps
4. **Negotiates** the best price and time slot
5. **Confirms** the booking and sends a Google Calendar invite

All fully automated. Users just text what they need.

---

## 🏗 Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   WhatsApp   │────▶│   Django Server   │────▶│  Celery Worker   │
│   (User)     │◀────│   (Webhook)       │     │  (Background)    │
└─────────────┘     └──────────────────┘     └────────┬────────┘
                                                       │
                              ┌─────────────────────────┼─────────────────────────┐
                              │                         │                         │
                    ┌─────────▼──────────┐   ┌─────────▼──────────┐   ┌─────────▼──────────┐
                    │  User Liaison Agent │   │  Negotiator Agent  │   │    Clerk Agent      │
                    │  (Gemini 1.5 Flash) │   │  (Gemini 1.5 Flash)│   │  (Gemini 1.5 Flash) │
                    │                    │   │                    │   │                    │
                    │  Extracts intent:  │   │  Evaluates offers: │   │  Generates:        │
                    │  • Service type    │   │  • ACCEPT          │   │  • Confirmation msg│
                    │  • Time preference │   │  • REJECT          │   │  • Calendar link   │
                    │  • Location        │   │  • COUNTER         │   │                    │
                    │  • Budget          │   │                    │   │                    │
                    └────────────────────┘   └────────────────────┘   └────────────────────┘
                              │                         │
                    ┌─────────▼──────────┐   ┌─────────▼──────────┐
                    │  Google Maps API   │   │  Cloud Firestore   │
                    │  (Provider Search) │   │  (Database)        │
                    └────────────────────┘   └────────────────────┘
```

### Flow Diagram

```
User sends WhatsApp message
        │
        ▼
Django Webhook receives it
        │
        ▼
Returns 200 OK to Meta (< 5 seconds)
        │
        ▼
Fires Celery background task
        │
        ▼
  ┌─── AGENT PIPELINE ───┐
  │                       │
  │  1. User Liaison      │──▶ Extracts intent as JSON
  │     (Gemini)          │    {service, time, location, budget}
  │                       │
  │  2. Searcher          │──▶ Google Maps Places API
  │                       │    Filters by rating + proximity
  │                       │
  │  3. Negotiator        │──▶ ACCEPT / REJECT / COUNTER
  │     (Gemini)          │    Never exceeds user budget
  │                       │
  │  4. Clerk             │──▶ Confirmation message
  │     (Gemini)          │    + Google Calendar link
  └───────────────────────┘
        │
        ▼
WhatsApp reply sent to user ✅
```

---

## 🔧 Google Services Used

| # | Service | Purpose |
|---|---------|---------|
| 1 | **Gemini 1.5 Flash** | Core AI brain — intent extraction, negotiation, confirmation |
| 2 | **Cloud Firestore** | Real-time NoSQL database for users, bookings, providers, conversations |
| 3 | **Firebase Auth** | Phone number OTP authentication via WhatsApp on landing page |
| 4 | **Google Maps Places API** | Provider discovery — text search, geocoding, place details |
| 5 | **Google Calendar API** | One-click calendar invite link generation for booking confirmations |
| 6 | **Google Cloud Run** | Serverless container deployment with auto-scaling |
| 7 | **Google Agent SDK** | ReAct pattern orchestration for multi-agent coordination |

---

## 📂 Project Structure

```
slotwise/
├── slotwise/                  # Django project config
│   ├── settings.py            # All service configurations
│   ├── urls.py                # URL routing
│   ├── celery.py              # Celery app config
│   └── wsgi.py / asgi.py      # Server entry points
│
├── core/                      # Core business logic
│   ├── firestore_client.py    # Singleton Firestore client (CRUD)
│   ├── tasks.py               # Celery async tasks
│   ├── whatsapp_sender.py     # WhatsApp Business API sender
│   ├── maps_search.py         # Google Maps Places integration
│   ├── provider_manager.py    # Mock providers + slot management
│   ├── calendar_utils.py      # Google Calendar link generation
│   ├── utils.py               # Shared utilities
│   └── middleware.py           # Request logging
│
├── agents/                    # AI Agent system
│   ├── prompts.py             # All agent system prompts
│   ├── user_liaison.py        # Intent extraction agent
│   ├── negotiator.py          # Offer evaluation agent
│   ├── clerk.py               # Confirmation generation agent
│   └── orchestrator.py        # Multi-agent coordinator
│
├── whatsapp/                  # WhatsApp webhook
│   ├── views.py               # GET verify + POST handler
│   ├── message_parser.py      # Meta payload parser
│   └── urls.py                # Webhook routing
│
├── api/                       # REST API
│   ├── views.py               # Health, providers, bookings, auth
│   └── urls.py                # API routing
│
├── templates/
│   └── landing.html           # Landing page with phone OTP login
│
├── static/css/
│   └── style.css              # Premium dark theme design system
│
├── Dockerfile                 # Cloud Run production image
├── docker-compose.yml         # Local dev (Django + Redis + Celery)
├── cloudbuild.yaml            # Google Cloud Build auto-deploy
├── requirements.txt           # Python dependencies
└── .env.example               # Environment variable template
```

---

## 🚀 How It Works

### For Users (WhatsApp):
1. **Text your need**: *"I need a haircut tomorrow at 5pm near MG Road, budget ₹500"*
2. **AI understands**: Gemini extracts service, time, location, budget
3. **Finds options**: Google Maps discovers nearby salons with good ratings
4. **Negotiates**: AI agent evaluates offers against your constraints
5. **Confirmed**: You receive a WhatsApp message with booking details + calendar link

### For Providers:
- Register via REST API at `/api/providers/register/`
- Optionally expose an AI agent endpoint for automated negotiation
- Bookings confirmed automatically based on slot availability

---

## ⚙️ Setup Instructions

### Prerequisites
- Python 3.11+
- Docker & Docker Compose (for local Redis)
- Firebase project with Firestore and Phone Auth enabled
- Google Cloud project with Maps Places API enabled
- Gemini API key
- WhatsApp Business API access (Meta Developer account)

### 1. Clone & Setup
```bash
git clone https://github.com/YOUR_USERNAME/slotwise.git
cd slotwise
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with your API keys and credentials
```

### 3. Firebase Setup
```bash
# Download your Firebase service account key JSON
# Set GOOGLE_APPLICATION_CREDENTIALS in .env to the file path
# Enable Firestore and Phone Auth in Firebase Console
```

### 4. Run Locally
```bash
# Option A: With Docker (recommended)
docker-compose up

# Option B: Manual
# Terminal 1: Start Redis
docker run -p 6379:6379 redis:7-alpine

# Terminal 2: Start Django
python manage.py migrate
python manage.py runserver

# Terminal 3: Start Celery worker
celery -A slotwise worker --loglevel=info
```

### 5. Seed Mock Data
```bash
python manage.py shell -c "from core.tasks import seed_mock_providers; seed_mock_providers()"
```

### 6. Test WhatsApp Webhook
```bash
# Verify endpoint (Meta will call this)
curl "http://localhost:8000/webhook/whatsapp/?hub.mode=subscribe&hub.verify_token=slotwise-verify-2024&hub.challenge=test123"

# Should return: test123
```

---

## 🔑 Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DJANGO_SECRET_KEY` | Django secret key | Yes |
| `GEMINI_API_KEY` | Google Gemini API key | Yes |
| `GOOGLE_MAPS_API_KEY` | Google Maps Places API key | Yes |
| `FIREBASE_PROJECT_ID` | Firebase project ID | Yes |
| `FIREBASE_API_KEY` | Firebase web API key (for Auth) | Yes |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to service account JSON | Yes |
| `WHATSAPP_ACCESS_TOKEN` | Meta WhatsApp Business API token | For production |
| `WHATSAPP_VERIFY_TOKEN` | Custom webhook verify token | For production |
| `WHATSAPP_PHONE_NUMBER_ID` | WhatsApp Business phone ID | For production |
| `CELERY_BROKER_URL` | Redis URL for Celery | Default: localhost:6379 |

---

## 🧪 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Landing page with phone auth |
| `GET` | `/api/health/` | Health check |
| `POST` | `/api/auth/verify-token/` | Verify Firebase ID token |
| `POST` | `/api/providers/register/` | Register a service provider |
| `GET` | `/api/bookings/<phone>/` | Get user's bookings |
| `GET` | `/webhook/whatsapp/` | Meta webhook verification |
| `POST` | `/webhook/whatsapp/` | Incoming WhatsApp messages |

---

## 🗄 Firestore Schema

```
/users/{phone_number}
    ├── name, phone, uuid
    ├── trial_start, credits_remaining
    └── whatsapp_thread_id, created_at

/conversations/{phone_number}
    ├── messages[] (role, content, timestamp)
    ├── last_intent (JSON)
    └── thread_id, updated_at

/providers/{provider_id}
    ├── name, category, phone
    ├── location {lat, lng}, address
    ├── rating, google_place_id
    ├── is_ai_enabled, agent_endpoint
    └── slots[], services[]

/bookings/{booking_id}
    ├── user_phone, provider_id, provider_name
    ├── service, requested_time, confirmed_time
    ├── price_offered, price_confirmed
    └── status (pending/confirmed/failed), timestamps
```

---

## 🤔 Assumptions Made

1. **WhatsApp Business API** is pre-configured with a verified Meta Business account
2. **Firebase Phone Auth** is enabled in the Firebase Console
3. **Google Maps Places API** is enabled in the GCP project
4. **Providers** are either seeded as mock data or registered via the API
5. **Negotiation** uses a simplified accept/counter/reject model — production would include multi-round negotiation
6. **Slots** are mocked for demo — production would integrate with provider calendar systems
7. **India-focused** — phone numbers default to +91 country code

---

## 🔮 Future Scope

- **Multi-round negotiation** with real provider AI endpoints
- **Voice message support** — transcribe WhatsApp voice notes with Gemini
- **Provider dashboard** — web portal for providers to manage slots
- **Payment integration** — UPI/Google Pay for instant booking payments
- **Multi-language support** — Hindi, Tamil, Telugu via Gemini translation
- **Recurring bookings** — AI learns user preferences for repeat appointments
- **Rating system** — post-booking feedback loop to improve provider ranking
- **Google Business Messages** — expand beyond WhatsApp to Google Maps chat

---

## 📜 License

Built for Google Cloud Hackathon 2024. MIT License.

---

<p align="center">
  <strong>⚡ SlotWise — Book Anything. Just Text Us.</strong><br>
  <em>Powered by Gemini AI + Google Cloud</em>
</p>
