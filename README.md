# CareWeave AI — Intelligent Multi-Domain Healthcare Coordination System

CareWeave AI is a full-stack, modular-monolith healthcare coordination ecosystem connecting four major domains through a central **LangGraph AI Orchestrator** and **Groq** inference, backed by **Supabase (PostgreSQL, Storage, and Auth)** with pluggable service adapters:

1. **Personal Healthcare Assistance** — Health profile management, medical history, PDF/TXT/image report upload & summarization, plain-language medical terminology explanations, wellness reminders, and conversational guidance.
2. **Doctor & Hospital Coordination** — Sample specialist directory with specialty/mode filtering, doctor profile pages, appointment requests, status tracking, and automatic follow-up reminders.
3. **Emergency Assistance** — One-tap SOS with accidental-trigger confirmation protection, configurable trigger keyword, consent-gated geolocation, emergency contact management, SOS status tracking, and an interactive **Leaflet + OpenStreetMap** map of nearby sample emergency facilities.
4. **Public Healthcare Reporting** — Structured healthcare complaint submission, optional evidence upload, location consent, unique tracking IDs (`CW-RPT-XXXX`), status tracking, and an **RBAC-protected Admin Review Dashboard** for authorized human review.

---

## Architecture Overview

```text
+-------------------------------------------------------------------+
|               Next.js (TypeScript + Tailwind CSS)                 |
|  Landing | Auth | Dashboard | AI Orchestrator | Records | Doctors |
|  Appointments | Emergency (Leaflet/OSM) | Reporting | Admin Review|
+---------------------------------+---------------------------------+
                                  | REST API (JSON / Multipart)
                                  v
+-------------------------------------------------------------------+
|                    FastAPI Modular Monolith                       |
|  Auth | Users | Healthcare | Records | Doctors | Appointments     |
|  Emergency | Public Reports | Notifications | LangGraph Router    |
+---------------------------------+---------------------------------+
                                  |
       +--------------------------+--------------------------+
       v                                                     v
+-----------------------------+               +-----------------------------+
|  Central LangGraph Workflow |               | Pluggable Service Adapters  |
|  - Intent Classification    |               |  - Database: Supabase PG /  |
|  - Authorized Context Fetch |               |    Local JSON / (AWS ext.)  |
|  - 4 Domain Agent Nodes     |               |  - Storage: Supabase Bucket |
|  - Human Confirmation Gate  |               |    / Local FS / (AWS ext.)  |
|  - Groq LLM (+ Local Fallbk)|               |  - Auth: Supabase Auth /    |
|                             |               |    Local JWT / (AWS ext.)   |
|                             |               |  - Notifications & Audit    |
+-----------------------------+               +-----------------------------+
```

---

## Project Folder Structure

```text
careweave/
├── .env.example                       # Root environment configuration template
├── .gitignore
├── README.md
├── backend/
│   ├── requirements.txt               # FastAPI, Supabase, Psycopg, LangGraph, Groq, Pytest
│   ├── app/
│   │   ├── main.py                    # FastAPI app entrypoint
│   │   ├── aws_lambda.py              # Optional deferred AWS Lambda (Mangum) wrapper
│   │   ├── core/
│   │   │   ├── config.py              # Pydantic Settings & provider selection
│   │   │   ├── logging.py             # Structured JSON logger with PHI redaction
│   │   │   └── security.py            # AuthProviderPort token guard, RBAC, sanitization
│   │   ├── adapters/
│   │   │   ├── base.py                # Abstract Port interfaces (DB, Storage, Auth, Notif, Telemetry)
│   │   │   ├── factory.py             # Central adapter factory facade
│   │   │   ├── notifications.py       # DB-backed notifications (+ optional SNS ext.)
│   │   │   ├── telemetry.py           # DB-backed AuditLogs (+ optional CloudWatch ext.)
│   │   │   ├── database/
│   │   │   │   ├── schemas.py         # Logical table definitions
│   │   │   │   ├── supabase_postgres.py # Supabase PostgreSQL adapter (psycopg)
│   │   │   │   ├── local_json.py      # Local JSON adapter
│   │   │   │   ├── aws_dynamodb.py    # Deferred AWS DynamoDB adapter stub
│   │   │   │   └── factory.py
│   │   │   ├── storage/
│   │   │   │   ├── validation.py      # Shared file extension & size validation
│   │   │   ├── supabase_storage.py # Supabase Storage adapter
│   │   │   │   ├── local_fs.py        # Local filesystem adapter
│   │   │   │   ├── aws_s3.py          # Deferred AWS S3 adapter stub
│   │   │   │   └── factory.py
│   │   │   └── auth/
│   │   │       ├── supabase_auth.py   # Supabase Auth (GoTrue + JWKS/HS256)
│   │   │       ├── local_auth.py      # Local JWT + bcrypt adapter
│   │   │       ├── aws_cognito.py     # Deferred AWS Cognito adapter stub
│   │   │       └── factory.py
│   │   ├── schemas/                   # Pydantic v2 request/response schemas
│   │   ├── services/
│   │   │   ├── ai_service.py          # Groq LLM wrapper + safe deterministic fallback
│   │   │   ├── document_service.py    # PDF/TXT extraction & terminology glossary
│   │   │   └── seed_service.py        # Synthetic sample data & local demo accounts
│   │   ├── orchestrator/
│   │   │   ├── state.py               # LangGraph shared OrchestratorState
│   │   │   ├── graph.py               # Compiled StateGraph with confirmation gate
│   │   │   └── agents/                # 4 Domain Agent nodes
│   │   └── routers/                   # Modular FastAPI routers
│   └── tests/
│       └── test_careweave_api.py
├── frontend/
│   ├── package.json
│   ├── .env.local.example
│   └── src/
│       ├── app/                       # Next.js App Router pages
│       ├── components/                # AppShell, SafetyBanner, StatusBadge, EmergencyMap
│       ├── context/                   # AuthContext
│       ├── lib/                       # API client
│       └── types/                     # TypeScript interfaces
└── infra/
    ├── supabase/
    │   └── schema.sql                 # Supabase PostgreSQL tables, RLS & Storage bucket
    ├── template.yaml                  # Deferred AWS SAM template (kept for future AWS use)
    ├── amplify.yml                    # Deferred AWS Amplify build spec
    └── dynamodb_tables.py             # Deferred DynamoDB table helper
```

---

## Healthcare Safety & Security Commitments

- **No Medical Diagnosis or Prescriptions**: Personal Healthcare guidance is informational only and explicitly advises consulting licensed clinicians.
- **Prototype Emergency Safeguards**: One-tap SOS and keyword triggers require explicit human confirmation to prevent accidental triggers, share GPS coordinates **only with explicit user consent**, and clearly state that real emergency services/ambulances are not dispatched.
- **Human Review for Public Reporting**: Reports do not automatically accuse individuals or organizations; every submission receives a tracking ID and requires review by an authorized `admin` user.
- **Ownership & Privacy**: Users can only access their own private health profiles, medical records, appointments, reminders, emergency requests, and conversation history. Sensitive fields are redacted from logs, and sensitive actions write to `audit_logs`.

---

## Setup & Execution

### Option A: Local Zero-Credential Development (`INFRA_PROVIDER="local"`)

Out of the box, `INFRA_PROVIDER="local"` uses local JSON tables (`backend/local_data/`) and local storage (`backend/local_storage/`). If `GROQ_API_KEY` is omitted, the LangGraph orchestrator uses a deterministic local fallback; setting `GROQ_API_KEY` enables live Groq LLM responses.

```bash
cp .env.example backend/.env
cp frontend/.env.local.example frontend/.env.local
```

### Option B: Supabase Cloud Stack (`INFRA_PROVIDER="supabase"`)

1. Create a free project at [supabase.com](https://supabase.com).
2. Open **SQL Editor** in your Supabase dashboard and execute [infra/supabase/schema.sql](infra/supabase/schema.sql) to create all 12 PostgreSQL tables, RLS policies, and the private `careweave-medical-assets` Storage bucket.
3. Set the following in `backend/.env`:
   ```env
   INFRA_PROVIDER="supabase"
   SUPABASE_URL="https://<your-project-ref>.supabase.co"
   SUPABASE_ANON_KEY="<your-anon-key>"
   SUPABASE_SERVICE_ROLE_KEY="<your-service-role-key>"
   SUPABASE_JWT_SECRET="<your-jwt-secret>"
   SUPABASE_DB_URL="postgresql://postgres:<password>@db.<your-project-ref>.supabase.co:5432/postgres"
   SUPABASE_STORAGE_BUCKET="careweave-medical-assets"
   GROQ_API_KEY="<your-groq-api-key>"
   ```
4. For an admin reviewer in Supabase mode, register a user via `/register` and promote their `role` to `'admin'` in the `public.users` table (e.g., `UPDATE public.users SET role = 'admin' WHERE email = 'admin@example.com';`).

---

### Running Backend & Frontend

**1. Backend (FastAPI)**
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Swagger API Docs: `http://localhost:8000/docs`

**2. Frontend (Next.js)**
```bash
cd frontend
npm install
npm run dev
```
App URL: `http://localhost:3000`

### Synthetic Demo Accounts (Local Mode `INFRA_PROVIDER="local"`)

| Role | Email | Password |
| :--- | :--- | :--- |
| **Demo Patient** | `patient@careweave.ai` | `CareWeave123!` |
| **Demo Admin Reviewer** | `admin@careweave.ai` | `AdminCare123!` |

---

## Automated Tests

```bash
cd backend
pytest -v
```

```bash
cd frontend
npx tsc --noEmit
npm run build
```

---

## Unresolved / Deferred AWS Dependencies

Because the AWS account is currently unavailable, AWS-hosted services were replaced or decoupled behind `backend/app/adapters/` ports. The following AWS capabilities remain **unresolved** until an AWS account is available (or third-party replacements are chosen):

1. **External Push / SMS / Email Dispatch (Amazon SNS)** — In-app notifications are fully functional and persisted in Supabase PostgreSQL (`notifications` table), but outbound SMS/email alerts via SNS (`NOTIFICATION_PROVIDER="aws"`) are inactive without AWS SNS + `boto3`.
2. **Centralized Cloud Metrics & Log Aggregation (Amazon CloudWatch)** — Structured PHI-redacted JSON logs print to `stdout` and security audit events persist in PostgreSQL (`audit_logs` table), but CloudWatch Logs shipping and `PutMetricData` custom metrics (`TELEMETRY_PROVIDER="aws"`) are inactive.
3. **Serverless Compute & API Routing (AWS Lambda + Amazon API Gateway)** — Replaced for local/container hosting by standard FastAPI + Uvicorn (`app/main.py`). The optional Mangum handler (`app/aws_lambda.py`) and `infra/template.yaml` require an AWS account and `mangum` if deployed to Lambda later.
4. **Frontend Cloud Hosting (AWS Amplify)** — `infra/amplify.yml` remains unused without AWS Amplify; Next.js runs via `npm run dev` / `npm run start` or any Node/Vercel host.
5. **Dormant AWS Extension Stubs & IaC Files** — `backend/app/adapters/database/aws_dynamodb.py`, `backend/app/adapters/storage/aws_s3.py`, `backend/app/adapters/auth/aws_cognito.py`, `infra/template.yaml`, `infra/amplify.yml`, and `infra/dynamodb_tables.py` remain dormant extensibility stubs requiring `boto3`/`mangum` and AWS credentials if re-enabled later.
