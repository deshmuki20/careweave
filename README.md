# CareWeave AI — Intelligent Multi-Domain Healthcare Coordination System

CareWeave AI is a full-stack, modular-monolith healthcare coordination ecosystem connecting four major domains through a central **LangGraph AI Orchestrator**:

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
|             FastAPI Modular Monolith (+ Mangum Lambda)            |
|  Auth | Users | Healthcare | Records | Doctors | Appointments     |
|  Emergency | Public Reports | Notifications | LangGraph Router    |
+---------------------------------+---------------------------------+
                                  |
       +--------------------------+--------------------------+
       v                                                     v
+-----------------------------+               +-----------------------------+
|  Central LangGraph Workflow |               |   AWS / Local Adapters      |
|  - Intent Classification    |               |  - DynamoDB / Local JSON    |
|  - Authorized Context Fetch |               |  - S3 / Local File Storage  |
|  - 4 Domain Agent Nodes     |               |  - Cognito / Local JWT      |
|  - Human Confirmation Gate  |               |  - SNS / In-App Feed        |
|  - Groq LLM (+ Local Fallbk)|               |  - CloudWatch + Audit Logs  |
+-----------------------------+               +-----------------------------+
```

---

## Project Folder Structure

```text
careweave/
├── .env.example                 # Root environment configuration template
├── .gitignore
├── README.md
├── backend/
│   ├── requirements.txt         # FastAPI, LangGraph, Groq, Boto3, Mangum, Pytest
│   ├── app/
│   │   ├── main.py              # FastAPI app entrypoint & AWS Lambda Mangum handler
│   │   ├── core/
│   │   │   ├── config.py        # Pydantic Settings (env-based config)
│   │   │   ├── logging.py       # CloudWatch JSON logger with PHI redaction
│   │   │   └── security.py      # Cognito/Local JWT, bcrypt, RBAC, sanitization
│   │   ├── adapters/
│   │   │   ├── dynamodb_adapter.py
│   │   │   ├── s3_adapter.py
│   │   │   ├── sns_adapter.py
│   │   │   └── cloudwatch_adapter.py
│   │   ├── schemas/             # Pydantic v2 request/response schemas
│   │   ├── services/
│   │   │   ├── ai_service.py    # Groq LLM wrapper + safe deterministic fallback
│   │   │   ├── document_service.py # PDF/TXT extraction & terminology glossary
│   │   │   └── seed_service.py  # Synthetic sample data & demo accounts
│   │   ├── orchestrator/
│   │   │   ├── state.py         # LangGraph shared OrchestratorState
│   │   │   ├── graph.py         # Compiled StateGraph with confirmation gate
│   │   │   └── agents/
│   │   │       ├── personal_health.py
│   │   │       ├── doctor_coordination.py
│   │   │       ├── emergency.py
│   │   │       └── public_reporting.py
│   │   └── routers/             # Modular FastAPI routers
│   └── tests/
│       └── test_careweave_api.py
├── frontend/
│   ├── package.json
│   ├── .env.local.example
│   └── src/
│       ├── app/                 # Next.js App Router pages
│       ├── components/          # AppShell, SafetyBanner, StatusBadge, EmergencyMap
│       ├── context/             # AuthContext
│       ├── lib/                 # API client
│       └── types/               # TypeScript interfaces
└── infra/
    ├── template.yaml            # AWS SAM template (Cognito, DynamoDB, S3, SNS, Lambda, API GW)
    ├── amplify.yml              # AWS Amplify frontend build specification
    └── dynamodb_tables.py       # Standalone boto3 DynamoDB table creator
```

---

## Healthcare Safety & Security Commitments

- **No Medical Diagnosis or Prescriptions**: Personal Healthcare guidance is informational only and explicitly advises consulting licensed clinicians.
- **Prototype Emergency Safeguards**: One-tap SOS and keyword triggers require explicit human confirmation to prevent accidental triggers, share GPS coordinates **only with explicit user consent**, and clearly state that real emergency services/ambulances are not dispatched.
- **Human Review for Public Reporting**: Reports do not automatically accuse individuals or organizations; every submission receives a tracking ID and requires review by an authorized `admin` user.
- **Ownership & Privacy**: Users can only access their own private health profiles, medical records, appointments, reminders, emergency requests, and conversation history. Sensitive fields are redacted from CloudWatch structured logs, and sensitive actions write to `AuditLogs`.

---

## Local Development Setup (Zero Paid Credentials Required)

When `USE_LOCAL_ADAPTERS=true` (default), CareWeave AI runs completely locally using local JSON table adapters (`backend/local_data/`) and local encrypted-style file storage (`backend/local_storage/`). If `GROQ_API_KEY` is omitted, the LangGraph orchestrator runs with a deterministic local reasoning fallback; adding your `GROQ_API_KEY` unlocks live Groq LLM responses automatically.

### 1. Configure Environment Variables

```bash
# Root / Backend
cp .env.example backend/.env

# Frontend
cp frontend/.env.local.example frontend/.env.local
```

Optional: Set `GROQ_API_KEY` in `backend/.env` to enable live Groq (`llama-3.3-70b-versatile`) inference.

### 2. Run the FastAPI Backend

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

Backend API Docs (Swagger UI): `http://localhost:8000/docs`

### 3. Run the Next.js Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend App: `http://localhost:3000`

### 4. Synthetic Demo Accounts (Pre-seeded on Startup)

| Role | Email | Password |
| :--- | :--- | :--- |
| **Demo Patient** | `patient@careweave.ai` | `CareWeave123!` |
| **Demo Admin Reviewer** | `admin@careweave.ai` | `AdminCare123!` |

*(You can also register any fresh patient account via `/register`.)*

---

## Running Automated Tests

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

## AWS Deployment Guide

1. **Provision Infrastructure (SAM / CloudFormation)**:
   Deploy `infra/template.yaml` using AWS SAM CLI:
   ```bash
   sam build -t infra/template.yaml
   sam deploy --guided
   ```
   This provisions:
   - **Amazon Cognito** User Pool, App Client, and `admin` group
   - **Amazon DynamoDB** tables (`careweave_*`) with server-side encryption
   - **Amazon S3** private bucket with AES-256 encryption & public access block
   - **Amazon SNS** topics for notifications and emergency alerts
   - **Amazon CloudWatch** Log Group
   - **AWS Lambda** (`app.main.handler` via Mangum) + **Amazon API Gateway** HTTP API

2. **Deploy Frontend (AWS Amplify)**:
   Connect the repository to **AWS Amplify Hosting** using `infra/amplify.yml` and set `NEXT_PUBLIC_API_URL` to your deployed API Gateway endpoint (`https://<api-id>.execute-api.<region>.amazonaws.com/api/v1`).

3. **Production Environment Variables**:
   Set `USE_LOCAL_ADAPTERS=false`, `GROQ_API_KEY`, `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `S3_BUCKET_NAME`, `SNS_NOTIFICATIONS_TOPIC_ARN`, and `SNS_EMERGENCY_TOPIC_ARN` in Lambda environment variables (managed automatically by `infra/template.yaml`).
