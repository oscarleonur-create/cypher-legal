from __future__ import annotations

import uuid

from fastapi import APIRouter, Query

from app.dependencies import DBSession
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.contractor import (
    ContractorCreate,
    ContractorListResponse,
    ContractorResponse,
    ContractorUpdate,
    RecurringDeclarationCreate,
    RecurringDeclarationResponse,
    RecurringDeclarationUpdate,
    WorkExperienceCreate,
    WorkExperienceResponse,
    WorkExperienceUpdate,
)
from app.services import contractor_service

router = APIRouter(prefix="/contractors", tags=["contractors"])


# --- Contractors ---


@router.post("", response_model=ContractorResponse, status_code=201)
async def create_contractor(data: ContractorCreate, db: DBSession):
    return await contractor_service.create_contractor(db, data)


@router.get("", response_model=PaginatedResponse[ContractorListResponse])
async def list_contractors(
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None),
    is_active: bool | None = Query(None),
):
    return await contractor_service.list_contractors(db, page, page_size, search, is_active)


@router.get("/{contractor_id}", response_model=ContractorResponse)
async def get_contractor(contractor_id: uuid.UUID, db: DBSession):
    return await contractor_service.get_contractor(db, contractor_id)


@router.patch("/{contractor_id}", response_model=ContractorResponse)
async def update_contractor(contractor_id: uuid.UUID, data: ContractorUpdate, db: DBSession):
    return await contractor_service.update_contractor(db, contractor_id, data)


@router.delete("/{contractor_id}", response_model=MessageResponse)
async def delete_contractor(contractor_id: uuid.UUID, db: DBSession):
    await contractor_service.delete_contractor(db, contractor_id)
    return MessageResponse(message="Contractor deactivated")


# --- Work Experience ---


@router.post(
    "/{contractor_id}/experiences",
    response_model=WorkExperienceResponse,
    status_code=201,
)
async def create_experience(
    contractor_id: uuid.UUID, data: WorkExperienceCreate, db: DBSession
):
    return await contractor_service.create_work_experience(db, contractor_id, data)


@router.get(
    "/{contractor_id}/experiences",
    response_model=list[WorkExperienceResponse],
)
async def list_experiences(contractor_id: uuid.UUID, db: DBSession):
    return await contractor_service.list_work_experiences(db, contractor_id)


@router.get(
    "/{contractor_id}/experiences/{exp_id}",
    response_model=WorkExperienceResponse,
)
async def get_experience(contractor_id: uuid.UUID, exp_id: uuid.UUID, db: DBSession):
    return await contractor_service.get_work_experience(db, contractor_id, exp_id)


@router.patch(
    "/{contractor_id}/experiences/{exp_id}",
    response_model=WorkExperienceResponse,
)
async def update_experience(
    contractor_id: uuid.UUID, exp_id: uuid.UUID, data: WorkExperienceUpdate, db: DBSession
):
    return await contractor_service.update_work_experience(db, contractor_id, exp_id, data)


@router.delete("/{contractor_id}/experiences/{exp_id}", response_model=MessageResponse)
async def delete_experience(contractor_id: uuid.UUID, exp_id: uuid.UUID, db: DBSession):
    await contractor_service.delete_work_experience(db, contractor_id, exp_id)
    return MessageResponse(message="Work experience deleted")


# --- Recurring Declarations ---


@router.post(
    "/{contractor_id}/declarations",
    response_model=RecurringDeclarationResponse,
    status_code=201,
)
async def create_declaration(
    contractor_id: uuid.UUID, data: RecurringDeclarationCreate, db: DBSession
):
    return await contractor_service.create_declaration(db, contractor_id, data)


@router.get(
    "/{contractor_id}/declarations",
    response_model=list[RecurringDeclarationResponse],
)
async def list_declarations(contractor_id: uuid.UUID, db: DBSession):
    return await contractor_service.list_declarations(db, contractor_id)


@router.get(
    "/{contractor_id}/declarations/{dec_id}",
    response_model=RecurringDeclarationResponse,
)
async def get_declaration(contractor_id: uuid.UUID, dec_id: uuid.UUID, db: DBSession):
    return await contractor_service.get_declaration(db, contractor_id, dec_id)


@router.patch(
    "/{contractor_id}/declarations/{dec_id}",
    response_model=RecurringDeclarationResponse,
)
async def update_declaration(
    contractor_id: uuid.UUID, dec_id: uuid.UUID, data: RecurringDeclarationUpdate, db: DBSession
):
    return await contractor_service.update_declaration(db, contractor_id, dec_id, data)


@router.delete("/{contractor_id}/declarations/{dec_id}", response_model=MessageResponse)
async def delete_declaration(contractor_id: uuid.UUID, dec_id: uuid.UUID, db: DBSession):
    await contractor_service.delete_declaration(db, contractor_id, dec_id)
    return MessageResponse(message="Declaration deleted")
