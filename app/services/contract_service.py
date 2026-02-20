from __future__ import annotations

import math
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.contract_config import (
    DOCUMENT_DEPENDENCIES,
    GENERATION_METHODS,
    PRE_CONTRACTUAL_DOCS,
    STATUS_AFTER_DOC,
    STATUS_ORDER,
)
from app.core.enums import ContractDocType, ContractPhase, GenerationMethod
from app.core.events import event_bus
from app.exceptions import NotFoundError, WorkflowError
from app.models.contract import Contract, ContractDocument
from app.models.contractor import Contractor
from app.models.document import Document, DocumentVersion
from app.schemas.common import PaginatedResponse
from app.schemas.contract import (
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
from app.services.storage_service import BaseStorageService


# --- CRUD ---


async def create_contract(db: AsyncSession, data: ContractCreate) -> ContractResponse:
    contractor = await db.get(Contractor, data.contractor_id)
    if not contractor:
        raise NotFoundError("Contractor", str(data.contractor_id))

    contract = Contract(**data.model_dump())
    db.add(contract)
    await db.flush()
    await db.refresh(contract)

    event_bus.emit_background("contract.created", contract_id=contract.id)

    return ContractResponse.model_validate(contract)


async def get_contract(db: AsyncSession, contract_id: uuid.UUID) -> ContractDetailResponse:
    result = await db.execute(
        select(Contract)
        .where(Contract.id == contract_id, Contract.is_active.is_(True))
        .options(selectinload(Contract.contract_documents))
    )
    contract = result.scalar_one_or_none()
    if not contract:
        raise NotFoundError("Contract", str(contract_id))
    return ContractDetailResponse.model_validate(contract)


async def list_contracts(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    contractor_id: uuid.UUID | None = None,
    phase: str | None = None,
    status: str | None = None,
    year: int | None = None,
) -> PaginatedResponse[ContractListResponse]:
    query = select(Contract).where(Contract.is_active.is_(True))

    if contractor_id:
        query = query.where(Contract.contractor_id == contractor_id)
    if phase:
        query = query.where(Contract.phase == phase)
    if status:
        query = query.where(Contract.status == status)
    if year:
        query = query.where(Contract.year == year)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    offset = (page - 1) * page_size
    query = query.order_by(Contract.created_at.desc()).offset(offset).limit(page_size)
    result = await db.execute(query)
    items = [ContractListResponse.model_validate(c) for c in result.scalars().all()]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if page_size else 0,
    )


async def update_contract(
    db: AsyncSession, contract_id: uuid.UUID, data: ContractUpdate
) -> ContractResponse:
    contract = await db.get(Contract, contract_id)
    if not contract or not contract.is_active:
        raise NotFoundError("Contract", str(contract_id))

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(contract, key, value)

    await db.flush()
    await db.refresh(contract)
    return ContractResponse.model_validate(contract)


async def delete_contract(db: AsyncSession, contract_id: uuid.UUID) -> None:
    contract = await db.get(Contract, contract_id)
    if not contract:
        raise NotFoundError("Contract", str(contract_id))
    contract.is_active = False
    await db.flush()


# --- Contract Status ---


async def get_contract_status(
    db: AsyncSession, contract_id: uuid.UUID
) -> ContractStatusResponse:
    result = await db.execute(
        select(Contract)
        .where(Contract.id == contract_id, Contract.is_active.is_(True))
        .options(selectinload(Contract.contract_documents))
    )
    contract = result.scalar_one_or_none()
    if not contract:
        raise NotFoundError("Contract", str(contract_id))

    existing_docs = {
        cd.contract_doc_type
        for cd in contract.contract_documents
        if cd.generation_status == "completed"
    }

    all_doc_types = [dt.value for dt in ContractDocType]
    missing = [dt for dt in all_doc_types if dt not in existing_docs]

    # Determine next steps: docs whose dependencies are all met
    next_steps = []
    for doc_type in missing:
        deps = DOCUMENT_DEPENDENCIES.get(doc_type, [])
        if all(d in existing_docs for d in deps):
            method = GENERATION_METHODS.get(doc_type, GenerationMethod.UPLOADED)
            if method == GenerationMethod.UPLOADED:
                next_steps.append(f"attach:{doc_type}")
            else:
                next_steps.append(f"generate:{doc_type}")

    can_advance = PRE_CONTRACTUAL_DOCS.issubset(existing_docs)

    return ContractStatusResponse(
        id=contract.id,
        phase=contract.phase,
        status=contract.status,
        documents=[
            ContractDocumentResponse.model_validate(cd) for cd in contract.contract_documents
        ],
        next_steps=next_steps,
        missing_documents=missing,
        can_advance_to_contractual=can_advance,
    )


# --- Document Generation ---


async def generate_document(
    db: AsyncSession,
    storage: BaseStorageService,
    contract_id: uuid.UUID,
    doc_type: str,
    request_data: GenerateDocumentRequest,
) -> GenerateDocumentResponse:
    from app.generation.pipeline import generate_contract_document

    return await generate_contract_document(
        db=db,
        storage=storage,
        contract_id=contract_id,
        doc_type=doc_type,
        request_data=request_data,
    )


async def attach_uploaded_document(
    db: AsyncSession,
    contract_id: uuid.UUID,
    doc_type: str,
    document_id: uuid.UUID,
) -> ContractDocumentResponse:
    # Validate doc_type against enum
    try:
        ContractDocType(doc_type)
    except ValueError:
        raise WorkflowError(f"Invalid document type: {doc_type}")

    # Verify contract exists
    contract = await db.get(Contract, contract_id)
    if not contract or not contract.is_active:
        raise NotFoundError("Contract", str(contract_id))

    # Verify document exists
    doc = await db.get(Document, document_id)
    if not doc:
        raise NotFoundError("Document", str(document_id))

    # Validate dependencies
    result = await db.execute(
        select(ContractDocument.contract_doc_type).where(
            ContractDocument.contract_id == contract_id,
            ContractDocument.generation_status == "completed",
        )
    )
    completed_types = {row[0] for row in result.all()}

    deps = DOCUMENT_DEPENDENCIES.get(doc_type, [])
    missing_deps = [d for d in deps if d not in completed_types]
    if missing_deps:
        raise WorkflowError(
            f"Missing required documents before attaching '{doc_type}': "
            f"{', '.join(missing_deps)}"
        )

    # Check if a contract doc of this type already exists
    result = await db.execute(
        select(ContractDocument).where(
            ContractDocument.contract_id == contract_id,
            ContractDocument.contract_doc_type == doc_type,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        raise WorkflowError(
            f"Document type '{doc_type}' already exists for this contract. "
            "Use regenerate endpoint to replace it."
        )

    contract_doc = ContractDocument(
        contract_id=contract_id,
        document_id=document_id,
        contract_doc_type=doc_type,
        generation_method=GenerationMethod.UPLOADED,
        generation_status="completed",
    )
    db.add(contract_doc)

    # Update contract status (forward-only)
    advance_status(contract, doc_type)

    # Check phase advancement
    await maybe_advance_phase(db, contract)

    await db.flush()
    await db.refresh(contract_doc)

    event_bus.emit_background(
        "contract.document_generated",
        contract_id=contract_id,
        doc_type=doc_type,
        method="uploaded",
    )

    return ContractDocumentResponse.model_validate(contract_doc)


async def list_contract_documents(
    db: AsyncSession, contract_id: uuid.UUID
) -> list[ContractDocumentResponse]:
    result = await db.execute(
        select(ContractDocument)
        .where(ContractDocument.contract_id == contract_id)
        .order_by(ContractDocument.created_at)
    )
    return [ContractDocumentResponse.model_validate(cd) for cd in result.scalars().all()]


async def get_contract_document(
    db: AsyncSession, contract_id: uuid.UUID, doc_type: str
) -> ContractDocumentResponse:
    result = await db.execute(
        select(ContractDocument).where(
            ContractDocument.contract_id == contract_id,
            ContractDocument.contract_doc_type == doc_type,
        )
    )
    cd = result.scalar_one_or_none()
    if not cd:
        raise NotFoundError("ContractDocument", f"{contract_id}/{doc_type}")
    return ContractDocumentResponse.model_validate(cd)


async def get_contract_document_for_download(
    db: AsyncSession, contract_id: uuid.UUID, doc_type: str
) -> tuple[DocumentVersion, str]:
    """Get the DocumentVersion and original filename for downloading a contract document."""
    result = await db.execute(
        select(ContractDocument).where(
            ContractDocument.contract_id == contract_id,
            ContractDocument.contract_doc_type == doc_type,
        )
    )
    cd = result.scalar_one_or_none()
    if not cd:
        raise NotFoundError("ContractDocument", f"{contract_id}/{doc_type}")

    doc = await db.get(Document, cd.document_id)
    if not doc or not doc.current_version_id:
        raise NotFoundError("Document file", str(cd.document_id))

    version = await db.get(DocumentVersion, doc.current_version_id)
    if not version:
        raise NotFoundError("DocumentVersion")

    return version, version.original_filename


# --- Helpers ---


def advance_status(contract: Contract, doc_type: str) -> None:
    """Advance contract status forward only (never backward)."""
    new_status = STATUS_AFTER_DOC.get(doc_type)
    if not new_status:
        return

    current_rank = STATUS_ORDER.index(contract.status) if contract.status in STATUS_ORDER else -1
    new_rank = STATUS_ORDER.index(new_status) if new_status in STATUS_ORDER else -1

    if new_rank > current_rank:
        contract.status = new_status


async def maybe_advance_phase(db: AsyncSession, contract: Contract) -> None:
    """Advance contract phase if pre-contractual docs are complete."""
    if contract.phase != ContractPhase.PRE_CONTRACTUAL:
        return

    result = await db.execute(
        select(ContractDocument.contract_doc_type).where(
            ContractDocument.contract_id == contract.id,
            ContractDocument.generation_status == "completed",
        )
    )
    existing = {row[0] for row in result.all()}

    if PRE_CONTRACTUAL_DOCS.issubset(existing):
        contract.phase = ContractPhase.CONTRACTUAL
        event_bus.emit_background(
            "contract.phase_advanced",
            contract_id=contract.id,
            new_phase=ContractPhase.CONTRACTUAL,
        )
