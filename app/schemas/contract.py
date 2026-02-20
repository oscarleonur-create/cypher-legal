from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

# --- Contract ---


class ContractCreate(BaseModel):
    contractor_id: UUID
    objeto: str
    descripcion_necesidad: str
    valor_total: Decimal
    plazo_meses: int
    year: int

    @field_validator("valor_total")
    @classmethod
    def valor_total_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("valor_total must be greater than 0")
        return v

    @field_validator("plazo_meses")
    @classmethod
    def plazo_meses_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("plazo_meses must be greater than 0")
        return v

    @field_validator("year")
    @classmethod
    def year_reasonable(cls, v: int) -> int:
        if v < 2000 or v > 2100:
            raise ValueError("year must be between 2000 and 2100")
        return v
    obligaciones: list[str] | None = None
    perfil_requerido: str | None = None
    valor_mensual: Decimal | None = None
    rubro_presupuestal: str | None = None
    fuente_financiacion: str | None = None
    entidad_nombre: str | None = None
    entidad_nit: str | None = None
    dependencia: str | None = None
    supervisor_nombre: str | None = None
    supervisor_cargo: str | None = None
    generation_context: dict | None = None


class ContractUpdate(BaseModel):
    contract_number: str | None = None
    objeto: str | None = None
    descripcion_necesidad: str | None = None
    obligaciones: list[str] | None = None
    perfil_requerido: str | None = None
    valor_total: Decimal | None = None
    valor_mensual: Decimal | None = None
    plazo_meses: int | None = None
    rubro_presupuestal: str | None = None
    fuente_financiacion: str | None = None
    cdp_number: str | None = None
    cdp_date: date | None = None
    cdp_valor: Decimal | None = None
    entidad_nombre: str | None = None
    entidad_nit: str | None = None
    dependencia: str | None = None
    supervisor_nombre: str | None = None
    supervisor_cargo: str | None = None
    generation_context: dict | None = None


class ContractDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    contract_id: UUID
    document_id: UUID
    contract_doc_type: str
    generation_method: str
    generation_status: str
    claude_model_used: str | None
    claude_input_tokens: int | None
    claude_output_tokens: int | None
    processing_time_ms: int | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class ContractResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    contractor_id: UUID
    contract_number: str | None
    year: int
    objeto: str
    descripcion_necesidad: str
    obligaciones: list[str] | None
    perfil_requerido: str | None
    valor_total: Decimal
    valor_mensual: Decimal | None
    plazo_meses: int
    rubro_presupuestal: str | None
    fuente_financiacion: str | None
    cdp_number: str | None
    cdp_date: date | None
    cdp_valor: Decimal | None
    phase: str
    status: str
    entidad_nombre: str | None
    entidad_nit: str | None
    dependencia: str | None
    supervisor_nombre: str | None
    supervisor_cargo: str | None
    generation_context: dict | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ContractDetailResponse(ContractResponse):
    contract_documents: list[ContractDocumentResponse] = []


class ContractListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    contractor_id: UUID
    contract_number: str | None
    year: int
    objeto: str
    valor_total: Decimal
    plazo_meses: int
    phase: str
    status: str
    is_active: bool
    created_at: datetime


# --- Document Generation ---


class GenerateDocumentRequest(BaseModel):
    rubro_presupuestal: str | None = None
    fuente_financiacion: str | None = None
    requisitos: list[str] | None = None
    additional_context: str | None = None
    force_regenerate: bool = False


class GenerateDocumentResponse(BaseModel):
    contract_document: ContractDocumentResponse
    message: str


class AttachDocumentRequest(BaseModel):
    document_id: UUID


# --- Contract Status ---


class ContractStatusResponse(BaseModel):
    id: UUID
    phase: str
    status: str
    documents: list[ContractDocumentResponse]
    next_steps: list[str]
    missing_documents: list[str]
    can_advance_to_contractual: bool
