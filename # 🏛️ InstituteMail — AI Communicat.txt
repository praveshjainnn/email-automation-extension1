# 🏛️ InstituteMail — AI Communication Mediation System

> **An AI-powered institutional email governance platform** that analyzes, classifies, validates, and routes internal communications between higher and lower authorities — with a human mediator always in control.

---

## 📌 Table of Contents

1. [What This Project Does](#-what-this-project-does)
2. [Live Demo Flow](#-live-demo-flow)
3. [System Architecture](#-system-architecture)
4. [Tech Stack](#-tech-stack)
5. [Project Structure](#-project-structure)
6. [Database Schema](#-database-schema)
7. [Features](#-features)
8. [How to Run the Project](#-how-to-run-the-project)
9. [Environment Configuration](#-environment-configuration)
10. [Default Accounts](#-default-test-accounts)
11. [API Reference](#-api-reference)
12. [Demo Emails to Test](#-demo-emails-to-test)
13. [What More Can Be Added](#-what-more-can-be-added)

---

## 🎯 What This Project Does

InstituteMail is a **three-part full-stack system** designed for educational institutions to govern how emails flow between different authority levels (Students → Faculty → HOD → Dean → Registrar).

### The Problem It Solves
In large institutions, important emails often:
- Go to the wrong person or skip required approvers
- Miss crucial CC recipients (e.g., skipping the Dean when emailing the Registrar)
- Get lost without any audit trail
- Have no way to detect urgency or extract action items automatically

### How InstituteMail Fixes This
1. **Chrome Extension** sits inside Gmail and reads every email you open
2. **Gemini AI** analyzes it — detects intent, urgency, deadlines, action items
3. **Routing Engine** suggests who the email should go to based on institutional hierarchy
4. **Mediator** reviews the AI's suggestions and approves/rejects routing
5. **Gmail API** forwards the email to the correct authority
6. **Audit Trail** records every single action immutably

---

## 🎬 Live Demo Flow

```
You open an email in Gmail
        ↓
Extension reads the email content
        ↓
Sends to FastAPI backend → Gemini AI analyzes it
        ↓
AI returns: Intent + Priority + Summary + Routing Suggestions + CC Score
        ↓
Extension shows AI panel on the right side of Gmail
        ↓
Mediator logs into Web Dashboard → Reviews pending emails
        ↓
Mediator clicks "Approve & Forward" → Email forwarded via Gmail API
        ↓
Audit log entry created → Timestamp, Actor, Action stored
```

---

## 📐 System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    USER'S BROWSER                        │
│                                                          │
│   Gmail (mail.google.com)                                │
│       ↕ Chrome Extension (Manifest V3)                   │
│           content.js  →  reads email DOM                 │
│           popup.js    →  shows dashboard/stats           │
│           background.js → service worker, API calls      │
│                                                          │
│   Mediator Dashboard (dashboard/index.html)              │
│       → Standalone HTML/CSS/JS Web App                   │
│       → Login, review emails, approve/reject routing     │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP REST (JSON)
                     ↓
┌─────────────────────────────────────────────────────────┐
│              FastAPI BACKEND (Python)                    │
│              Running on localhost:8000                   │
│                                                          │
│  ┌─── Routers ───────────────────────────────────────┐  │
│  │  /auth      → JWT login, Google OAuth             │  │
│  │  /emails    → analyze, approve, forward           │  │
│  │  /dashboard → stats, charts, activity             │  │
│  │  /hierarchy → users, routing rules                │  │
│  │  /audit     → immutable audit logs                │  │
│  └───────────────────────────────────────────────────┘  │
│                                                          │
│  ┌─── Services ──────────────────────────────────────┐  │
│  │  ai_service.py         → Gemini 1.5 Flash API     │  │
│  │  routing_engine.py     → Rule-based routing       │  │
│  │  validation_service.py → CC completeness check    │  │
│  │  gmail_service.py      → Gmail API integration    │  │
│  └───────────────────────────────────────────────────┘  │
└───────────┬─────────────────────┬───────────────────────┘
            │                     │
            ↓                     ↓
   ┌──────────────┐     ┌──────────────────────┐
   │ SQLite / DB  │     │   Google APIs         │
   │ (SQLAlchemy) │     │   - Gemini AI         │
   │              │     │   - Gmail API         │
   │ 5 Tables:    │     │   - OAuth 2.0         │
   │ users        │     └──────────────────────┘
   │ email_logs   │
   │ audit_logs   │
   │ routing_rules│
   │ hierarchy    │
   └──────────────┘
```

---

## 🛠️ Tech Stack

### Backend
| Technology | Version | Purpose |
|---|---|---|
| **Python** | 3.10+ | Core language |
| **FastAPI** | 0.104.1 | REST API framework |
| **Uvicorn** | 0.24.0 | ASGI server |
| **SQLAlchemy** | 2.0.23 | ORM (Object Relational Mapper) |
| **Alembic** | 1.12.1 | Database migrations |
| **Pydantic v2** | 2.5.2 | Data validation & serialization |
| **pydantic-settings** | 2.1.0 | `.env` config management |
| **python-jose** | 3.3.0 | JWT token generation & verification |
| **passlib[bcrypt]** | 1.7.4 | Password hashing |
| **google-generativeai** | 0.3.2 | Gemini AI API client |
| **google-api-python-client** | 2.110.0 | Gmail API |
| **google-auth-oauthlib** | 1.1.0 | Google OAuth 2.0 flow |
| **python-dotenv** | 1.0.0 | `.env` file loading |
| **httpx** | 0.25.2 | Async HTTP client |
| **python-multipart** | 0.0.6 | Form data parsing |

### Database
| Technology | Purpose |
|---|---|
| **SQLite** | Default local development database |
| **PostgreSQL** | Recommended for production |

### Chrome Extension
| Technology | Purpose |
|---|---|
| **Manifest V3** | Latest Chrome extension standard |
| **Vanilla JavaScript** | All extension logic |
| **Chrome Storage API** | Token persistence |
| **Chrome Identity API** | Google OAuth in extensions |
| **Chrome Scripting API** | DOM injection into Gmail |

### Frontend Dashboard
| Technology | Purpose |
|---|---|
| **HTML5** | Semantic structure |
| **Vanilla CSS** | Full custom dark-mode design |
| **Vanilla JavaScript** (ES6+) | All logic, API calls, charts |
| **CSS Grid & Flexbox** | Layout system |
| **CSS Animations** | Micro-interactions |

### AI Layer
| Technology | Purpose |
|---|---|
| **Google Gemini 1.5 Flash** | Email intent classification, summarization, deadline extraction, routing suggestions |

---

## 🗂️ Project Structure

```
institutional-comms/
│
├── README.md                    ← You are here
├── start.bat                    ← One-click backend launcher (Windows)
│
├── backend/                     ← FastAPI Python server
│   ├── main.py                  ← App entry point, CORS, router registration
│   ├── config.py                ← Pydantic settings, reads from .env
│   ├── database.py              ← SQLAlchemy engine + session factory
│   ├── seed_data.py             ← Database seeder (run once)
│   ├── requirements.txt         ← All Python dependencies
│   ├── .env                     ← Your secret keys (never commit this!)
│   ├── .env.example             ← Template for .env
│   │
│   ├── models/
│   │   └── models.py            ← SQLAlchemy ORM models (5 tables)
│   │
│   ├── schemas/
│   │   └── schemas.py           ← Pydantic request/response schemas
│   │
│   ├── routers/
│   │   ├── auth.py              ← POST /auth/login, Google OAuth
│   │   ├── emails.py            ← POST /emails/analyze, approve, forward
│   │   ├── dashboard.py         ← GET /dashboard/stats (charts data)
│   │   ├── hierarchy.py         ← User management, routing rules
│   │   └── audit.py             ← GET /audit/ (audit trail)
│   │
│   └── services/
│       ├── ai_service.py        ← Gemini AI prompts & response parsing
│       ├── routing_engine.py    ← Rule-based routing logic
│       ├── validation_service.py← CC completeness scoring
│       └── gmail_service.py     ← Gmail API send/forward/label
│
├── extension/                   ← Chrome Extension (Manifest V3)
│   ├── manifest.json            ← Extension config, permissions, OAuth
│   ├── background.js            ← Service worker, handles all API calls
│   ├── content.js               ← Gmail DOM injection, AI panel UI
│   ├── make_icons.bat           ← Generate extension icons (run once)
│   └── popup/
│       ├── popup.html           ← Extension popup structure
│       ├── popup.css            ← Dark-mode popup styling
│       └── popup.js             ← Dashboard stats, email list, analyze tab
│
└── dashboard/                   ← Standalone Mediator Web App
    ├── index.html               ← Full dashboard HTML
    ├── dashboard.css            ← Complete dark-mode styling
    └── dashboard.js             ← API calls, charts, approval flows
```

---

## 🗃️ Database Schema

### `users` table
| Column | Type | Description |
|---|---|---|
| `id` | Integer PK | Auto-increment |
| `email` | String (unique) | User's institutional email |
| `name` | String | Full name |
| `role` | String | Registrar / Dean / HOD / Faculty / Student |
| `department` | String | e.g., Computer Science |
| `authority_level` | Integer | 1 = highest (Registrar), 5 = lowest |
| `is_mediator` | Boolean | Can approve/reject routing |
| `hashed_password` | String | bcrypt hash for local login |
| `google_sub` | String | Google OAuth subject ID |

### `email_logs` table (core entity)
| Column | Type | Description |
|---|---|---|
| `id` | Integer PK | Auto-increment |
| `subject` | String | Email subject line |
| `sender_email` | String | From address |
| `intent` | Enum | Informational / Action Required / Approval Required / Financial / Urgent / Compliance |
| `priority` | Enum | Low / Medium / High / Critical |
| `ai_summary` | Text | Gemini-generated summary |
| `extracted_actions` | JSON | List of action items |
| `extracted_deadlines` | JSON | List of deadline strings |
| `cc_completeness_score` | Float | 0–100 score |
| `routing_suggestions` | JSON | `[{role, email, reason}]` |
| `routing_status` | Enum | Pending / Approved / Forwarded / Rejected |

### `audit_logs` table
| Column | Type | Description |
|---|---|---|
| `id` | Integer PK | Auto-increment |
| `action` | String | Email Analyzed / Routing Approved / Email Forwarded / etc. |
| `actor_id` | FK → users | Who performed the action |
| `email_log_id` | FK → email_logs | Which email it relates to |
| `details` | JSON | Action-specific details |
| `timestamp` | DateTime | When it happened (immutable) |

### `routing_rules` table
| Column | Type | Description |
|---|---|---|
| `from_role` | String | Source authority role |
| `to_role` | String | Target authority role |
| `intent_filter` | String | Only apply if this intent detected |
| `department_filter` | String | Only apply for this department |
| `priority_boost` | Integer | Urgency multiplier if rule matched |

---

## ✅ Features

### 🤖 AI Layer (Gemini 1.5 Flash)
- **Intent Classification** — Detects: Urgent, Action Required, Approval Required, Financial, Compliance, Informational
- **Priority Detection** — Low / Medium / High / Critical
- **AI Summary** — 2–3 sentence summary of the email
- **Action Item Extraction** — Pulls out numbered to-do items
- **Deadline Detection** — Extracts date/time mentions
- **Department Detection** — Identifies relevant departments from content
- **Role Recognition** — Identifies sender's authority level from context

### 🏛️ Rule Engine
- **Routing Suggestions** — Matches sender role + intent to the correct authority to forward to
- **CC Completeness Scoring** — 0–100% score based on whether required stakeholders are CC'd
- **Missing Recipient Detection** — Lists who should have been CC'd but wasn't
- **Priority Boosting** — Boosts urgency if routing rule matches critical patterns

### 🔐 Authentication
- **JWT Tokens** — HS256, configurable expiry (default: 2 hours)
- **bcrypt Password Hashing** — Secure local authentication
- **Google OAuth 2.0** — Full flow for Gmail API access
- **Role-Based Access Control** — Mediator-only endpoints protected

### 📧 Gmail Integration
- **Read emails** via Chrome Extension DOM parsing (no API needed)
- **Forward emails** via Gmail API after mediator approval
- **OAuth token storage** — Tokens stored in Chrome extension storage

### 📊 Mediator Dashboard
- **Real-time stats** — Total emails, pending count, forwarded today, avg CC score
- **Intent Breakdown Chart** — Visual bar chart of email types
- **Recent Activity Feed** — Timeline of all system actions
- **Email List** — Filterable by intent and routing status
- **Email Detail Modal** — Full analysis, routing suggestions, approve/reject
- **Audit Trail** — Complete history of all mediator actions

### 🔍 Audit Trail
- Every login, analysis, approval, rejection, and forwarding is logged
- Append-only (no edits to audit records)
- Stores: actor, timestamp, action, email reference, details JSON

---

## 🚀 How to Run the Project

### Prerequisites
- Python 3.10 or higher
- Google Chrome browser
- A Gemini API key — get one free at [aistudio.google.com/apikey](https://aistudio.google.com/apikey)

---

### Step 1 — Configure Environment

Open `backend/.env` and set your values:

```env
GEMINI_API_KEY=your_gemini_api_key_here
SECRET_KEY=any_long_random_string_here
INSTITUTION_NAME=Your Institution Name
MEDIATOR_EMAIL=your@email.com
```

---

### Step 2 — Start the Backend

**Option A — Double-click (easiest)**
```
Double-click: start.bat
```

**Option B — Manual (CMD)**
```cmd
cd "c:\Users\PRAVESH\Desktop\New folder (2)\institutional-comms\backend"
pip install -r requirements.txt
python seed_data.py
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

✅ Server runs at: **http://localhost:8000**
📖 API Docs at: **http://localhost:8000/docs**

> **Important:** Run `python seed_data.py` only ONCE. Running it again will reset the database.

---

### Step 3 — Open the Mediator Dashboard

Navigate to and open in browser:
```
institutional-comms/dashboard/index.html
```

Login with:
- **Email:** `mediator@institution.edu`
- **Password:** `mediator123`

---

### Step 4 — Install the Chrome Extension

1. Open Chrome → go to `chrome://extensions/`
2. Enable **Developer Mode** (toggle, top-right)
3. Click **"Load unpacked"**
4. Select the folder: `institutional-comms/extension/`
5. Pin the extension from the puzzle-piece icon in Chrome toolbar
6. Open **Gmail** → open any email → AI panel appears!

---

### Step 5 — Generate Extension Icons (optional)

To add a custom icon to the extension:
```
Double-click: institutional-comms/extension/make_icons.bat
```
Then reload the extension at `chrome://extensions/`.

---

## ⚙️ Environment Configuration

| Variable | Required | Description |
|---|---|---|
| `GEMINI_API_KEY` | ✅ Yes | Gemini AI API key for email analysis |
| `SECRET_KEY` | ✅ Yes | JWT signing secret (use a long random string) |
| `DATABASE_URL` | ✅ Yes | SQLite (default) or PostgreSQL URL |
| `GOOGLE_CLIENT_ID` | Optional | For Gmail API / OAuth login |
| `GOOGLE_CLIENT_SECRET` | Optional | For Gmail API / OAuth login |
| `GOOGLE_REDIRECT_URI` | Optional | OAuth callback URL |
| `ALGORITHM` | Auto | JWT algorithm (default: HS256) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Auto | Token expiry (default: 120 min) |
| `APP_ENV` | Auto | `development` or `production` |
| `INSTITUTION_NAME` | Optional | Your institution's name |
| `MEDIATOR_EMAIL` | Optional | Mediator's email address |

---

## 👥 Default Test Accounts

These are created by `seed_data.py`:

| Name | Email | Password | Role | Authority Level |
|---|---|---|---|---|
| Admin Mediator | `mediator@institution.edu` | `mediator123` | Mediator | 1 (Highest) |
| Registrar | `registrar@institution.edu` | `reg123` | Registrar | 1 |
| Dean of Engineering | `dean.engineering@institution.edu` | `dean123` | Dean | 2 |
| HOD Computer Science | `hod.cse@institution.edu` | `hod123` | HOD | 3 |

---

## 📡 API Reference

### Authentication
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/login` | Login with email & password → returns JWT |
| `GET` | `/auth/me` | Get current user profile |
| `GET` | `/auth/google/url` | Get Google OAuth redirect URL |
| `GET` | `/auth/google/callback` | OAuth callback handler |

### Email Processing
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/emails/analyze` | Analyze email with Gemini AI |
| `GET` | `/emails/` | List all processed emails (filterable) |
| `GET` | `/emails/{id}` | Get full analysis for one email |
| `POST` | `/emails/{id}/approve` | Mediator approves routing |
| `POST` | `/emails/{id}/reject` | Mediator rejects routing |
| `POST` | `/emails/{id}/forward` | Forward approved email via Gmail API |

### Dashboard & Reports
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/dashboard/stats` | Stats: totals, intent breakdown, recent activity |
| `GET` | `/hierarchy/users` | List all institutional users |
| `GET` | `/hierarchy/routing-rules` | List all routing rules |
| `GET` | `/audit/` | Full audit log |
| `GET` | `/health` | Server health check |

📖 **Full interactive docs:** http://localhost:8000/docs

---

## 🧪 Demo Emails to Test

Use the **Analyze tab** in the Chrome Extension popup to test without sending real emails.

### Demo 1 — Urgent Budget Approval
- **Subject:** `URGENT: Budget Approval Required for Lab Equipment — Deadline 23 Feb`
- **Sender:** `hod.cse@institution.edu`
- **Expected AI Output:** Intent = Financial/Urgent, Priority = Critical, routing to Registrar

### Demo 2 — Faculty Complaint
- **Subject:** `Formal Complaint: Repeated Classroom Allocation Issues`
- **Sender:** `dean.engineering@institution.edu`
- **Expected AI Output:** Intent = Compliance/Action Required, routing escalation

### Demo 3 — Result Dispute
- **Subject:** `Request for Re-evaluation: Final Semester Results — CSE Batch 2022`
- **Sender:** `pravesh@institution.edu`
- **Expected AI Output:** Intent = Action Required, routing to HOD then Dean

---

## 🔮 What More Can Be Added

### Phase 2 — Enhanced AI

| Feature | Description | Tech |
|---|---|---|
| **Autonomous Agent Mode** | Let AI auto-forward low-risk emails without mediator | LangChain / CrewAI |
| **Email Memory** | AI remembers past decisions for consistent routing | ChromaDB / Pinecone (Vector DB) |
| **Risk Scoring System** | Score emails 0–100 for risk level | Custom ML model |
| **Sentiment Analysis** | Detect emotional tone (frustrated, polite, aggressive) | Gemini / VADER |
| **Multi-language Support** | Handle emails in Hindi, regional languages | Gemini translation |

### Phase 2 — Better Integrations

| Feature | Description | Tech |
|---|---|---|
| **Real-time Notifications** | Push alerts when new email analyzed | WebSockets (FastAPI) |
| **Email Thread Tracking** | Track entire conversation chains | Gmail API threads |
| **Calendar Integration** | Auto-create calendar events from extracted deadlines | Google Calendar API |
| **Slack/Teams Alerts** | Notify mediator via Slack/Teams | Webhooks |
| **SMS Alerts** | Critical email SMS to mediator | Twilio |

### Phase 2 — Reporting & Analytics

| Feature | Description | Tech |
|---|---|---|
| **Weekly Reports** | Auto-generated PDF summary of email patterns | ReportLab / WeasyPrint |
| **Department Heatmaps** | Which departments send most urgent emails | Plotly |
| **Response Time Tracking** | How long from analysis → forwarding | DB timestamps |
| **Compliance Dashboard** | Track CC violations over time | Chart.js |

### Phase 3 — Scale & Production

| Feature | Description | Tech |
|---|---|---|
| **Multi-Institution SaaS** | Serve multiple institutions from one platform | Tenancy pattern |
| **Mobile PWA** | Mobile-friendly version of the dashboard | Service Workers |
| **Role Management UI** | Add/edit users and routing rules from dashboard | Admin panel |
| **Email Templates** | Standard response templates for common requests | Template engine |
| **LDAP/AD Integration** | Connect to institution's Active Directory | python-ldap |
| **PostgreSQL + Redis** | Scale DB + add caching layer | SQLAlchemy + Redis |
| **Docker Deployment** | Containerize for easy deployment | Docker + Docker Compose |
| **CI/CD Pipeline** | Auto-test and deploy on push | GitHub Actions |

---

## 🛡️ Security Considerations

- JWT tokens expire in 2 hours (configurable in `.env`)
- All passwords hashed with bcrypt (cost factor 12)
- All routing requires **human mediator approval** — no autonomous actions in Phase 1
- Audit trail is append-only (no UPDATE or DELETE on audit records)
- CORS restricted to specific origins
- Never commit `.env` to Git — add it to `.gitignore`

---

## 📝 License

This project is built for educational and institutional use.

---

*Built with ❤️ using FastAPI + Gemini AI + Chrome Extension MV3*
