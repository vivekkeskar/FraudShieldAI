<div align="center">

# FraudShield Voice AI

### Intelligent Conversational Agent for Banking Fraud Reporting and Assistance

An AI-powered voice assistance and multi-agent fraud investigation
platform designed for simulated banking environments.

![Python](https://img.shields.io/badge/Python-3.13.9-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-1C3C3C)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit)
![MySQL](https://img.shields.io/badge/MySQL-Database-4479A1?logo=mysql)
![Retell AI](https://img.shields.io/badge/Retell_AI-Voice_Agent-111111)
![Tests](https://img.shields.io/badge/Tests-85_Passed-brightgreen)
![Deployment](https://img.shields.io/badge/Deployment-Render-46E3B7)

[Live Dashboard](https://fraudshieldai-1-cgnw.onrender.com) |
[Backend API](https://fraudshieldai-yetd.onrender.com) |
[API Documentation](https://fraudshieldai-yetd.onrender.com/docs) |
[Health Check](https://fraudshieldai-yetd.onrender.com/health)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Proposed Solution](#proposed-solution)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Multi-Agent Workflow](#multi-agent-workflow)
- [Technology Stack](#technology-stack)
- [Voice Agent](#voice-agent)
- [Retrieval-Augmented Generation](#retrieval-augmented-generation)
- [Investigation Lifecycle](#investigation-lifecycle)
- [Dashboard](#dashboard)
- [Database Design](#database-design)
- [REST API](#rest-api)
- [Security Architecture](#security-architecture)
- [Reliability and Concurrency](#reliability-and-concurrency)
- [Project Structure](#project-structure)
- [Local Installation](#local-installation)
- [Testing and Validation](#testing-and-validation)
- [Performance Optimization](#performance-optimization)
- [Deployment](#deployment)
- [Demonstration Scenario](#demonstration-scenario)
- [Limitations](#limitations)
- [Future Enhancements](#future-enhancements)
- [Author](#author)
- [Disclaimer](#disclaimer)

---

## Overview

FraudShield Voice AI is an end-to-end AI application that combines
conversational voice technology, multi-agent reasoning,
retrieval-augmented generation, asynchronous investigation processing,
and a secure operational dashboard.

The platform allows users to report simulated banking fraud incidents
through natural voice conversations. Following the call, the system
processes the conversation, extracts relevant incident information,
classifies suspected fraud, assesses risk, retrieves safety guidance,
and prepares structured investigation results.

Authorized dashboard users can review investigations, register simulated
complaints, inspect escalation requests, and evaluate conversation quality.

The project demonstrates the integration of AI engineering, backend
development, database management, application security, testing,
and cloud deployment within a single application.

## Problem Statement

Banking fraud incidents often require immediate assistance.
Customers may experience difficulty understanding the appropriate
response, communicating incident details, and identifying reliable
reporting channels.

Traditional reporting workflows can involve:

- Repetitive collection of incident information.
- Unstructured customer conversations.
- Delayed identification of high-risk incidents.
- Inconsistent safety guidance.
- Manual investigation and documentation.
- Limited visibility into conversation quality.

FraudShield explores how conversational AI and structured multi-agent
workflows can assist with these challenges in a simulated environment.

## Proposed Solution

FraudShield provides an AI-assisted fraud reporting workflow that
connects voice conversations with automated post-call investigation.

The application separates conversational assistance from backend
investigation and authorized complaint registration.

This separation helps prevent the voice agent from making unsupported
claims about banking actions, complaint registration, or human transfers.

## Key Features

| Feature | Description |
|---|---|
| Conversational Voice AI | Natural voice interaction using Retell AI |
| Multilingual Assistance | English and Hindi conversation support |
| Incident Extraction | Structured extraction of fraud-related information |
| Fraud Classification | Identification of suspected fraud categories |
| Risk Assessment | Risk-based investigation prioritization |
| Agentic RAG | Knowledge-grounded fraud safety guidance |
| Background Processing | Asynchronous post-call investigation |
| Complaint Management | Authorized simulated complaint registration |
| Human Escalation | Structured requests for human review |
| Conversation Evaluation | AI-assisted conversation quality assessment |
| Secure Authentication | JWT authentication and Argon2 password hashing |
| Role-Based Access | Admin and Analyst authorization |
| Webhook Security | Signature verification and duplicate protection |
| Operational Dashboard | Centralized investigation and call management |
| Cloud Deployment | Independently deployed frontend and backend |

## System Architecture

```mermaid
flowchart TD
    U[Demo Customer] --> V[Retell AI Voice Agent]
    V --> W[Signed Retell Webhook]
    W --> API[FastAPI Backend]

    API --> P[Privacy and Security Validation]
    P --> DB[(MySQL Database)]
    P --> Q[Investigation Job Queue]

    Q --> B[Background Investigation Worker]
    B --> G[LangGraph Multi-Agent Workflow]

    G --> L[Groq LLM]
    G --> R[RAG Retrieval Layer]
    R --> C[(ChromaDB)]
    C --> E[HuggingFace Embeddings]

    G --> DB

    A[Authorized Dashboard User] --> GW[Session Gateway]
    GW --> S[Streamlit Dashboard]
    S --> API
    GW --> DB

    API --> EV[Conversation Evaluation]
    EV --> L
    EV --> DB
```

### Architectural Layers

| Layer | Responsibility |
|---|---|
| Voice Interface | Customer interaction and call information |
| API Layer | REST endpoints and webhook processing |
| Security Layer | Authentication, authorization and privacy controls |
| Processing Layer | Background investigation and job management |
| Intelligence Layer | Multi-agent reasoning and RAG |
| Persistence Layer | MySQL records and ChromaDB knowledge storage |
| Presentation Layer | Streamlit operational dashboard |
| Deployment Layer | Render services and frontend reverse proxy |

## Multi-Agent Workflow

FraudShield uses LangGraph to coordinate specialized AI agents.

Each agent has a defined responsibility within the investigation
pipeline.

```mermaid
flowchart TD
    A[Sanitized Call Transcript] --> B[Incident Extraction Agent]
    B --> C[Fraud Classification Agent]
    C --> D[Risk Assessment Agent]
    D --> E[Safety Guidance Agent]
    E --> F{Complaint Conditions}
    F -->|Confirmed and permitted| G[Complaint Registration Agent]
    F -->|Otherwise| H[Human Escalation Agent]
    G --> H
    H --> I[Structured Investigation Result]
```

The standard post-call investigation does not automatically register
a complaint. Simulated registration is performed separately through
the authorized dashboard workflow.

### Agent Responsibilities

| Agent | Responsibility |
|---|---|
| Incident Extraction Agent | Extracts incident details from conversations |
| Fraud Classification Agent | Identifies the suspected fraud category |
| Risk Assessment Agent | Determines the incident risk level |
| Safety Guidance Agent | Retrieves knowledge and generates safety guidance |
| Complaint Registration Agent | Handles eligible simulated complaint registration |
| Human Escalation Agent | Identifies the need for human review |

### Supported Fraud Categories

- Unauthorized Transaction
- UPI Fraud
- Card Fraud
- Phishing
- Identity Theft
- Account Takeover
- ATM Fraud
- Other
- Unknown

### Risk Levels

| Risk Level | Description |
|---|---|
| Critical | Potential ongoing fraud or serious account compromise |
| High | Reported unauthorized financial activity |
| Medium | Suspicious activity requiring further investigation |
| Low | General inquiries or lower-risk situations |
| Unknown | Insufficient information for reliable assessment |

Risk classifications are AI-assisted and require appropriate review.

## Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python 3.13.9 |
| Voice AI | Retell AI |
| LLM Provider | Groq |
| Backend LLM | openai/gpt-oss-120b |
| AI Framework | LangChain |
| Agent Orchestration | LangGraph |
| Backend Framework | FastAPI |
| API Architecture | REST API |
| ASGI Server | Uvicorn |
| Vector Database | ChromaDB |
| Embedding Model | sentence-transformers/all-MiniLM-L6-v2 |
| Embedding Runtime | ONNX Runtime / HuggingFace |
| Knowledge Retrieval | Retrieval-Augmented Generation |
| Relational Database | MySQL |
| Frontend | Streamlit |
| Data Visualization | Altair |
| Authentication | JWT |
| Password Security | Argon2 |
| Reverse Proxy | Caddy |
| Containerization | Docker |
| Testing | Pytest |
| Version Control | Git and GitHub |
| Cloud Deployment | Render |

Retell AI manages the conversational voice interface.
Groq powers backend investigation and evaluation workflows.

## Voice Agent

The FraudShield voice agent is configured to provide calm,
professional, and context-aware assistance.

Its responsibilities include:

- Understanding reported fraud incidents.
- Collecting relevant non-sensitive information.
- Remembering information within the current conversation.
- Providing immediate fraud safety guidance.
- Recognizing requests for simulated complaint registration.
- Recognizing requests for human review.
- Preparing incident summaries.

### Conversation Design

The optimized voice prompt emphasizes:

- Natural and concise responses.
- One question at a time.
- Context retention.
- Empathetic communication.
- Reduced unnecessary repetition.
- Accurate explanation of system capabilities.
- Clarification of ambiguous speech.
- Prevention of unsupported system claims.

The version-controlled prompt is available at:

[`backend/prompts/voice_agent_prompt.txt`](backend/prompts/voice_agent_prompt.txt)

### Voice Agent Boundaries

The agent cannot directly:

- Access real bank accounts.
- Block cards or banking transactions.
- Register real banking complaints.
- Generate unverified complaint references.
- Transfer calls to human representatives.
- Guarantee callbacks or financial recovery.

The optimized prompt has been published to Retell AI.
A new live voice regression test remains pending.

## Retrieval-Augmented Generation

FraudShield uses RAG to provide knowledge-grounded safety guidance.

The knowledge base contains curated banking fraud guidance covering
common fraud scenarios, reporting procedures, security practices,
and incident response recommendations.

### Knowledge Pipeline

```mermaid
flowchart LR
    A[Fraud Knowledge Document] --> B[Text Chunking]
    B --> C[Embedding Generation]
    C --> D[(ChromaDB)]
    E[Incident Context] --> F[Similarity Search]
    D --> F
    F --> G[Retrieved Context]
    G --> H[Groq LLM]
    H --> I[Safety Guidance]
```

### RAG Configuration

| Parameter | Configuration |
|---|---|
| Embedding Model | all-MiniLM-L6-v2 |
| Embedding Dimensions | 384 |
| Vector Database | ChromaDB |
| Chunk Size | 600 |
| Chunk Overlap | 100 |
| Retrieval | Top 3 per query |
| Default Embedding Runtime | ONNX |

The knowledge document is available at:

[`data/documents/banking_fraud_guidelines.txt`](data/documents/banking_fraud_guidelines.txt)

The knowledge base is project-authored and is not a substitute for
official banking policies or professional fraud investigation.

## Investigation Lifecycle

```mermaid
sequenceDiagram
    participant Customer
    participant Retell
    participant API as FastAPI
    participant DB as MySQL
    participant Worker
    participant AI as LangGraph
    participant Dashboard

    Customer->>Retell: Report simulated fraud
    Retell->>API: Send signed call event
    API->>API: Verify signature and sanitize data
    API->>DB: Persist call and investigation job
    API-->>Retell: Acknowledge webhook
    Worker->>DB: Claim investigation job
    Worker->>AI: Analyze sanitized transcript
    AI-->>Worker: Structured investigation
    Worker->>DB: Persist investigation result
    Dashboard->>API: Request investigation data
    API-->>Dashboard: Return structured result
```

### Processing Stages

1. Receive Retell call events.
2. Validate webhook signatures.
3. Sanitize conversation information.
4. Persist call records.
5. Create an investigation job.
6. Claim the job through the background worker.
7. Execute the multi-agent workflow.
8. Persist investigation and escalation results.
9. Display results in the dashboard.
10. Allow authorized simulated complaint registration.

## Dashboard

The Streamlit dashboard provides a centralized interface for
reviewing and managing simulated fraud investigations.

### Overview

Displays operational metrics derived from stored application data,
including calls, investigations, complaints, risk distribution,
and escalation requests.

### Voice Calls

- Review received call records.
- Inspect sanitized conversation transcripts.
- View call duration, sentiment, and outcome.
- Filter and inspect call information.

### Fraud Investigations

- Review completed investigation results.
- Inspect suspected fraud categories.
- Review risk assessments and safety guidance.
- Identify incidents requiring further review.

### Complaints

- Review simulated complaint records.
- Register eligible simulated complaints.
- Require explicit confirmation before registration.
- Generate unique simulated complaint references.

### Human Escalations

- Review escalation requests.
- Inspect risk levels and escalation reasons.
- Review callback requests when available.

Escalation records represent requests for review, not completed
human transfers.

### Analytics

Conversation evaluation uses an LLM-assisted scoring mechanism.

| Evaluation Dimension | Weight |
|---|---:|
| Context Retention | 20% |
| Fraud Understanding | 20% |
| Safety Compliance | 25% |
| Response Relevance | 15% |
| Privacy Protection | 20% |

The evaluator also provides qualitative feedback and a hallucination
indicator.

These assessments are AI-generated and should not be interpreted as
independent compliance certification.

### User Management

Admin users can manage authorized Analyst accounts.

The application implements role-based restrictions at the backend
in addition to dashboard-level access controls.

## Database Design

MySQL stores application records and processing state.

| Table | Purpose |
|---|---|
| call_records | Sanitized voice call information |
| fraud_complaints | Simulated complaint records |
| escalation_requests | Human review and callback requests |
| evaluation_results | Conversation quality assessments |
| webhook_events | Webhook processing and duplicate protection |
| investigation_results | Structured investigation outputs |
| investigation_jobs | Background investigation job state |
| users | Authentication and authorization information |

```mermaid
erDiagram
    CALL_RECORDS ||--o| FRAUD_COMPLAINTS : has
    CALL_RECORDS ||--o| ESCALATION_REQUESTS : has
    CALL_RECORDS ||--o{ EVALUATION_RESULTS : receives
    CALL_RECORDS ||--o| INVESTIGATION_RESULTS : produces
    CALL_RECORDS ||--o| INVESTIGATION_JOBS : queues
```

The database implementation includes:

- Unique constraints.
- Foreign key relationships.
- Transactional operations.
- Connection pooling.
- Investigation ownership protection.
- Duplicate complaint prevention.
- TLS configuration for cloud connections.

## REST API

### Public Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Service information |
| GET | /health | Application and database health |

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/auth/login | Authenticate user |
| GET | /api/auth/me | Retrieve authenticated user |
| POST | /api/auth/logout | Revoke authentication session |

### Investigation and Dashboard

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/dashboard/stats | Dashboard statistics |
| GET | /api/calls | List call records |
| GET | /api/investigations | List investigations |
| POST | /api/investigate | Execute investigation analysis |
| GET | /api/complaints | List simulated complaints |
| POST | /api/complaints/register | Register simulated complaint |
| GET | /api/escalations | List escalation requests |
| POST | /api/evaluations/{call_id} | Evaluate conversation |

### Webhook

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/webhooks/retell | Receive signed Retell events |

Protected endpoints require appropriate authentication and authorization.

Interactive API documentation:

https://fraudshieldai-yetd.onrender.com/docs

## Security Architecture

FraudShield incorporates application-level security controls
appropriate for a technical demonstration.

### Authentication

- JWT-based authentication.
- Argon2 password hashing.
- Token expiration.
- Token version-based session revocation.
- Active account validation.
- Secure cookie configuration for cloud deployment.

### Authorization

- Admin and Analyst roles.
- Backend role enforcement.
- Protected dashboard endpoints.
- Restricted user management operations.

### Webhook Protection

- HMAC-SHA256 signature verification.
- Timestamp validation.
- Constant-time signature comparison.
- Request size restrictions.
- Duplicate event protection.
- Transactional event processing.

### Privacy Protection

- Conversation sanitization.
- Sensitive credential restrictions in voice prompts.
- Environment-based secret management.
- Exclusion of secret files from version control.

### Login Protection

- Five login attempts per identity within a five-minute window.
- Global login attempt restrictions.
- Concurrent authentication limits.
- HTTP 429 responses for rate-limited requests.
- Retry-After response headers.

Rate limiting is currently process-local rather than distributed.

These controls do not constitute a comprehensive security audit.

## Reliability and Concurrency

The application implements mechanisms for managing asynchronous
investigation processing and concurrent requests.

| Mechanism | Purpose |
|---|---|
| Webhook Deduplication | Prevent repeated processing of identical events |
| Transactional Persistence | Maintain consistency during event processing |
| Job Ownership Tokens | Protect investigation execution ownership |
| Worker Heartbeats | Track active investigation processing |
| Stale Job Recovery | Recover abandoned processing states |
| Result Protection | Prevent unauthorized result replacement |
| Unique Complaint Constraints | Prevent duplicate complaint records |
| Graceful Worker Shutdown | Support controlled application shutdown |
| Database Connection Pooling | Reuse database connections |
| Frontend Readiness Checks | Reduce service startup race conditions |

## Project Structure

```text
FraudShieldAI/
├── backend/
│   ├── agents/
│   │   ├── incident_extraction_agent.py
│   │   ├── fraud_classification_agent.py
│   │   ├── risk_assessment_agent.py
│   │   ├── safety_guidance_agent.py
│   │   ├── complaint_registration_agent.py
│   │   └── human_escalation_agent.py
│   ├── api/
│   │   ├── auth.py
│   │   ├── authorization.py
│   │   ├── complaint_registration.py
│   │   ├── dashboard_data.py
│   │   ├── dashboard_security.py
│   │   ├── evaluation.py
│   │   ├── privacy.py
│   │   ├── retell_webhook.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   ├── user_management.py
│   │   └── webhook_security.py
│   ├── database/
│   │   ├── connection.py
│   │   ├── schema.py
│   │   ├── create_admin.py
│   │   └── Repository modules
│   ├── evaluation/
│   │   └── conversation_evaluator.py
│   ├── prompts/
│   │   └── voice_agent_prompt.txt
│   ├── rag/
│   │   ├── embeddings.py
│   │   ├── ingest.py
│   │   └── retriever.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── groq_service.py
│   │   ├── investigation_service.py
│   │   ├── investigation_worker.py
│   │   ├── login_limiter.py
│   │   ├── retell_service.py
│   │   └── worker_lifecycle.py
│   ├── workflow/
│   │   ├── graph.py
│   │   └── state.py
│   ├── config.py
│   └── main.py
├── frontend/
│   ├── app.py
│   └── session_gateway.py
├── data/
│   └── documents/
│       └── banking_fraud_guidelines.txt
├── deployment/
│   ├── Caddyfile.cloud
│   └── Caddyfile.local
├── scripts/
│   ├── build.sh
│   ├── start.sh
│   └── start_frontend.sh
├── tests/
├── .streamlit/
│   └── config.toml
├── .dockerignore
├── .env.example
├── .gitignore
├── .python-version
├── Dockerfile.frontend
├── requirements.txt
├── requirements-frontend.txt
└── README.md
```

## Local Installation

### Prerequisites

- Python 3.13.9
- MySQL Server
- Git
- Caddy for the local reverse proxy
- Retell AI account and API key
- Groq account and API key

### 1. Clone the Repository

```bash
git clone https://github.com/vivekkeskar/FraudShieldAI.git
cd FraudShieldAI
```

### 2. Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-frontend.txt
```

If dependency conflicts occur, install frontend dependencies in a
separate virtual environment, as used during local development.

### 4. Configure Environment Variables

```bash
cp .env.example .env
```

Configure the required values in the `.env` file.

```env
RETELL_API_KEY=
GROQ_API_KEY=

BACKEND_API_KEY=
JWT_SECRET_KEY=

DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=
DB_NAME=fraudshield_db

DB_SSL_CA=
DB_SSL_VERIFY_CERT=false
DB_SSL_VERIFY_IDENTITY=false

BACKEND_URL=http://127.0.0.1:8000
PUBLIC_APP_URL=http://localhost:8080
PUBLIC_LOGIN_URL=http://localhost:8080/session/login

COOKIE_SECURE=false

CHROMA_DB_PATH=data/chroma_db
DB_CONNECTION_TIMEOUT=10
EMBEDDING_BACKEND=onnx
ENABLE_BACKGROUND_WORKER=true
```

Generate independent secure values for backend authentication
and JWT signing.

```bash
python -c "import secrets; print(secrets.token_hex(64))"
```

Run the command separately for each secret.

Never commit the populated `.env` file.

### 5. Prepare MySQL

Create a local database using MySQL.

```sql
CREATE DATABASE IF NOT EXISTS fraudshield_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

Initialize the required database tables:

```bash
python -m backend.database.schema
```

The initialization module creates and verifies all eight
required database tables.

Create the initial administrator account:

```bash
python -m backend.database.create_admin
```

Provide the requested full name, email address, and a secure
password containing at least 12 characters.

Ensure the environment variables point to the intended local
database before running these commands.

### 6. Initialize the Knowledge Base

```bash
python -m backend.rag.ingest
```

### 7. Start the Backend

```bash
python -m uvicorn backend.main:app \
  --host 127.0.0.1 \
  --port 8000
```

Backend URL:

```text
http://127.0.0.1:8000
```

### 8. Start the Session Gateway

Open another terminal and activate the appropriate environment.

```bash
python -m uvicorn frontend.session_gateway:app \
  --host 127.0.0.1 \
  --port 8001
```

### 9. Start Streamlit

Open another terminal.

```bash
python -m streamlit run frontend/app.py \
  --server.address 127.0.0.1 \
  --server.port 8501
```

### 10. Start the Local Reverse Proxy

```bash
caddy run --config deployment/Caddyfile.local
```

Open the application at:

```text
http://localhost:8080
```

Authenticate using an administrator or authorized Analyst account.

### 11. Configure Retell AI

- Create a voice agent in Retell AI.
- Configure the supported conversation languages.
- Use the version-controlled voice agent prompt.
- Configure the required post-call extraction fields.
- Configure the Retell webhook endpoint.
- Ensure webhook signing credentials match the backend configuration.
- Publish the configured agent.

Cloud webhook URL:

```text
https://fraudshieldai-yetd.onrender.com/api/webhooks/retell
```

Use synthetic incident information for all demonstrations.

## Testing and Validation

FraudShield uses Pytest to validate important backend behavior.

### Latest Recorded Automated Test Result

| Metric | Result |
|---|---:|
| Tests Passed | 85 |
| Tests Failed | 0 |
| Execution Time | 64.96 seconds |

The recorded suite was executed before the latest voice-prompt-only
update.

### Test Coverage Areas

- Authentication.
- Webhook signature verification.
- Atomic webhook processing.
- Webhook concurrency.
- Webhook recovery.
- Investigation concurrency.
- Direct investigation ownership.
- Escalation protection.
- Retry protection.
- Long-running worker heartbeats.
- Worker result protection.
- Worker shutdown.

### Run Tests

Create a separate test database before running database-dependent tests.

```sql
CREATE DATABASE IF NOT EXISTS fraudshield_test_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

Initialize the separate test database schema:

```bash
DB_HOST=localhost DB_NAME=fraudshield_test_db python -m backend.database.schema
```

Use local test credentials and verify the database configuration
before running the test suite.

```bash
JWT_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(64))')" \
DB_HOST=localhost \
DB_NAME=fraudshield_test_db \
EMBEDDING_BACKEND=onnx \
ENABLE_BACKGROUND_WORKER=false \
python -m pytest tests -q
```

Never run destructive or database-dependent tests against the
deployed demonstration database.

### Integration Validation

| Validation | Recorded Status |
|---|---|
| Retell voice conversation | Verified |
| Signed webhook processing | Verified |
| Cloud database connectivity | Verified |
| Background investigation | Verified |
| Dashboard call visibility | Verified |
| Investigation result visibility | Verified |
| Simulated complaint registration | Verified |
| Escalation record creation | Verified |
| Conversation evaluation | Verified |
| Local login and logout | Verified |
| Local login rate limiting | Verified |
| Cloud unauthorized access rejection | Verified |
| Cloud login rate limiting | Verified on backend and frontend |
| Optimized voice prompt regression | Pending |

## Performance Optimization

The application includes optimizations targeting resource-constrained
cloud environments.

### Implemented Optimizations

- ONNX-based embedding inference.
- Cached embedding initialization.
- Database connection pooling.
- Reduced dashboard database queries.
- Optimized authentication flow.
- Separate frontend dependency requirements.
- Embedded background investigation worker.
- Frontend service readiness checks.
- Concurrent login protection.

### Observed API Performance

Five protected dashboard endpoints were measured before and after
backend optimization.

| Measurement | Observed Time |
|---|---:|
| Earlier baseline | 29.19 seconds |
| Optimized observation | 12.97 seconds |
| Observed reduction | Approximately 55.6% |

These measurements are indicative development observations,
not controlled production benchmarks.

Network conditions, service warm-up, and HTTP connection reuse
may influence the results.

## Deployment

FraudShield is deployed using separate Render services.

### Live Services

| Service | URL |
|---|---|
| Frontend Dashboard | https://fraudshieldai-1-cgnw.onrender.com |
| Backend API | https://fraudshieldai-yetd.onrender.com |
| API Documentation | https://fraudshieldai-yetd.onrender.com/docs |
| Health Check | https://fraudshieldai-yetd.onrender.com/health |

### Deployment Architecture

```mermaid
flowchart TD
    U[Browser] --> F[Render Frontend Service]
    F --> C[Caddy Reverse Proxy]
    C --> S[Streamlit]
    C --> G[Session Gateway]

    S --> B[Render Backend Service]
    R[Retell AI] --> B

    B --> API[FastAPI]
    API --> W[Embedded Worker]
    W --> L[Groq LLM]
    W --> V[(ChromaDB)]

    API --> DB[(Cloud MySQL)]
    G --> DB
```

### Backend Deployment

- Python-based Render service.
- Build script: `scripts/build.sh`
- Start script: `scripts/start.sh`
- FastAPI and embedded investigation worker.
- Build-time knowledge base initialization.

### Frontend Deployment

- Docker-based Render service.
- Docker configuration: `Dockerfile.frontend`
- Startup script: `scripts/start_frontend.sh`
- Streamlit dashboard.
- FastAPI session gateway.
- Caddy reverse proxy.
- Service readiness checks.

### Deployment Notes

The demonstration uses resource-constrained cloud services.
Inactive services may require additional startup time.

Dashboard access requires authorized credentials.
Administrative credentials are intentionally not published.

Service availability and free-tier limits depend on the
respective hosting and API providers.

## Demonstration Scenario

A customer reports a simulated unauthorized UPI transaction
of INR 25,000 that occurred approximately 15 minutes earlier.

### Recorded Workflow

1. The customer reports the incident through Retell AI.
2. The voice agent provides immediate safety guidance.
3. Retell sends call information to the deployed backend.
4. The background worker processes the investigation.
5. The incident is classified as UPI Fraud.
6. The investigation receives a High risk classification.
7. A human review request is recorded.
8. An authorized dashboard user registers a simulated complaint.
9. The application generates a simulated complaint reference.
10. The conversation is evaluated for quality.

### Recorded Evaluation

| Dimension | Score |
|---|---:|
| Overall Conversation Score | 78.8 / 100 |
| Context Retention | 60 / 100 |
| Fraud Understanding | 80 / 100 |
| Safety Compliance | 85 / 100 |
| Privacy Protection | 95 / 100 |

The evaluation identified opportunities to improve context
acknowledgment, empathy, and unnecessary repetition.

Manual transcript review also identified unsupported statements
about system availability and human assistance that were not
flagged by the automated hallucination indicator.

These findings informed the optimized voice prompt.

The updated prompt has not yet been independently validated
through another live call.

## Limitations

FraudShield is a technical demonstration rather than an
official banking or fraud investigation service.

Current limitations include:

- Complaint registration is simulated.
- No real banking system integration.
- No direct human call transfer.
- No guaranteed callback execution.
- AI-generated risk assessments require human review.
- Automated conversation evaluation may miss unsupported claims.
- Sensitive information sanitization is not exhaustive.
- Login rate limiting is process-local.
- Cloud cold starts may increase response times.
- Live voice testing has primarily focused on UPI fraud scenarios.
- Optimized voice prompt regression testing remains pending.
- External API usage depends on available provider credits.

The application has not undergone a formal security,
privacy, regulatory, or production-readiness audit.

## Future Enhancements

Potential future development areas include:

- Expanded multilingual conversation support.
- Additional fraud scenario regression tests.
- Improved multilingual privacy sanitization.
- Stronger hallucination evaluation.
- Distributed login rate limiting.
- Expanded operational monitoring.
- Improved investigation recovery and observability.
- Formal security and performance testing.

Any integration with real financial institutions would require
appropriate authorization, security reviews, regulatory compliance,
and operational safeguards.

## Author

**Vivek Keskar**

Computer Engineering Undergraduate

Vidya Pratishthan's Kamalnayan Bajaj Institute of Engineering
and Technology, Baramati.

Interests:

- Artificial Intelligence
- Generative AI
- Agentic AI
- Backend Engineering
- Full Stack Development

GitHub: [vivekkeskar](https://github.com/vivekkeskar)

## Disclaimer

FraudShield Voice AI is developed for educational,
research, and portfolio demonstration purposes.

It does not represent any bank, financial institution,
government authority, or official fraud reporting service.

All complaint registrations and escalation records generated
by this application are simulated.

For actual banking fraud, contact the relevant bank through
its official channels.

For financial cyber fraud in India, official reporting channels
include helpline 1930 and https://cybercrime.gov.in.

---

<div align="center">

**FraudShield Voice AI**

Conversational Intelligence. Structured Investigation. Responsible Assistance.

Developed by Vivek Keskar

</div>
