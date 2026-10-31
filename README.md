# Invertis University AI Chatbot

Campus AI assistant for Invertis University, Bareilly. Built with a **Next.js** frontend and **FastAPI** backend featuring a **Hybrid RAG + LLM** pipeline with automated database keep-alive scheduling.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14, Tailwind CSS, TypeScript |
| Backend | FastAPI, Python 3.10+, SlowAPI |
| LLM | Groq API (Multi-model fallback: Qwen 3.8 27B, GPT-OSS 20B, GPT-OSS 120B) |
| Auth | Supabase Auth + JWT |
| Database | Supabase (PostgreSQL) / Local JSON fallback |
| Automation | FastAPI Lifespan Background Task, GitHub Actions Cron |
| Knowledge Base | Custom keyword-scoring RAG over `invertis_knowledge.json` |

## Architecture

```
User Query
    │
    ▼
┌──────────────────┐
│   RAG Engine     │ ──→ Fast keyword-scoring on invertis_knowledge.json
│   (Tier 1)       │     Extracts verified facts & contact details
└────────┬─────────┘
         │ Match found
         ▼
┌──────────────────┐
│    Groq LLM      │ ──→ Synthesizes verified facts into natural responses
│   (Enhancer)     │     + Generates dynamic follow-up chips
└────────┬─────────┘
         │ No direct match
         ▼
┌──────────────────┐
│    Groq LLM      │ ──→ Answers general academic and college queries
│   (Tier 2)       │
└────────┬─────────┘
         │ Network / API failure
         ▼
┌──────────────────┐
│ Static Fallback  │ ──→ Safe offline response
│   (Tier 3)       │
└──────────────────┘
```

## Features

- **Hybrid RAG Pipeline:** 3-tier fallback architecture (RAG -> Groq LLM -> Static fallback).
- **Authentication:** Student registration, login, and password reset via Supabase Auth and JWT.
- **Database Keep-Alive Automation:** Daily scheduled database ping (via FastAPI background task, secured endpoint, CLI script, and GitHub Actions) to prevent inactive Supabase projects from pausing.
- **Interactive UI:** Dynamic AI follow-up suggestions, chat history recall, and glassmorphism styling.
- **Responsive Layout:** Optimized for mobile, tablet, and desktop viewports with markdown link wrap protection.

## Project Structure

```
college-chatbot/
├── .github/
│   └── workflows/
│       └── db_keepalive.yml         # Daily GitHub Actions database keep-alive
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── auth.py          # Register / login / password reset endpoints
│   │   │   │   ├── chat.py          # Chat message pipeline endpoint
│   │   │   │   ├── admin.py         # Admin management endpoints
│   │   │   │   └── cron.py          # Scheduled database keep-alive endpoint
│   │   │   └── deps.py              # JWT authentication dependencies
│   │   ├── core/
│   │   │   ├── config.py            # Environment configuration
│   │   │   ├── security.py          # Password hashing & JWT helpers
│   │   │   └── supabase_client.py   # Supabase client singleton
│   │   ├── data/
│   │   │   └── invertis_knowledge.json # University facts and handbook
│   │   ├── services/
│   │   │   ├── chat_orchestrator.py # Pipeline coordination
│   │   │   ├── college_knowledge.py # Keyword RAG retriever
│   │   │   ├── cron_service.py      # Background keep-alive task runner
│   │   │   ├── groq_service.py      # Groq LLM client
│   │   │   └── storage_service.py   # Supabase & local DB abstraction
│   │   └── main.py                  # Application entry point & lifespan manager
│   ├── scripts/
│   │   └── daily_db_ping.py         # Standalone CLI ping script
│   ├── requirements.txt
│   └── supabase_schema.sql
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── (auth)/
│   │   │   ├── chat/
│   │   │   └── reset-password/
│   │   └── components/
│   └── package.json
└── docker-compose.yml
```

## Getting Started

### Backend Setup

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Backend will be running on `http://localhost:8000`.

### Backend Environment Configuration

```env
STORAGE_BACKEND=supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your-supabase-service-key
SUPABASE_ANON_KEY=your-supabase-anon-key
JWT_SECRET=your-secure-jwt-secret
GROQ_API_KEY=your-groq-api-key
GROQ_MODEL=llama-3.3-70b-versatile

# Cron / Keep-Alive settings
CRON_SECRET=optional-secret-key-for-cron-endpoint
ENABLE_INTERNAL_CRON=true
DB_PING_INTERVAL_SECONDS=86400
```

### Daily Database Ping / Keep-Alive

To prevent free-tier databases (such as Supabase) from pausing due to inactivity, four options are supported:

1. **Internal FastAPI Lifespan Task:** Starts automatically when running the backend (`ENABLE_INTERNAL_CRON=true`) and runs every 24 hours.
2. **Dedicated REST Endpoint:** Call `POST /api/v1/cron/db-ping` (pass header `X-Cron-Key: <CRON_SECRET>` if configured) using services like cron-job.org or Render Cron.
3. **Standalone CLI Script:**
   ```bash
   python backend/scripts/daily_db_ping.py
   ```
4. **GitHub Actions Workflow:** Configured in `.github/workflows/db_keepalive.yml` to trigger automatically every day at `00:00 UTC`.

### Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Frontend will be running on `http://localhost:3000`.

### Frontend Environment Configuration

```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

## API Endpoints

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| POST | `/api/v1/auth/register` | Register student account | No |
| POST | `/api/v1/auth/login` | Login and receive JWT access token | No |
| POST | `/api/v1/auth/forgot-password` | Request password reset email | No |
| POST | `/api/v1/auth/reset-password` | Set new password | No |
| POST | `/api/v1/chat/message` | Send message and receive response | Yes (Bearer JWT) |
| GET | `/api/v1/cron/db-ping` | Trigger database keep-alive ping | Header `X-Cron-Key` (if set) |
| POST | `/api/v1/cron/db-ping` | Trigger database keep-alive ping | Header `X-Cron-Key` (if set) |
| GET | `/api/v1/health` | Service health status | No |

## License

This project is maintained for Invertis University student assistance and campus queries.
