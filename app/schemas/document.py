from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

# --- Document ---


class DocumentCreate(BaseModel):
    title: str
    document_type: str
    description: str | None = None


class DocumentUpdate(BaseModel):
    title: str | None = None
    document_type: str | None = None
    description: str | None = None
    expires_at: datetime | None = None


class DocumentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    version_number: int
    original_filename: str
    file_size_bytes: int
    mime_type: str
    file_hash: str
    page_count: int | None
    upload_note: str | None
    created_at: datetime


class DocumentTagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    tag_name: str
    tag_category: str
    is_auto_tagged: bool
    created_at: datetime


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    contractor_id: UUID
    title: str
    document_type: str
    description: str | None
    expires_at: datetime | None
    expiration_alert_status: str
    current_version_id: UUID | None
    bundle_id: UUID | None
    bundle_page_start: int | None
    bundle_page_end: int | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    tags: list[DocumentTagResponse] = []


class DocumentListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    contractor_id: UUID
    title: str
    document_type: str
    expires_at: datetime | None
    expiration_alert_status: str
    is_active: bool
    created_at: datetime
    tags: list[DocumentTagResponse] = []


class DocumentUploadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document: DocumentResponse
    version: DocumentVersionResponse


# --- Tags ---


class TagCreate(BaseModel):
    tag_name: str
    tag_category: str = "custom"


class TagCountResponse(BaseModel):
    tag_name: str
    tag_category: str
    count: int


# --- Upload Bundle ---


class UploadBundleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    contractor_id: UUID
    original_filename: str
    file_size_bytes: int
    page_count: int | None
    documents_detected: int
    status: str
    created_at: datetime


class UploadBundleDetailResponse(UploadBundleResponse):
    detection_result: dict | None
    documents: list[DocumentListResponse] = []


class BulkUploadResponse(BaseModel):
    bundle: UploadBundleResponse
    documents: list[DocumentResponse] = []
    extraction_status: str = "processing"
