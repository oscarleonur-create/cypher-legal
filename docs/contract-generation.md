# Contract Generation Workflow

API documentation for the Colombian "prestacion de servicios" contract generation system. All endpoints are designed as OpenClaw agent tools.

**Base URL:** `/api/v1/contracts`
**Auth:** `X-API-Key` header required on all endpoints.

---

## Overview

The system generates legal documents for contractor service agreements in two phases:

```
PRE-CONTRACTUAL                          CONTRACTUAL
=================                        ===========

requerimiento_tecnico ──┐
                        ├─> solicitud_cdp
                        ├─> estudios_previos ──> estudios_sector ──┐
                        └─> certificado_inexistencia ──────────────┤
                                                                   │
                                    ┌──────────────────────────────┘
                                    v
                               invitacion
                                    │
                                    v
                          certificado_idoneidad
                                    │
                                    v
                                 minuta
```

### Generation Methods

| Document | Method | Description |
|---|---|---|
| `requerimiento_tecnico` | `static_template` | DOCX Jinja2 template filled with contract data |
| `solicitud_cdp` | `static_template` | DOCX Jinja2 template |
| `cdp` | `uploaded` | User uploads the actual CDP from the finance office |
| `estudios_previos` | `claude_ai` | Claude generates legal/technical justification |
| `estudios_sector` | `uploaded` | User uploads market studies |
| `certificado_inexistencia` | `claude_ai` | Claude justifies need for external personnel |
| `invitacion` | `static_template` | DOCX Jinja2 template with contractor data |
| `certificado_idoneidad` | `claude_ai` | Claude contrasts requerimiento vs contractor CV |
| `minuta` | `claude_ai` | Claude drafts the full contract (17 clauses) |

### Status Progression

Each generated/attached document advances the contract status:

```
draft -> requerimiento -> cdp_solicitado -> estudios_previos -> estudios_sector
-> inexistencia -> invitacion -> idoneidad -> minuta -> firmado
```

Phase auto-advances from `pre_contractual` to `contractual` when all 5 pre-contractual documents are complete.

---

## Endpoints

### Contract CRUD

#### Create Contract

```
POST /api/v1/contracts
```

Creates a new contract linked to an existing contractor. The contract starts in `phase: pre_contractual`, `status: draft`.

**Request body:**

```json
{
  "contractor_id": "uuid",
  "objeto": "Prestacion de servicios profesionales...",
  "descripcion_necesidad": "La entidad requiere contratar...",
  "valor_total": "50000000.00",
  "plazo_meses": 6,
  "year": 2026,
  "obligaciones": ["Supervisar obras", "Elaborar informes"],
  "perfil_requerido": "Ingeniero civil con 3 anos de experiencia",
  "valor_mensual": "8333333.33",
  "entidad_nombre": "Alcaldia Municipal",
  "entidad_nit": "800100200-1",
  "dependencia": "Secretaria de Infraestructura",
  "ordenador_nombre": "Carlos Rodriguez",
  "ordenador_cargo": "Secretario de Infraestructura",
  "rubro_presupuestal": "2.3.2.02.02.009",
  "fuente_financiacion": "inversion",
  "generation_context": {}
}
```

**Required fields:** `contractor_id`, `objeto`, `descripcion_necesidad`, `valor_total`, `plazo_meses`, `year`

**Response:** `201` with `ContractResponse`

---

#### List Contracts

```
GET /api/v1/contracts?page=1&page_size=20&contractor_id=uuid&phase=pre_contractual&status=draft&year=2026
```

All query params are optional. Returns paginated list.

---

#### Get Contract Detail

```
GET /api/v1/contracts/{contract_id}
```

Returns full contract data including `contract_documents` array.

---

#### Update Contract

```
PATCH /api/v1/contracts/{contract_id}
```

Partial update. Any field from `ContractUpdate` schema (all optional).

---

#### Delete Contract (soft)

```
DELETE /api/v1/contracts/{contract_id}
```

Sets `is_active = false`. Contract no longer appears in listings or GET.

---

### Workflow Status

#### Get Contract Status

```
GET /api/v1/contracts/{contract_id}/status
```

**This is the key endpoint for OpenClaw.** Returns everything the agent needs to decide its next action.

**Response:**

```json
{
  "id": "uuid",
  "phase": "pre_contractual",
  "status": "requerimiento",
  "documents": [
    {
      "id": "uuid",
      "contract_doc_type": "requerimiento_tecnico",
      "generation_method": "static_template",
      "generation_status": "completed",
      "processing_time_ms": 45
    }
  ],
  "next_steps": [
    "generate:solicitud_cdp",
    "generate:estudios_previos",
    "generate:certificado_inexistencia"
  ],
  "missing_documents": [
    "solicitud_cdp",
    "cdp",
    "estudios_previos",
    "estudios_sector",
    "certificado_inexistencia",
    "invitacion",
    "certificado_idoneidad",
    "minuta"
  ],
  "can_advance_to_contractual": false
}
```

**`next_steps` format:**
- `"generate:<doc_type>"` — call the generate endpoint
- `"attach:<doc_type>"` — call the attach endpoint (for uploaded doc types)

Only documents whose dependencies are all `completed` appear in `next_steps`.

---

### Document Generation

#### Generate Document

```
POST /api/v1/contracts/{contract_id}/documents/{doc_type}/generate
```

Generates a document of the specified type. Only works for `static_template` and `claude_ai` types. Returns 400 if dependencies are not met or if the document already exists.

**Path params:**
- `doc_type`: one of `requerimiento_tecnico`, `solicitud_cdp`, `estudios_previos`, `certificado_inexistencia`, `invitacion`, `certificado_idoneidad`, `minuta`

**Request body (all optional):**

```json
{
  "rubro_presupuestal": "2.3.2.02.02.009",
  "fuente_financiacion": "inversion",
  "requisitos": ["Requisito 1", "Requisito 2"],
  "additional_context": "Extra instructions for AI generation",
  "force_regenerate": false
}
```

- `rubro_presupuestal` / `fuente_financiacion`: saved to contract when provided (useful for solicitud_cdp)
- `requisitos`: passed to the invitacion template
- `additional_context`: appended to AI prompts for claude_ai documents
- `force_regenerate`: set to `true` to replace an existing document

**Response:** `201`

```json
{
  "contract_document": {
    "id": "uuid",
    "contract_id": "uuid",
    "document_id": "uuid",
    "contract_doc_type": "requerimiento_tecnico",
    "generation_method": "static_template",
    "generation_status": "completed",
    "claude_model_used": null,
    "claude_input_tokens": null,
    "claude_output_tokens": null,
    "processing_time_ms": null,
    "error_message": null
  },
  "message": "Document 'requerimiento_tecnico' generated successfully."
}
```

For AI-generated documents, `claude_model_used`, `claude_input_tokens`, `claude_output_tokens`, and `processing_time_ms` will be populated.

**Error cases:**
- `400` — missing dependencies, document already exists, or doc_type must be uploaded
- `404` — contract not found
- `500` — generation failure (Claude API error, template not found)

---

#### Regenerate Document

```
POST /api/v1/contracts/{contract_id}/documents/{doc_type}/regenerate
```

Same as generate but with `force_regenerate=true` implied. Deletes the old `ContractDocument` record and creates a new one. The generated DOCX is a new `Document` + `DocumentVersion`.

---

#### Attach Uploaded Document

```
POST /api/v1/contracts/{contract_id}/documents/{doc_type}/attach?document_id=uuid
```

Links an existing `Document` (previously uploaded via the documents API) to this contract as the specified doc type. Used for `cdp` and `estudios_sector`.

**Query param:** `document_id` — UUID of an already-uploaded document.

**Response:** `201` with `ContractDocumentResponse`

---

### Contract Documents

#### List Contract Documents

```
GET /api/v1/contracts/{contract_id}/documents
```

Returns all `ContractDocument` records for this contract, ordered by creation time.

---

#### Get Contract Document

```
GET /api/v1/contracts/{contract_id}/documents/{doc_type}
```

Returns the `ContractDocument` record for a specific doc type.

---

#### Download Document

```
GET /api/v1/contracts/{contract_id}/documents/{doc_type}/download
```

Returns the DOCX file as a binary download. Content-Type: `application/vnd.openxmlformats-officedocument.wordprocessingml.document`.

---

## Data Model

### Contract

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `contractor_id` | UUID (FK) | Link to contractors table |
| `contract_number` | String | Nullable until assigned |
| `year` | Integer | Contract year |
| `objeto` | Text | Contract object |
| `descripcion_necesidad` | Text | Need description |
| `obligaciones` | String[] | List of obligations |
| `perfil_requerido` | Text | Required professional profile |
| `valor_total` | Decimal(18,2) | Total contract value (COP) |
| `valor_mensual` | Decimal(18,2) | Monthly value |
| `plazo_meses` | Integer | Duration in months |
| `rubro_presupuestal` | String | Budget item code |
| `fuente_financiacion` | String | "inversion" or "funcionamiento" |
| `cdp_number` | String | Filled after CDP is uploaded |
| `cdp_date` | Date | CDP issue date |
| `cdp_valor` | Decimal(18,2) | CDP value |
| `phase` | String | `pre_contractual` / `contractual` / `completed` / `cancelled` |
| `status` | String | Current workflow step (see Status Progression) |
| `entidad_nombre` | String | Contracting entity name |
| `entidad_nit` | String | Entity tax ID |
| `dependencia` | String | Office/department |
| `ordenador_nombre` | String | Ordenador del gasto name |
| `ordenador_cargo` | String | Ordenador del gasto position |
| `generation_context` | JSON | Extra metadata for generation |
| `is_active` | Boolean | Soft delete flag |

### ContractDocument

Join table linking a contract to its generated/uploaded documents. Enforces one document per type per contract via `UniqueConstraint(contract_id, contract_doc_type)`.

| Field | Type | Description |
|---|---|---|
| `id` | UUID | Primary key |
| `contract_id` | UUID (FK) | Link to contracts table |
| `document_id` | UUID (FK) | Link to documents table (reuses existing Document model) |
| `contract_doc_type` | String | One of the 9 `ContractDocType` values |
| `generation_method` | String | `static_template` / `claude_ai` / `uploaded` |
| `generation_status` | String | `pending` / `generating` / `completed` / `failed` |
| `claude_model_used` | String | Model ID (for AI-generated) |
| `claude_input_tokens` | Integer | Token usage |
| `claude_output_tokens` | Integer | Token usage |
| `processing_time_ms` | Integer | Generation time |
| `error_message` | Text | Error details if failed |

---

## OpenClaw Agent Workflow

The typical agent loop:

```
1. POST /contracts                              → Create contract with user data
2. GET  /contracts/{id}/status                  → Read next_steps
3. For each step in next_steps:
   - If "generate:X"  → POST /contracts/{id}/documents/X/generate
   - If "attach:X"    → POST /contracts/{id}/documents/X/attach?document_id=Y
4. GET  /contracts/{id}/status                  → Check progress, repeat step 3
5. When can_advance_to_contractual == true, contractual docs become available
6. Continue generating until missing_documents is empty
7. GET  /contracts/{id}/documents/minuta/download → Get final contract DOCX
```

### Tool Mapping

| OpenClaw Tool Name | Endpoint |
|---|---|
| `create_contract` | `POST /contracts` |
| `list_contracts` | `GET /contracts` |
| `get_contract` | `GET /contracts/{id}` |
| `update_contract` | `PATCH /contracts/{id}` |
| `get_contract_status` | `GET /contracts/{id}/status` |
| `generate_contract_document` | `POST /contracts/{id}/documents/{doc_type}/generate` |
| `attach_contract_document` | `POST /contracts/{id}/documents/{doc_type}/attach` |
| `list_contract_documents` | `GET /contracts/{id}/documents` |
| `get_contract_document` | `GET /contracts/{id}/documents/{doc_type}` |
| `download_contract_document` | `GET /contracts/{id}/documents/{doc_type}/download` |
| `regenerate_contract_document` | `POST /contracts/{id}/documents/{doc_type}/regenerate` |

---

## Project Structure

```
app/
  core/enums.py                         # ContractPhase, ContractStatus, ContractDocType, GenerationMethod
  models/contract.py                    # Contract + ContractDocument SQLAlchemy models
  schemas/contract.py                   # Pydantic request/response schemas
  services/contract_service.py          # Business logic: CRUD, status, generation, attach
  api/v1/contracts.py                   # REST endpoint handlers
  generation/
    engine.py                           # DOCX rendering (docxtpl for templates, python-docx for AI)
    claude_generator.py                 # Claude API calls for AI document generation
    pipeline.py                         # Orchestration: deps, validation, store, status update
    prompts/
      estudios_previos.py               # Prompt builder
      certificado_inexistencia.py       # Prompt builder
      certificado_idoneidad.py          # Prompt builder
      minuta.py                         # Prompt builder
    templates/
      requerimiento_tecnico.docx        # Jinja2 DOCX template
      solicitud_cdp.docx               # Jinja2 DOCX template
      invitacion.docx                   # Jinja2 DOCX template
  exceptions.py                         # GenerationError, WorkflowError
  config.py                             # TEMPLATES_DIR, CLAUDE_GENERATION_MODEL
alembic/versions/002_add_contracts.py   # Migration
tests/unit/test_contracts.py            # 18 tests
```

---

## Events

The system emits events via the async event bus (`app/core/events.py`):

| Event | When |
|---|---|
| `contract.created` | New contract is created |
| `contract.document_generated` | A document is generated or attached |
| `contract.phase_advanced` | Phase changes from pre_contractual to contractual |
| `contract.completed` | All documents generated (future) |
