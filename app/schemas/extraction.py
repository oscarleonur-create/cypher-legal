from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ExtractionFieldResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    extraction_id: UUID
    field_name: str
    field_value: str | None
    field_type: str
    confidence: float | None
    normalized_value: str | None


class ExtractionIndexResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    extraction_id: UUID
    document_id: UUID
    contractor_id: UUID
    index_type: str
    index_value: str
    index_year: int | None
    entity_name: str | None
    contract_value: Decimal | None


class ExtractionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    document_version_id: UUID
    status: str
    extraction_type: str
    claude_model_used: str | None
    claude_input_tokens: int | None
    claude_output_tokens: int | None
    processing_time_ms: int | None
    confidence_score: float | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class ExtractionDetailResponse(ExtractionResponse):
    fields: list[ExtractionFieldResponse] = []
    index_entries: list[ExtractionIndexResponse] = []
    raw_response: dict | None = None


class ExtractionApproveRequest(BaseModel):
    corrections: dict[str, str] | None = None


class ExtractionSearchParams(BaseModel):
    entity_name: str | None = None
    year: int | None = None
    index_type: str | None = None
    contractor_id: UUID | None = None
    min_contract_value: Decimal | None = None
    max_contract_value: Decimal | None = None
    page: int = 1
    page_size: int = 20


class ExtractionSearchResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    index_entry: ExtractionIndexResponse
    document_id: UUID
    document_title: str
    document_type: str
    contractor_id: UUID
    contractor_name: str


# --- Alert schemas ---


class AlertResponse(BaseModel):
    document_id: UUID
    document_title: str
    document_type: str
    contractor_id: UUID
    contractor_name: str
    expires_at: datetime | None
    alert_status: str
    days_until_expiry: int | None
