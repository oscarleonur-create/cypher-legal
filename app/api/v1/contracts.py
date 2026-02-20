from __future__ import annotations

import uuid

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from app.dependencies import DBSession
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.contract import (
    AttachDocumentRequest,
    ContractCreate,
    ContractDetailResponse,
    ContractDocumentResponse,
    ContractListResponse,
    ContractResponse,
    ContractStatusResponse,
    ContractUpdate,
    GenerateDocumentRequest,
    GenerateDocumentResponse,
)
from app.services import contract_service
from app.services.storage_service import get_storage_service

router = APIRouter(prefix="/contracts", tags=["contracts"])


@router.post("", response_model=ContractResponse, status_code=201)
async def create_contract(data: ContractCreate, db: DBSession):
    return await contract_service.create_contract(db, data)


@router.get("", response_model=PaginatedResponse[ContractListResponse])
async def list_contracts(
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    contractor_id: uuid.UUID | None = Query(None),
    phase: str | None = Query(None),
    status: str | None = Query(None),
    year: int | None = Query(None),
):
    return await contract_service.list_contracts(
        db, page, page_size, contractor_id, phase, status, year
    )


@router.get("/{contract_id}", response_model=ContractDetailResponse)
async def get_contract(contract_id: uuid.UUID, db: DBSession):
    return await contract_service.get_contract(db, contract_id)


@router.patch("/{contract_id}", response_model=ContractResponse)
async def update_contract(contract_id: uuid.UUID, data: ContractUpdate, db: DBSession):
    return await contract_service.update_contract(db, contract_id, data)


@router.delete("/{contract_id}", response_model=MessageResponse)
async def delete_contract(contract_id: uuid.UUID, db: DBSession):
    await contract_service.delete_contract(db, contract_id)
    return MessageResponse(message="Contract deactivated")


@router.get("/{contract_id}/status", response_model=ContractStatusResponse)
async def get_contract_status(contract_id: uuid.UUID, db: DBSession):
    return await contract_service.get_contract_status(db, contract_id)


@router.post(
    "/{contract_id}/documents/{doc_type}/generate",
    response_model=GenerateDocumentResponse,
    status_code=201,
)
async def generate_contract_document(
    contract_id: uuid.UUID,
    doc_type: str,
    db: DBSession,
    request_data: GenerateDocumentRequest | None = None,
):
    storage = get_storage_service()
    return await contract_service.generate_document(
        db, storage, contract_id, doc_type, request_data or GenerateDocumentRequest()
    )


@router.post(
    "/{contract_id}/documents/{doc_type}/attach",
    response_model=ContractDocumentResponse,
    status_code=201,
)
async def attach_contract_document(
    contract_id: uuid.UUID,
    doc_type: str,
    data: AttachDocumentRequest,
    db: DBSession,
):
    return await contract_service.attach_uploaded_document(
        db, contract_id, doc_type, data.document_id
    )


@router.get(
    "/{contract_id}/documents",
    response_model=list[ContractDocumentResponse],
)
async def list_contract_documents(contract_id: uuid.UUID, db: DBSession):
    return await contract_service.list_contract_documents(db, contract_id)


@router.get(
    "/{contract_id}/documents/{doc_type}",
    response_model=ContractDocumentResponse,
)
async def get_contract_document(contract_id: uuid.UUID, doc_type: str, db: DBSession):
    return await contract_service.get_contract_document(db, contract_id, doc_type)


@router.get("/{contract_id}/documents/{doc_type}/download")
async def download_contract_document(
    contract_id: uuid.UUID, doc_type: str, db: DBSession
):
    version, filename = await contract_service.get_contract_document_for_download(
        db, contract_id, doc_type
    )
    storage = get_storage_service()
    file_path = await storage.get_file_path(version.file_path)
    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type=version.mime_type,
    )


@router.post(
    "/{contract_id}/documents/{doc_type}/regenerate",
    response_model=GenerateDocumentResponse,
    status_code=201,
)
async def regenerate_contract_document(
    contract_id: uuid.UUID,
    doc_type: str,
    db: DBSession,
    request_data: GenerateDocumentRequest | None = None,
):
    data = request_data or GenerateDocumentRequest()
    data.force_regenerate = True
    storage = get_storage_service()
    return await contract_service.generate_document(db, storage, contract_id, doc_type, data)
