# DocuFlow AI

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-4169E1?logo=postgresql&logoColor=white)
![Celery](https://img.shields.io/badge/Celery-Redis-37814A?logo=celery&logoColor=white)
![mypy](https://img.shields.io/badge/mypy-strict-2A6DB2)
![ruff](https://img.shields.io/badge/lint-ruff-D7FF64)
![Status](https://img.shields.io/badge/status-in%20development-orange)

**Multi-tenant B2B backend for processing Polish invoices and contracts with AI.**

A company uploads PDF documents. DocuFlow AI stores them, processes them in the background, extracts structured data with an LLM (NIP, VAT rates, amounts, dates), finds anomalies such as `net + VAT ≠ gross`, and makes all documents searchable, including a chat that answers questions with citations to the document and page.

> **Project status:** the core backend is done: auth, multi-tenancy, file storage, the async processing pipeline and the invoice domain. LLM extraction, hybrid search and RAG chat are in progress. Each feature below is marked **done** or **planned**, so you can see what works today.

---

## Table of contents

- [The problem](#the-problem)
- [What is done](#what-is-done)
- [Architecture](#architecture)
- [Engineering decisions](#engineering-decisions)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [API](#api)
- [Database](#database)
- [Roadmap](#roadmap)
- [Author](#author)

---

## The problem

Accounting offices (*biura rachunkowe*) and finance teams in Polish companies receive a lot of documents in PDF: invoices from foreign suppliers, scans, contracts and archives. KSeF covers structured e-invoices, but these PDFs still have to be processed. People retype data from them into ERP systems by hand, check the totals by hand and search old contracts by file name.

DocuFlow AI automates this:

1. **Extract**: turn a PDF into validated, structured data (seller, buyer, NIP, line items, VAT, totals).
2. **Check**: find problems before an accountant does, such as wrong totals, an unusual VAT rate, a missing NIP or a due date before the issue date.
3. **Find**: search by meaning, not only by keywords, and ask questions like *"What is the termination period in our contract with X?"* to get an answer with a link to the page.

---

## What is done

| Area | What works | Status |
|---|---|---|
| **Auth** | Registration, login, JWT, password hashing (bcrypt) | ✅ done |
| **Multi-tenancy** | Organizations, memberships, strict data isolation: a user only sees the data of their own organizations | ✅ done |
| **File storage** | PDF upload to S3 / MinIO, validation (type, size, empty file), metadata in PostgreSQL | ✅ done |
| **Async pipeline** | Celery + Redis, `202 Accepted`, document statuses (`uploaded → processing → done / failed`), idempotent tasks, `acks_late` | ✅ done |
| **PDF parsing** | Text extracted per page with PyMuPDF and stored in `document_pages` | ✅ done |
| **Invoice domain** | Pydantic invoice schema (`Decimal` for money) and anomaly checks for Polish invoices | ✅ done |
| **LLM extraction** | Structured Outputs, retry with backoff, classification (invoice / contract / other), token cost | 🚧 planned |
| **Semantic search** | Chunking, embeddings, pgvector with an HNSW index | 🚧 planned |
| **Hybrid search** | Full-text + vector search merged with Reciprocal Rank Fusion | 🚧 planned |
| **RAG chat** | SSE streaming, citations to document and page, chat history | 🚧 planned |
| **RBAC & sessions** | admin / accountant / viewer roles, refresh-token rotation, rate limiting | 🚧 planned |
| **Observability & CI** | structlog + Correlation ID, Prometheus + Grafana, GitHub Actions | 🚧 planned |

### Anomaly checks (already implemented)

| Code | Rule |
|---|---|
| `totals_mismatch` | `net + VAT ≠ gross`, with a tolerance of 0.02 PLN for rounding |
| `line_items_mismatch` | The sum of line items does not match the net amount |
| `unusual_vat_rate` | VAT rate is not one of the Polish rates: 23%, 8%, 5%, 0% |
| `missing_seller_tax_id` | Seller NIP not found |
| `missing_total` | Gross amount not found |
| `negative_amount` | Negative amount (possibly a credit note, *faktura korygująca*) |
| `due_before_issue` | Due date is before the issue date |

---

## Architecture

```mermaid
flowchart LR
    Client([Client]) -->|REST / SSE| API[FastAPI]
    API -->|files| S3[(S3 / MinIO)]
    API -->|metadata, search| PG[(PostgreSQL + pgvector)]
    API -->|enqueue| Redis[(Redis)]
    API -->|sessions, rate limits| Redis
    Redis -->|tasks| Worker[Celery Worker]
    Beat[Celery Beat] -->|stuck documents| Redis
    Worker -->|download PDF| S3
    Worker -->|extraction, embeddings| LLM[LLM API]
    Worker -->|pages, data, chunks| PG
    API -->|chat answers| LLM
    Prometheus[Prometheus] -->|scrape /metrics| API
    Prometheus -->|scrape| Worker
    Grafana[Grafana] --> Prometheus
```

### Document processing pipeline

```mermaid
flowchart LR
    A[Upload PDF] --> B[uploaded]
    B --> C[processing]
    C --> D[Extract text per page]
    D --> E[Classify & extract via LLM]
    E --> F[Anomaly checks]
    F --> G[Chunk & embed]
    G --> H[done]
    C -.error.-> X[failed]
```

### Project structure

Layered architecture in the spirit of Clean Architecture: the domain does not import FastAPI, SQLAlchemy or boto3. Infrastructure is plugged in through `Protocol` interfaces and injected with FastAPI dependencies.

```
src/docuflow/
├── api/              # HTTP layer: routers, schemas, dependencies (DI)
├── core/             # settings, async DB session, security (JWT, hashing)
├── domain/           # models, invoice schema, anomaly rules, exceptions, protocols
│   └── storage/      # StorageProtocol → S3Storage | InMemoryStorage (tests)
├── infrastructure/   # PDF parsing, LLM clients, cache
├── repositories/     # data access, SQLAlchemy 2.0 async
├── services/         # use cases: auth, organizations, documents, processing
└── worker/           # Celery app, queue adapter, tasks
```

---

## Engineering decisions

**Why the upload returns `202 Accepted`.** Parsing a PDF and calling an LLM can take tens of seconds. The API only saves the file, creates a record and puts a task in the queue. The client then polls the document status. This keeps the API fast and lets the workers scale on their own.

**Idempotent tasks + `acks_late`.** A task is acknowledged only after it finishes, so a worker crash does not lose the document. Because the task can then run twice, processing is idempotent: running it again on the same document gives the same result and does not create duplicates.

**Multi-tenancy at the data-access level.** Every query for documents is filtered by `organization_id`, which comes from the user's membership and is never trusted from the request body. Later, chunks for vector search will also store `organization_id`, so search can never return another company's data.

**Protocols instead of concrete classes.** `StorageProtocol` and `InvoiceExtractor` are `typing.Protocol` interfaces. Tests use in-memory storage and a stub extractor, so they run without S3 or a paid LLM API. Switching the LLM provider means changing one class.

**`Decimal`, not `float`, for money.** All amounts are `Decimal`. The totals check allows a 0.02 PLN tolerance, because rounding by a few grosze per line is normal on real invoices.

**Planned: hybrid search with RRF.** Vector search alone misses exact tokens such as invoice numbers or NIP. Full-text search alone misses synonyms. Reciprocal Rank Fusion combines both rankings without having to tune score weights.

**Planned: retries only where they help.** LLM calls will be retried with exponential backoff and jitter for `429`, `5xx` and timeouts. A `400` is a bug in the request, so it fails at once instead of wasting tokens.

---

## Tech stack

| Layer | Technologies |
|---|---|
| **Language** | Python 3.13, full type hints, mypy `strict` |
| **API** | FastAPI, Pydantic v2, SSE *(planned)* |
| **Database** | PostgreSQL 16, SQLAlchemy 2.0 (async), asyncpg, Alembic, pgvector |
| **Async processing** | Celery, Redis, Celery Beat *(planned)* |
| **Storage** | S3-compatible storage (MinIO locally), aioboto3 |
| **AI** | PyMuPDF; OpenAI-compatible API: Structured Outputs, embeddings *(planned)* |
| **Security** | JWT, bcrypt; refresh tokens, RBAC, rate limiting *(planned)* |
| **Quality** | pytest, pytest-asyncio, httpx, ruff, mypy |
| **DevOps** | Docker Compose, uv; GitHub Actions, Prometheus, Grafana, structlog *(planned)* |

---

## Getting started

**Requirements:** Python 3.13, [uv](https://docs.astral.sh/uv/), Docker.

```bash
# 1. Clone and install dependencies
git clone https://github.com/sanjapaduh/DocuFlowAI.git
cd DocuFlowAI
uv sync

# 2. Configure the environment
cp .env.example .env

# 3. Start PostgreSQL (pgvector), Redis and S3-compatible storage
docker compose up -d

# 4. Apply database migrations
uv run alembic upgrade head

# 5. Run the API and the worker (in two terminals)
uv run uvicorn docuflow.main:app --reload
uv run celery -A docuflow.worker.celery_app worker --loglevel=info
```

| Service | URL |
|---|---|
| API docs (Swagger) | http://localhost:8000/docs |
| Storage console | http://localhost:9001 |

### Tests and code quality

```bash
uv run pytest          # tests
uv run ruff check .    # linter
uv run mypy            # strict type checking
```

### Environment variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL URL (`postgresql+asyncpg://...`) |
| `SECRET_KEY` | Secret for signing JWT tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime |
| `REDIS_URL` | Redis (Celery broker) |
| `S3_ENDPOINT_URL`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET`, `S3_REGION` | S3 / MinIO |
| `MAX_UPLOAD_BYTES` | Maximum upload size |
| `OPENAI_API_KEY`, `LLM_MODEL`, `EMBEDDING_MODEL`, `LLM_MAX_INPUT_CHARS` | LLM settings *(planned)* |
| `REFRESH_TOKEN_EXPIRE_DAYS`, `LOG_LEVEL` | *(planned)* |

---

## API

Full interactive docs: `/docs` (Swagger UI). Endpoints marked 🚧 are planned.

<details>
<summary><b>Auth</b></summary>

```
POST   /auth/register
POST   /auth/login
GET    /auth/me
POST   /auth/refresh                                      🚧
POST   /auth/logout                                       🚧
```
</details>

<details>
<summary><b>Organizations</b></summary>

```
POST   /organizations
GET    /organizations
GET    /organizations/{org_id}
GET    /organizations/{org_id}/members                    🚧
POST   /organizations/{org_id}/members                    🚧 admin
PATCH  /organizations/{org_id}/members/{user_id}          🚧 admin
DELETE /organizations/{org_id}/members/{user_id}          🚧 admin
```
</details>

<details>
<summary><b>Documents</b></summary>

```
POST   /organizations/{org_id}/documents                  → 202 Accepted
GET    /organizations/{org_id}/documents
GET    /organizations/{org_id}/documents/{id}
GET    /organizations/{org_id}/documents/{id}/pages       🚧
POST   /organizations/{org_id}/documents/{id}/reprocess   🚧
DELETE /organizations/{org_id}/documents/{id}             🚧
```
</details>

<details>
<summary><b>Search & Chat</b> 🚧</summary>

```
GET    /organizations/{org_id}/search?q=...
POST   /organizations/{org_id}/chat/ask                   (SSE stream)
GET    /organizations/{org_id}/chat/sessions
GET    /organizations/{org_id}/chat/sessions/{id}
```
</details>

<details>
<summary><b>Ops</b></summary>

```
GET    /health
GET    /health/db
GET    /metrics                                           🚧
```
</details>

---

## Database

| Table | Purpose | Status |
|---|---|---|
| `users` | Users | ✅ |
| `organizations` | Companies (tenants) | ✅ |
| `memberships` | User ↔ organization, with a role | ✅ |
| `documents` | Metadata, status, type, extracted data (JSONB), anomalies, token usage | ✅ |
| `document_pages` | Text of each page | ✅ |
| `invitations` | Invitations to an organization | 🚧 |
| `chunks` | Text fragments: `vector` (HNSW), `tsvector` (GIN), page, `organization_id` | 🚧 |
| `chat_sessions` / `chat_messages` | Chat history with citations | 🚧 |

Files live in S3. Refresh sessions and rate limits will live in Redis.

---

## Roadmap

- [x] **0 · Foundation**: FastAPI, pydantic-settings, Docker Compose, Alembic, pytest
- [x] **1 · Auth & multi-tenancy**: JWT, organizations, memberships, data isolation
- [x] **2 · File storage**: S3 / MinIO, `StorageProtocol` with two implementations
- [x] **3 · Background processing**: Celery + Redis, statuses, idempotent tasks
- [x] **4A · Invoice domain**: text per page, invoice schema, anomaly checks
- [ ] **4B · LLM extraction**
- [ ] **5 · Embeddings & vector search**
- [ ] **6 · Hybrid search (RRF)**
- [ ] **7 · RAG chat with SSE and citations**
- [ ] **8 · RBAC, refresh tokens, rate limiting**
- [ ] **9 · Production readiness**

<details>
<summary><b>Details of the planned stages</b></summary>

#### 4B · LLM extraction
- OpenAI API client, compatible with any OpenAI-compatible provider.
- Structured Outputs: the LLM returns JSON that strictly follows the `InvoiceData` schema.
- Prompt for Polish invoices: NIP, VAT rates, Polish date and amount formats.
- Retry with exponential backoff and jitter for `429`, `5xx` and timeouts; no retry for `400`.
- Limit on the length of the text sent to the LLM.
- Classification: `invoice` / `contract` / `other`. Contracts have their own schema: parties, subject, term, amount, termination conditions.
- Token usage and processing cost for each document.

#### 5 · Embeddings & vector search
- Chunking with overlap; each chunk keeps its page number.
- Embeddings (`text-embedding-3-small` class model) as a step of the Celery pipeline.
- `chunks` table with a pgvector column and an HNSW index; `organization_id` on every chunk.

#### 6 · Hybrid search
- PostgreSQL full-text search (`tsvector`, GIN) + cosine similarity search.
- Reciprocal Rank Fusion; results link to the document and page.
- Filters: document type, date, counterparty.

#### 7 · RAG chat
- `POST /chat/ask`: hybrid search → prompt with the found fragments → LLM answer.
- Token streaming over Server-Sent Events.
- Citations to the document and page; chat history in the database.
- Says "not found in the documents" when nothing relevant is found, instead of guessing.

#### 8 · Security & roles
- RBAC with a `require_role(...)` dependency: **viewer** (read and chat), **accountant** (upload and process), **admin** (manage members).
- Invitations, role changes, member removal.
- Access + refresh tokens, sessions in Redis, refresh-token rotation, logout, revoke all sessions.
- Delete a document (S3 + database); reprocess a failed document.
- Rate limiting for chat and upload.

#### 9 · Production readiness
- GitHub Actions: ruff, mypy, pytest with PostgreSQL in CI, Docker image build.
- structlog JSON logs with `request_id` passed from FastAPI to Celery through task headers.
- Prometheus + Grafana: API latency, queue length, processing time, errors, LLM token usage; dashboard stored in the repository.
- Celery Beat job that picks up stuck documents; transactional outbox as an advanced option.
- Healthchecks for all services, graceful worker shutdown, pre-commit hooks.
- Final Docker Compose: `app`, `worker`, `beat`, `db`, `redis`, `minio`, `prometheus`, `grafana`.

</details>

---

## Author

**Oleksandr**. Python Backend Developer

<!-- Add your links: -->
<!-- [LinkedIn](https://www.linkedin.com/in/...) · [GitHub](https://github.com/sanjapaduh) · email -->
