# Contractor Dossier API

Backend for Colombian legal contractor document management, extraction, and contract generation aligned with **SECOP II** public procurement workflows.

## Overview

This system manages the full lifecycle of contractor hiring for Colombian public entities:

1. **Contractor Registry** — Store contractor personal data, work experience, and recurring declarations
2. **Document Management** — Upload, version, tag, and track expiration of legal documents (cedula, RUT, certifications, etc.)
3. **AI Extraction** — Automatically classify and extract structured data from uploaded documents using Claude
4. **Contract Workflow** — Generate pre-contractual and contractual documents following a dependency-driven workflow
5. **Alerts** — Track document expiration with configurable urgency thresholds

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                          FastAPI Application                        │
├──────────┬──────────┬──────────┬──────────┬──────────┬─────────────┤
│Contractor│ Document │Extraction│ Contract │   Tag    │    Alert    │
│  Routes  │  Routes  │  Routes  │  Routes  │  Routes  │   Routes    │
├──────────┴──────────┴──────────┴──────────┴──────────┴─────────────┤
│                        Service Layer                                │
├──────────┬──────────┬──────────┬──────────┬──────────┬─────────────┤
│Contractor│ Document │Extraction│ Contract │   Tag    │    Alert    │
│ Service  │ Service  │ Service  │ Service  │ Service  │   Service   │
├──────────┴──────────┴──────────┴──────────┴──────────┴─────────────┤
│                    Parsing Pipeline          Generation Pipeline    │
│              ┌──────────────────────┐   ┌────────────────────────┐ │
│              │  Text Extractor      │   │  Claude Generator      │ │
│              │  Claude Classifier   │   │  DOCX Engine           │ │
│              │  Document Detector   │   │  Template Renderer     │ │
│              │  PDF Splitter        │   │                        │ │
│              └──────────────────────┘   └────────────────────────┘ │
├────────────────────────────────┬────────────────────────────────────┤
│       SQLAlchemy 2.0 (async)  │         Storage Abstraction        │
│       PostgreSQL / SQLite     │       Local FS / S3 (future)       │
└────────────────────────────────┴────────────────────────────────────┘
```

---

## Data Model

```
┌──────────────┐       ┌──────────────────┐       ┌──────────────────┐
│  Contractor  │──1:N──│    Document       │──1:N──│ DocumentVersion  │
│              │       │                  │       │                  │
│ cedula_number│       │ document_type    │       │ version_number   │
│ first_name   │       │ title            │       │ file_path        │
│ last_name    │       │ expires_at       │       │ file_hash (SHA)  │
│ email        │       │ current_version  │       │ extracted_text   │
│ profession   │       │ bundle_id (opt)  │       │ page_count       │
│ specializ.   │       └────────┬─────────┘       └──────────────────┘
└──────┬───────┘                │
       │                        │ 1:N
       │               ┌────────┴─────────┐
       │               │   Extraction     │──1:N──┌──────────────────┐
       │               │                  │       │ ExtractionField  │
       │               │ status           │       │                  │
       │               │ extraction_type  │       │ field_name       │
       │               │ confidence_score │       │ field_value      │
       │               │ claude_model     │       │ confidence       │
       │               │ tokens (in/out)  │       │ normalized_value │
       │               └────────┬─────────┘       └──────────────────┘
       │                        │ 1:N
       │               ┌────────┴─────────┐
       │               │ ExtractionIndex  │
       │               │                  │
       │               │ index_type       │
       │               │ index_value      │
       │               │ entity_name      │
       │               │ index_year       │
       │               └──────────────────┘
       │
       ├──1:N──┌──────────────────┐
       │       │ WorkExperience   │
       │       │                  │
       │       │ entity_name      │
       │       │ position_title   │
       │       │ contract_value   │
       │       │ start/end_date   │
       │       └──────────────────┘
       │
       ├──1:N──┌──────────────────┐
       │       │ RecurringDecl.   │
       │       │                  │
       │       │ declaration_type │
       │       │ name             │
       │       │ template_data    │
       │       └──────────────────┘
       │
       ├──1:N──┌──────────────────┐       ┌──────────────────┐
       │       │    Contract      │──1:N──│ ContractDocument  │
       │       │                  │       │                  │
       │       │ objeto           │       │ contract_doc_type│
       │       │ valor_total      │       │ generation_method│
       │       │ plazo_meses      │       │ generation_status│
       │       │ phase            │       │ document_id (FK) │
       │       │ status           │       │ claude_model     │
       │       └──────────────────┘       └──────────────────┘
       │
       └──1:N──┌──────────────────┐
               │  UploadBundle    │──1:N── Document
               │                  │
               │ original_filename│
               │ page_count       │
               │ docs_detected    │
               │ detection_result │
               └──────────────────┘

  ┌──────────────────┐
  │  DocumentTag     │
  │                  │
  │ tag_name         │   ◄── Document ──1:N── DocumentTag
  │ tag_category     │
  │ is_auto_tagged   │
  └──────────────────┘
```

---

## Contract Workflow

The contract generation follows a strict dependency graph. Documents can only be generated when their prerequisites are complete:

```
                    ┌───────────────────────────┐
                    │  requerimiento_tecnico     │  (static template)
                    │  [No dependencies]         │
                    └─────────┬─────────┬────────┘
                              │         │
                 ┌────────────┘         └────────────┐
                 ▼                                   ▼
    ┌────────────────────┐              ┌────────────────────────┐
    │  solicitud_cdp     │              │  estudios_previos      │
    │  (static template) │              │  (Claude AI)           │
    └────────┬───────────┘              └────────────┬───────────┘
             │                                       │
             │                          ┌────────────┴───────────┐
             │                          ▼                        │
             │             ┌────────────────────────┐            │
             │             │  estudios_sector       │            │
             │             │  (uploaded)            │            │
             │             └────────────┬───────────┘            │
             │                          │                        │
             │    ┌─────────────────────┘                        │
             │    │    ┌────────────────────────────────┐        │
             │    │    │  certificado_inexistencia      │◄───────┘
             │    │    │  (Claude AI)                   │
             │    │    └────────────────┬───────────────┘
             │    │                     │
             ▼    ▼                     ▼
    ┌─────────────────────────────────────────────────┐
    │  invitacion                                     │
    │  (static template)                              │
    │  [Requires: all 5 pre-contractual docs]         │
    └──────────────────────┬──────────────────────────┘
                           │
             ══════════════╪══════════════════
             PHASE ADVANCE │ pre_contractual → contractual
             ══════════════╪══════════════════
                           │
                           ▼
              ┌────────────────────────┐
              │  certificado_idoneidad │
              │  (Claude AI)           │
              └────────────┬───────────┘
                           │
                           ▼
              ┌────────────────────────┐
              │  minuta                │
              │  (Claude AI)           │
              │  [Final contract]      │
              └────────────────────────┘
```

### Status Progression

```
draft → requerimiento → cdp_solicitado → estudios_previos → estudios_sector
    → inexistencia → invitacion → hoja_vida → idoneidad → minuta → firmado
```

Status only advances forward, never backward.

---

## Document Extraction Pipeline

When a document is uploaded, the AI extraction pipeline processes it:

```
  ┌─────────────┐
  │ Upload File  │
  │ (PDF/DOCX)   │
  └──────┬───────┘
         │
         ▼
  ┌─────────────────┐     PyMuPDF (PDF)
  │  Text Extractor  │◄── python-docx (DOCX)
  │  Extract raw text│
  └──────┬───────────┘
         │
         ▼
  ┌──────────────────┐     Claude API
  │  Classify Type    │◄── CLASSIFICATION_PROMPT
  │  (if unknown)     │
  └──────┬───────────┘
         │ DocumentType
         ▼
  ┌──────────────────┐     Claude API + type-specific prompt
  │  Extract Fields   │◄── Pydantic schema validation
  │  Structured data  │
  └──────┬───────────┘
         │
         ├──▶ Save ExtractionFields
         │
         ├──▶ Build ExtractionIndex (searchable entities)
         │
         ├──▶ Auto-populate WorkExperience (if certificacion_laboral)
         │
         └──▶ Emit extraction_completed event
```

### Supported Document Types

| Type | Extraction Schema | Auto-Tags |
|------|------------------|-----------|
| `cedula` | Name, number, DOB, blood type | identificacion, persona_natural |
| `rut` | NIT, economic activities, tax regime | tributario, identificacion_fiscal |
| `certificacion_laboral` | Entity, position, dates, contract value | experiencia, laboral |
| `hoja_de_vida` | Education, experience, specializations | perfil, experiencia |
| `certificacion_educativa` | — (generic) | educacion, formacion |
| `antecedentes_*` | — (generic) | antecedentes, legal |
| Other types | Generic extraction | Varies |

### Bulk Upload

For multi-document PDFs, the bulk pipeline:

```
  ┌──────────────────┐
  │ Upload bulk PDF   │  POST /contractors/{id}/documents/bulk
  └──────┬───────────┘
         │ (202 Accepted)
         ▼
  ┌──────────────────┐
  │ Extract per-page  │  PyMuPDF → list[str]
  │ text              │
  └──────┬───────────┘
         ▼
  ┌──────────────────┐
  │ Detect documents  │  Claude detects boundaries + types
  │ (Claude API)      │  Returns: [{type, title, pages}]
  └──────┬───────────┘
         ▼
  ┌──────────────────┐
  │ For each detected │  Split PDF → Create Document
  │ document:         │  → Create Version → Auto-tag
  │   Split + Store   │  → Run Extraction Pipeline
  └──────────────────┘
```

---

## Alert System

Documents with expiration dates are tracked with configurable urgency levels:

```
  ┌─────────────────────────────────────────────────────────────┐
  │                     ALERT THRESHOLDS                        │
  ├─────────┬──────────┬──────────┬──────────┬─────────────────┤
  │ EXPIRED │  URGENT  │ WARNING  │ UPCOMING │     NONE        │
  │  < 0d   │  ≤ 1d    │  ≤ 7d    │  ≤ 30d   │    > 30d        │
  └─────────┴──────────┴──────────┴──────────┴─────────────────┘

  Default expiration periods:
    Antecedentes (discipl./fiscal/judicial) ─── 90 days
    Certificacion bancaria ──────────────────── 30 days
    Examen medico / poliza / declaracion ────── 365 days
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Framework | FastAPI (async) |
| Database | PostgreSQL (asyncpg) / SQLite (aiosqlite for tests) |
| ORM | SQLAlchemy 2.0 (async) |
| Migrations | Alembic |
| Validation | Pydantic v2 |
| AI | Anthropic Claude API (Sonnet) |
| PDF | PyMuPDF |
| DOCX | python-docx, docxtpl (templates) |
| Auth | API key (X-API-Key header) |
| Python | 3.13 (pyenv) |

---

## Project Structure

```
app/
├── main.py                 # FastAPI app, CORS, lifespan
├── config.py               # Pydantic Settings (env vars)
├── database.py             # Async engine + session factory
├── dependencies.py         # DB session + API key auth
├── exceptions.py           # Custom error hierarchy
├── api/
│   ├── router.py           # Aggregates all v1 routers
│   └── v1/
│       ├── health.py       # GET /api/v1/health
│       ├── contractors.py  # Contractor CRUD + experiences + declarations
│       ├── documents.py    # Upload, versioning, bundles
│       ├── extractions.py  # Trigger, approve, search
│       ├── contracts.py    # Contract CRUD + document generation
│       └── tags.py         # Document tagging
├── models/
│   ├── base.py             # GUID, StringArray, JSONType (cross-DB)
│   ├── contractor.py       # Contractor, WorkExperience, RecurringDeclaration
│   ├── document.py         # Document, DocumentVersion, DocumentTag, UploadBundle
│   ├── extraction.py       # Extraction, ExtractionField, ExtractionIndex
│   └── contract.py         # Contract, ContractDocument
├── schemas/                # Pydantic request/response models
├── services/               # Business logic layer
├── core/
│   ├── enums.py            # StrEnum definitions
│   ├── constants.py        # Expiration rules, auto-tags, MIME types
│   ├── events.py           # Async EventBus (pub/sub)
│   └── contract_config.py  # Dependency graph, status order, gen methods
├── parsing/
│   ├── pipeline.py         # Extraction orchestrator
│   ├── claude_extractor.py # Classify + extract via Claude
│   ├── text_extractor.py   # PDF/DOCX → text
│   ├── document_detector.py# Bulk PDF document detection
│   ├── pdf_splitter.py     # Split PDFs by page range
│   ├── bulk_pipeline.py    # Bulk upload background task
│   ├── schemas.py          # Cedula, RUT, Certificacion extraction schemas
│   └── prompts/            # Claude prompt templates
└── generation/
    ├── pipeline.py         # Contract doc generation orchestrator
    ├── engine.py           # DOCX rendering (template + text-based)
    ├── claude_generator.py # AI document generation
    └── prompts/            # estudios_previos, inexistencia, idoneidad, minuta

scripts/
└── run_pipeline.py         # End-to-end demo (real Claude API)

tests/
├── conftest.py             # SQLite test fixtures
├── factories.py            # Factory Boy test data
├── unit/                   # Contractor, document, contract tests
└── integration/            # Full pipeline tests
```

---

## API Reference

### Health
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/health` | Health check (no auth) |

### Contractors
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/contractors` | Create contractor |
| GET | `/api/v1/contractors` | List (paginated, searchable) |
| GET | `/api/v1/contractors/{id}` | Get detail |
| PATCH | `/api/v1/contractors/{id}` | Update |
| DELETE | `/api/v1/contractors/{id}` | Soft delete |

### Work Experiences
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/contractors/{id}/experiences` | Create |
| GET | `/api/v1/contractors/{id}/experiences` | List all |
| GET | `/api/v1/contractors/{id}/experiences/{eid}` | Get detail |
| PATCH | `/api/v1/contractors/{id}/experiences/{eid}` | Update |
| DELETE | `/api/v1/contractors/{id}/experiences/{eid}` | Delete |

### Recurring Declarations
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/contractors/{id}/declarations` | Create |
| GET | `/api/v1/contractors/{id}/declarations` | List all |
| GET | `/api/v1/contractors/{id}/declarations/{did}` | Get detail |
| PATCH | `/api/v1/contractors/{id}/declarations/{did}` | Update |
| DELETE | `/api/v1/contractors/{id}/declarations/{did}` | Delete |

### Documents
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/contractors/{id}/documents` | Upload document |
| POST | `/api/v1/contractors/{id}/documents/bulk` | Bulk upload (async, 202) |
| GET | `/api/v1/contractors/{id}/documents` | List (filter by type/tag/expired) |
| GET | `/api/v1/documents/{id}` | Get detail |
| PATCH | `/api/v1/documents/{id}` | Update metadata |
| DELETE | `/api/v1/documents/{id}` | Soft delete |
| POST | `/api/v1/documents/{id}/versions` | Upload new version |
| GET | `/api/v1/documents/{id}/versions` | List versions |
| GET | `/api/v1/documents/{id}/versions/{vid}/download` | Download file |

### Upload Bundles
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/contractors/{id}/bundles` | List bundles |
| GET | `/api/v1/bundles/{id}` | Bundle detail + documents |

### Extractions
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/documents/{id}/extract` | Trigger extraction |
| GET | `/api/v1/documents/{id}/extractions` | List extractions |
| GET | `/api/v1/extractions/{id}` | Extraction detail + fields |
| POST | `/api/v1/extractions/{id}/approve` | Approve + corrections |
| GET | `/api/v1/search/extractions` | Search indexed extractions |

### Alerts
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/contractors/{id}/alerts` | Contractor's expiring docs |
| GET | `/api/v1/alerts/expiring` | All expiring docs system-wide |

### Tags
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/documents/{id}/tags` | Add tag |
| GET | `/api/v1/documents/{id}/tags` | Get tags |
| DELETE | `/api/v1/documents/{id}/tags/{tid}` | Remove tag |
| GET | `/api/v1/tags` | All tags with counts |

### Contracts
| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/contracts` | Create contract |
| GET | `/api/v1/contracts` | List (filter by phase/status/year) |
| GET | `/api/v1/contracts/{id}` | Get detail |
| PATCH | `/api/v1/contracts/{id}` | Update |
| DELETE | `/api/v1/contracts/{id}` | Soft delete |
| GET | `/api/v1/contracts/{id}/status` | Workflow status + next steps |
| POST | `/api/v1/contracts/{id}/documents/{type}/generate` | Generate document |
| POST | `/api/v1/contracts/{id}/documents/{type}/attach` | Attach uploaded doc |
| POST | `/api/v1/contracts/{id}/documents/{type}/regenerate` | Regenerate |
| GET | `/api/v1/contracts/{id}/documents` | List contract documents |
| GET | `/api/v1/contracts/{id}/documents/{type}` | Get contract doc detail |
| GET | `/api/v1/contracts/{id}/documents/{type}/download` | Download |

---

## Getting Started

### Prerequisites

- Python 3.11+ (3.13 recommended)
- PostgreSQL (production) or SQLite (development/testing)
- Anthropic API key

### Installation

```bash
# Clone and enter project
cd legal

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e ".[dev]"
```

### Configuration

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/legal
ANTHROPIC_API_KEY=sk-ant-...
API_KEY=your-secret-api-key
APP_ENV=development
DEBUG=true
```

### Database Setup

```bash
# Run migrations
alembic upgrade head
```

### Run the Server

```bash
uvicorn app.main:app --reload --port 8000
```

### Run Tests

```bash
# Uses SQLite automatically — no PostgreSQL needed
pytest

# With coverage
pytest --cov=app
```

### Run the Full Pipeline Demo

```bash
# Requires ANTHROPIC_API_KEY in .env
# Uses SQLite, creates and cleans up temp DB automatically
python scripts/run_pipeline.py
```

---

## Design Patterns

- **Service Layer** — All business logic in `app/services/`, routes are thin dispatchers
- **Storage Abstraction** — `BaseStorageService` ABC allows swapping Local FS for S3
- **Cross-DB TypeDecorators** — `GUID`, `StringArray`, `JSONType` work with both PostgreSQL and SQLite
- **Soft Deletes** — `is_active` flag, no hard deletes
- **Async Event Bus** — Pub/sub in `app/core/events.py` for future extensibility
- **Lazy Relationship Loading** — `lazy="raise"` forces explicit `selectinload()` to prevent N+1 queries
- **Auto-tagging** — Documents automatically receive tags based on their type
- **Auto-expiration** — Expiration dates set automatically based on document type rules
