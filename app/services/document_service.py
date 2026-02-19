from __future__ import annotations

import math
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import DOCUMENT_TYPE_TAGS, EXPIRABLE_DOCUMENT_TYPES
from app.core.enums import DocumentType
from app.exceptions import ConflictError, NotFoundError
from app.models.document import Document, DocumentTag, DocumentVersion, UploadBundle
from app.schemas.common import PaginatedResponse
from app.schemas.document import (
    DocumentCreate,
    DocumentListResponse,
    DocumentResponse,
    DocumentUpdate,
    DocumentUploadResponse,
    DocumentVersionResponse,
    UploadBundleDetailResponse,
    UploadBundleResponse,
)
from app.services.storage_service import BaseStorageService


async def upload_document(
    db: AsyncSession,
    storage: BaseStorageService,
    contractor_id: uuid.UUID,
    data: DocumentCreate,
    file_content: bytes,
    original_filename: str,
    mime_type: str,
    upload_note: str | None = None,
    page_count: int | None = None,
) -> DocumentUploadResponse:
    # Check for duplicate hash
    file_hash = storage.compute_hash(file_content)
    existing = await db.execute(
        select(DocumentVersion).where(DocumentVersion.file_hash == file_hash)
    )
    if existing.scalar_one_or_none():
        raise ConflictError("A file with identical content already exists")

    # Store file
    stored_filename, file_path = await storage.save_file(
        file_content, contractor_id, original_filename
    )

    # Create document
    doc = Document(
        contractor_id=contractor_id,
        title=data.title,
        document_type=data.document_type,
        description=data.description,
    )
    db.add(doc)
    await db.flush()

    # Create first version
    version = DocumentVersion(
        document_id=doc.id,
        version_number=1,
        original_filename=original_filename,
        stored_filename=stored_filename,
        file_path=file_path,
        file_size_bytes=len(file_content),
        mime_type=mime_type,
        file_hash=file_hash,
        page_count=page_count,
        upload_note=upload_note,
    )
    db.add(version)
    await db.flush()

    doc.current_version_id = version.id

    # Auto-tag
    await _auto_tag_document(db, doc)

    # Auto-set expiration
    _auto_set_expiration(doc)

    await db.flush()

    # Re-fetch with tags loaded for response
    result = await db.execute(
        select(Document).where(Document.id == doc.id).options(selectinload(Document.tags))
    )
    doc = result.scalar_one()

    return DocumentUploadResponse(
        document=DocumentResponse.model_validate(doc),
        version=DocumentVersionResponse.model_validate(version),
    )


async def upload_new_version(
    db: AsyncSession,
    storage: BaseStorageService,
    doc_id: uuid.UUID,
    file_content: bytes,
    original_filename: str,
    mime_type: str,
    upload_note: str | None = None,
    page_count: int | None = None,
) -> DocumentVersionResponse:
    doc = await db.get(Document, doc_id)
    if not doc:
        raise NotFoundError("Document", str(doc_id))

    file_hash = storage.compute_hash(file_content)

    # Get current max version
    result = await db.execute(
        select(func.max(DocumentVersion.version_number)).where(
            DocumentVersion.document_id == doc_id
        )
    )
    max_version = result.scalar() or 0

    stored_filename, file_path = await storage.save_file(
        file_content, doc.contractor_id, original_filename
    )

    version = DocumentVersion(
        document_id=doc_id,
        version_number=max_version + 1,
        original_filename=original_filename,
        stored_filename=stored_filename,
        file_path=file_path,
        file_size_bytes=len(file_content),
        mime_type=mime_type,
        file_hash=file_hash,
        page_count=page_count,
        upload_note=upload_note,
    )
    db.add(version)
    await db.flush()

    doc.current_version_id = version.id
    await db.flush()

    return DocumentVersionResponse.model_validate(version)


async def list_documents(
    db: AsyncSession,
    contractor_id: uuid.UUID,
    page: int = 1,
    page_size: int = 20,
    document_type: str | None = None,
    tag: str | None = None,
    expired: bool | None = None,
) -> PaginatedResponse[DocumentListResponse]:
    query = select(Document).where(
        Document.contractor_id == contractor_id, Document.is_active.is_(True)
    )

    if document_type:
        query = query.where(Document.document_type == document_type)

    if tag:
        query = query.join(DocumentTag).where(DocumentTag.tag_name == tag)

    if expired is True:
        query = query.where(Document.expiration_alert_status == "expired")
    elif expired is False:
        query = query.where(Document.expiration_alert_status != "expired")

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    offset = (page - 1) * page_size
    query = (
        query.options(selectinload(Document.tags))
        .order_by(Document.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    result = await db.execute(query)
    items = [DocumentListResponse.model_validate(d) for d in result.scalars().all()]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if page_size else 0,
    )


async def get_document(db: AsyncSession, doc_id: uuid.UUID) -> DocumentResponse:
    result = await db.execute(
        select(Document).where(Document.id == doc_id).options(selectinload(Document.tags))
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError("Document", str(doc_id))
    return DocumentResponse.model_validate(doc)


async def get_document_model(db: AsyncSession, doc_id: uuid.UUID) -> Document:
    doc = await db.get(Document, doc_id)
    if not doc:
        raise NotFoundError("Document", str(doc_id))
    return doc


async def update_document(
    db: AsyncSession, doc_id: uuid.UUID, data: DocumentUpdate
) -> DocumentResponse:
    result = await db.execute(
        select(Document).where(Document.id == doc_id).options(selectinload(Document.tags))
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError("Document", str(doc_id))

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(doc, key, value)

    await db.flush()
    await db.refresh(doc)
    return DocumentResponse.model_validate(doc)


async def delete_document(db: AsyncSession, doc_id: uuid.UUID) -> None:
    doc = await db.get(Document, doc_id)
    if not doc:
        raise NotFoundError("Document", str(doc_id))
    doc.is_active = False
    await db.flush()


async def list_versions(db: AsyncSession, doc_id: uuid.UUID) -> list[DocumentVersionResponse]:
    result = await db.execute(
        select(DocumentVersion)
        .where(DocumentVersion.document_id == doc_id)
        .order_by(DocumentVersion.version_number.desc())
    )
    return [DocumentVersionResponse.model_validate(v) for v in result.scalars().all()]


async def get_version(
    db: AsyncSession, doc_id: uuid.UUID, version_id: uuid.UUID
) -> DocumentVersion:
    version = await db.get(DocumentVersion, version_id)
    if not version or version.document_id != doc_id:
        raise NotFoundError("DocumentVersion", str(version_id))
    return version


# --- Upload Bundle ---


async def create_upload_bundle(
    db: AsyncSession,
    storage: BaseStorageService,
    contractor_id: uuid.UUID,
    file_content: bytes,
    original_filename: str,
    page_count: int | None = None,
) -> UploadBundle:
    stored_filename, file_path = await storage.save_file(
        file_content, contractor_id, original_filename
    )

    bundle = UploadBundle(
        contractor_id=contractor_id,
        original_filename=original_filename,
        file_path=file_path,
        file_size_bytes=len(file_content),
        page_count=page_count,
        status="processing",
    )
    db.add(bundle)
    await db.flush()
    await db.refresh(bundle)
    return bundle


async def list_bundles(
    db: AsyncSession, contractor_id: uuid.UUID
) -> list[UploadBundleResponse]:
    result = await db.execute(
        select(UploadBundle)
        .where(UploadBundle.contractor_id == contractor_id)
        .order_by(UploadBundle.created_at.desc())
    )
    return [UploadBundleResponse.model_validate(b) for b in result.scalars().all()]


async def get_bundle_summary(
    db: AsyncSession, bundle_id: uuid.UUID
) -> UploadBundleResponse:
    bundle = await db.get(UploadBundle, bundle_id)
    if not bundle:
        raise NotFoundError("UploadBundle", str(bundle_id))
    return UploadBundleResponse.model_validate(bundle)


async def get_bundle(db: AsyncSession, bundle_id: uuid.UUID) -> UploadBundleDetailResponse:
    result = await db.execute(
        select(UploadBundle)
        .where(UploadBundle.id == bundle_id)
        .options(selectinload(UploadBundle.documents).selectinload(Document.tags))
    )
    bundle = result.scalar_one_or_none()
    if not bundle:
        raise NotFoundError("UploadBundle", str(bundle_id))
    return UploadBundleDetailResponse.model_validate(bundle)


# --- Helpers ---


async def _auto_tag_document(db: AsyncSession, doc: Document) -> None:
    try:
        doc_type = DocumentType(doc.document_type)
    except ValueError:
        return

    tags = DOCUMENT_TYPE_TAGS.get(doc_type, [])
    for tag_name, tag_category in tags:
        tag = DocumentTag(
            document_id=doc.id,
            tag_name=tag_name,
            tag_category=tag_category.value if hasattr(tag_category, "value") else tag_category,
            is_auto_tagged=True,
        )
        db.add(tag)


def _auto_set_expiration(doc: Document) -> None:
    from datetime import datetime, timedelta, timezone

    try:
        doc_type = DocumentType(doc.document_type)
    except ValueError:
        return

    if doc_type in EXPIRABLE_DOCUMENT_TYPES and not doc.expires_at:
        days = EXPIRABLE_DOCUMENT_TYPES[doc_type]
        doc.expires_at = datetime.now(timezone.utc) + timedelta(days=days)
