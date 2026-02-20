from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr

# --- Contractor ---


class ContractorCreate(BaseModel):
    cedula_number: str
    nit: str | None = None
    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None = None
    city: str | None = None
    department: str | None = None
    address: str | None = None
    profession: str | None = None
    professional_card_number: str | None = None
    specializations: list[str] | None = None


class ContractorUpdate(BaseModel):
    nit: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    city: str | None = None
    department: str | None = None
    address: str | None = None
    profession: str | None = None
    professional_card_number: str | None = None
    specializations: list[str] | None = None


class ContractorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    cedula_number: str
    nit: str | None
    first_name: str
    last_name: str
    email: str
    phone: str | None
    city: str | None
    department: str | None
    address: str | None
    profession: str | None
    professional_card_number: str | None
    specializations: list[str] | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ContractorListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    cedula_number: str
    first_name: str
    last_name: str
    email: str
    profession: str | None
    is_active: bool
    created_at: datetime


# --- Work Experience ---


class WorkExperienceCreate(BaseModel):
    entity_name: str
    entity_nit: str | None = None
    entity_type: str | None = None
    position_title: str
    contract_object: str | None = None
    contract_number: str | None = None
    contract_value: Decimal | None = None
    currency: str = "COP"
    start_date: date | None = None
    end_date: date | None = None
    duration_months: int | None = None
    source_document_id: UUID | None = None
    keywords: list[str] | None = None


class WorkExperienceUpdate(BaseModel):
    entity_name: str | None = None
    entity_nit: str | None = None
    entity_type: str | None = None
    position_title: str | None = None
    contract_object: str | None = None
    contract_number: str | None = None
    contract_value: Decimal | None = None
    currency: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    duration_months: int | None = None
    keywords: list[str] | None = None


class WorkExperienceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    contractor_id: UUID
    entity_name: str
    entity_nit: str | None
    entity_type: str | None
    position_title: str
    contract_object: str | None
    contract_number: str | None
    contract_value: Decimal | None
    currency: str
    start_date: date | None
    end_date: date | None
    duration_months: int | None
    source_document_id: UUID | None
    was_extracted: bool
    keywords: list[str] | None
    created_at: datetime
    updated_at: datetime


# --- Recurring Declaration ---


class RecurringDeclarationCreate(BaseModel):
    declaration_type: str
    name: str
    description: str | None = None
    template_data: dict | None = None
    last_document_id: UUID | None = None


class RecurringDeclarationUpdate(BaseModel):
    declaration_type: str | None = None
    name: str | None = None
    description: str | None = None
    template_data: dict | None = None
    last_document_id: UUID | None = None


class RecurringDeclarationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    contractor_id: UUID
    declaration_type: str
    name: str
    description: str | None
    template_data: dict | None
    last_document_id: UUID | None
    created_at: datetime
    updated_at: datetime
