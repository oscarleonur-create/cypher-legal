from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, File, Form, Query, UploadFile
from fastapi.responses import FileResponse

from app.dependencies import DBSession
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    DocumentUpdate,
    DocumentUploadResponse,
    DocumentVersionResponse,
    UploadBundleDetailResponse,
    UploadBundleResponse,
)
from app.services import document_service
from app.services.storage_service import get_storage_service

router = APIRouter(tags=["documents"])


# --- Upload ---


@router.post(
    "/contractors/{contractor_id}/documents",
    response_model=DocumentUploadResponse,
    status_code=201,
)
async def upload_document(
    contractor_id: uuid.UUID,
    db: DBSession,
    file: UploadFile = File(...),
    title: str = Form(...),
    document_type: str = Form(...),
    description: str | None = Form(None),
    upload_note: str | None = Form(None),
):
    from app.schemas.document import DocumentCreate

    content = await file.read()
    storage = get_storage_service()
    data = DocumentCreate(title=title, document_type=document_type, description=description)

    return await document_service.upload_document(
        db=db,
        storage=storage,
        contractor_id=contractor_id,
        data=data,
        file_content=content,
        original_filename=file.filename or "unnamed",
        mime_type=file.content_type or "application/octet-stream",
        upload_note=upload_note,
    )


# --- Bulk Upload ---


@router.post(
    "/contractors/{contractor_id}/documents/bulk",
    response_model=UploadBundleResponse,
    status_code=202,
)
async def bulk_upload(
    contractor_id: uuid.UUID,
    db: DBSession,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    from app.parsing.bulk_pipeline import (
        initiate_bulk_upload,
        process_bulk_upload_background,
    )

    content = await file.read()
    storage = get_storage_service()
    original_filename = file.filename or "unnamed.pdf"

    bundle_id = await initiate_bulk_upload(
        db=db,
        storage=storage,
        contractor_id=contractor_id,
        file_content=content,
        original_filename=original_filename,
    )

    background_tasks.add_task(
        process_bulk_upload_background,
        bundle_id=bundle_id,
        contractor_id=contractor_id,
        file_content=content,
        original_filename=original_filename,
    )

    return await document_service.get_bundle_summary(db, bundle_id)


# --- Bundles ---


@router.get(
    "/contractors/{contractor_id}/bundles",
    response_model=list[UploadBundleResponse],
)
async def list_bundles(contractor_id: uuid.UUID, db: DBSession):
    return await document_service.list_bundles(db, contractor_id)


@router.get("/bundles/{bundle_id}", response_model=UploadBundleDetailResponse)
async def get_bundle(bundle_id: uuid.UUID, db: DBSession):
    return await document_service.get_bundle(db, bundle_id)


# --- Document list/detail ---


@router.get(
    "/contractors/{contractor_id}/documents",
    response_model=PaginatedResponse[DocumentListResponse],
)
async def list_documents(
    contractor_id: uuid.UUID,
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    document_type: str | None = Query(None),
    tag: str | None = Query(None),
    expired: bool | None = Query(None),
):
    return await document_service.list_documents(
        db, contractor_id, page, page_size, document_type, tag, expired
    )


@router.get("/documents/{doc_id}", response_model=DocumentResponse)
async def get_document(doc_id: uuid.UUID, db: DBSession):
    return await document_service.get_document(db, doc_id)


@router.patch("/documents/{doc_id}", response_model=DocumentResponse)
async def update_document(doc_id: uuid.UUID, data: DocumentUpdate, db: DBSession):
    return await document_service.update_document(db, doc_id, data)


@router.delete("/documents/{doc_id}", response_model=MessageResponse)
async def delete_document(doc_id: uuid.UUID, db: DBSession):
    await document_service.delete_document(db, doc_id)
    return MessageResponse(message="Document deactivated")


# --- Versions ---


@router.post(
    "/documents/{doc_id}/versions",
    response_model=DocumentVersionResponse,
    status_code=201,
)
async def upload_new_version(
    doc_id: uuid.UUID,
    db: DBSession,
    file: UploadFile = File(...),
    upload_note: str | None = Form(None),
):
    content = await file.read()
    storage = get_storage_service()
    return await document_service.upload_new_version(
        db=db,
        storage=storage,
        doc_id=doc_id,
        file_content=content,
        original_filename=file.filename or "unnamed",
        mime_type=file.content_type or "application/octet-stream",
        upload_note=upload_note,
    )


@router.get(
    "/documents/{doc_id}/versions",
    response_model=list[DocumentVersionResponse],
)
async def list_versions(doc_id: uuid.UUID, db: DBSession):
    return await document_service.list_versions(db, doc_id)


@router.get("/documents/{doc_id}/versions/{version_id}/download")
async def download_version(doc_id: uuid.UUID, version_id: uuid.UUID, db: DBSession):
    version = await document_service.get_version(db, doc_id, version_id)
    storage = get_storage_service()
    file_path = await storage.get_file_path(version.file_path)
    return FileResponse(
        path=str(file_path),
        filename=version.original_filename,
        media_type=version.mime_type,
    )
