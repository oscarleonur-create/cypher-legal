from __future__ import annotations

import logging
import math
import uuid
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.enums import ExtractionStatus
from app.exceptions import NotFoundError
from app.models.contractor import WorkExperience
from app.models.document import Document, DocumentVersion
from app.models.extraction import Extraction, ExtractionField, ExtractionIndex
from app.schemas.common import PaginatedResponse
from app.schemas.extraction import (
    ExtractionDetailResponse,
    ExtractionIndexResponse,
    ExtractionResponse,
    ExtractionSearchResult,
)

logger = logging.getLogger(__name__)


async def create_extraction(
    db: AsyncSession,
    document_id: uuid.UUID,
    document_version_id: uuid.UUID,
    extraction_type: str,
) -> Extraction:
    extraction = Extraction(
        document_id=document_id,
        document_version_id=document_version_id,
        status=ExtractionStatus.PENDING,
        extraction_type=extraction_type,
    )
    db.add(extraction)
    await db.flush()
    await db.refresh(extraction)
    return extraction


async def update_extraction_result(
    db: AsyncSession,
    extraction: Extraction,
    data: dict,
    model: str,
    input_tokens: int,
    output_tokens: int,
    processing_time_ms: int,
    raw_response: dict,
    confidence_score: float | None = None,
) -> Extraction:
    extraction.status = ExtractionStatus.COMPLETED
    extraction.claude_model_used = model
    extraction.claude_input_tokens = input_tokens
    extraction.claude_output_tokens = output_tokens
    extraction.processing_time_ms = processing_time_ms
    extraction.raw_response = raw_response
    extraction.confidence_score = confidence_score

    # Save fields
    for field_name, field_value in data.items():
        if isinstance(field_value, (list, dict)):
            import json
            field_value_str = json.dumps(field_value, ensure_ascii=False)
            field_type = "json"
        elif field_value is None:
            continue
        else:
            field_value_str = str(field_value)
            field_type = "string"

        field = ExtractionField(
            extraction_id=extraction.id,
            field_name=field_name,
            field_value=field_value_str,
            field_type=field_type,
        )
        db.add(field)

    await db.flush()
    await db.refresh(extraction)
    return extraction


async def update_extraction_error(
    db: AsyncSession, extraction: Extraction, error_message: str
) -> Extraction:
    extraction.status = ExtractionStatus.FAILED
    extraction.error_message = error_message
    await db.flush()
    return extraction


async def build_extraction_index(
    db: AsyncSession,
    extraction: Extraction,
    document: Document,
    data: dict,
    document_type: str,
) -> None:
    """Build searchable index entries from extracted data."""
    contractor_id = document.contractor_id

    # Index entity names from certificaciones
    if document_type == "certificacion_laboral":
        entity_name = data.get("entity_name")
        if entity_name:
            contract_value = None
            try:
                cv = data.get("contract_value")
                if cv:
                    contract_value = Decimal(str(cv))
            except (InvalidOperation, ValueError):
                pass

            year = None
            start_date = data.get("start_date")
            if start_date and len(start_date) >= 4:
                try:
                    year = int(start_date[:4])
                except ValueError:
                    pass

            idx = ExtractionIndex(
                extraction_id=extraction.id,
                document_id=document.id,
                contractor_id=contractor_id,
                index_type="entity",
                index_value=entity_name,
                index_year=year,
                entity_name=entity_name,
                contract_value=contract_value,
            )
            db.add(idx)

    # Index people
    for person in data.get("people", []):
        if person:
            idx = ExtractionIndex(
                extraction_id=extraction.id,
                document_id=document.id,
                contractor_id=contractor_id,
                index_type="person",
                index_value=person,
            )
            db.add(idx)

    # Index organizations
    for org in data.get("organizations", []):
        if org:
            idx = ExtractionIndex(
                extraction_id=extraction.id,
                document_id=document.id,
                contractor_id=contractor_id,
                index_type="organization",
                index_value=org,
                entity_name=org,
            )
            db.add(idx)

    # Index ID numbers
    for id_num in data.get("id_numbers", []):
        if id_num:
            idx = ExtractionIndex(
                extraction_id=extraction.id,
                document_id=document.id,
                contractor_id=contractor_id,
                index_type="id_number",
                index_value=id_num,
            )
            db.add(idx)

    # Index cedula/NIT from specific fields
    for field in ("cedula_number", "nit"):
        value = data.get(field)
        if value:
            idx = ExtractionIndex(
                extraction_id=extraction.id,
                document_id=document.id,
                contractor_id=contractor_id,
                index_type="id_number",
                index_value=str(value),
            )
            db.add(idx)

    await db.flush()


async def auto_populate_work_experience(
    db: AsyncSession, document: Document, data: dict, document_type: str
) -> None:
    """Auto-populate WorkExperience from certificacion_laboral extractions."""
    if document_type != "certificacion_laboral":
        return

    entity_name = data.get("entity_name")
    position_title = data.get("position_title")
    if not entity_name or not position_title:
        return

    from datetime import date

    def parse_date(s: str | None) -> date | None:
        if not s:
            return None
        try:
            parts = s.split("-")
            return date(int(parts[0]), int(parts[1]), int(parts[2]))
        except (ValueError, IndexError):
            return None

    contract_value = None
    try:
        cv = data.get("contract_value")
        if cv:
            contract_value = Decimal(str(cv))
    except (InvalidOperation, ValueError):
        pass

    exp = WorkExperience(
        contractor_id=document.contractor_id,
        entity_name=entity_name,
        entity_nit=data.get("entity_nit"),
        entity_type=data.get("entity_type"),
        position_title=position_title,
        contract_object=data.get("contract_object"),
        contract_number=data.get("contract_number"),
        contract_value=contract_value,
        currency=data.get("currency", "COP"),
        start_date=parse_date(data.get("start_date")),
        end_date=parse_date(data.get("end_date")),
        duration_months=data.get("duration_months"),
        source_document_id=document.id,
        was_extracted=True,
        keywords=data.get("keywords", []),
    )
    db.add(exp)
    await db.flush()


# --- Query functions ---


async def list_extractions(
    db: AsyncSession, document_id: uuid.UUID
) -> list[ExtractionResponse]:
    result = await db.execute(
        select(Extraction)
        .where(Extraction.document_id == document_id)
        .order_by(Extraction.created_at.desc())
    )
    return [ExtractionResponse.model_validate(e) for e in result.scalars().all()]


async def get_extraction_detail(
    db: AsyncSession, extraction_id: uuid.UUID
) -> ExtractionDetailResponse:
    extraction = await db.get(Extraction, extraction_id)
    if not extraction:
        raise NotFoundError("Extraction", str(extraction_id))
    return ExtractionDetailResponse.model_validate(extraction)


async def approve_extraction(
    db: AsyncSession, extraction_id: uuid.UUID, corrections: dict[str, str] | None = None
) -> ExtractionDetailResponse:
    extraction = await db.get(Extraction, extraction_id)
    if not extraction:
        raise NotFoundError("Extraction", str(extraction_id))

    extraction.status = ExtractionStatus.APPROVED

    if corrections:
        for field_name, new_value in corrections.items():
            # Find and update existing field
            result = await db.execute(
                select(ExtractionField).where(
                    ExtractionField.extraction_id == extraction_id,
                    ExtractionField.field_name == field_name,
                )
            )
            field = result.scalar_one_or_none()
            if field:
                field.normalized_value = new_value
            else:
                new_field = ExtractionField(
                    extraction_id=extraction_id,
                    field_name=field_name,
                    field_value=new_value,
                    field_type="string",
                    normalized_value=new_value,
                )
                db.add(new_field)

    await db.flush()
    await db.refresh(extraction)
    return ExtractionDetailResponse.model_validate(extraction)


async def search_extractions(
    db: AsyncSession,
    entity_name: str | None = None,
    year: int | None = None,
    index_type: str | None = None,
    contractor_id: uuid.UUID | None = None,
    min_contract_value: Decimal | None = None,
    max_contract_value: Decimal | None = None,
    page: int = 1,
    page_size: int = 20,
) -> PaginatedResponse[ExtractionSearchResult]:
    from app.models.contractor import Contractor

    query = (
        select(ExtractionIndex)
        .join(Document, ExtractionIndex.document_id == Document.id)
        .join(Contractor, ExtractionIndex.contractor_id == Contractor.id)
    )

    if entity_name:
        query = query.where(ExtractionIndex.entity_name.ilike(f"%{entity_name}%"))
    if year:
        query = query.where(ExtractionIndex.index_year == year)
    if index_type:
        query = query.where(ExtractionIndex.index_type == index_type)
    if contractor_id:
        query = query.where(ExtractionIndex.contractor_id == contractor_id)
    if min_contract_value is not None:
        query = query.where(ExtractionIndex.contract_value >= min_contract_value)
    if max_contract_value is not None:
        query = query.where(ExtractionIndex.contract_value <= max_contract_value)

    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    offset = (page - 1) * page_size
    query = query.order_by(ExtractionIndex.created_at.desc()).offset(offset).limit(page_size)

    result = await db.execute(query)
    index_entries = result.scalars().all()

    # Build results with document and contractor info
    items = []
    for entry in index_entries:
        doc = await db.get(Document, entry.document_id)
        contractor = None
        if doc:
            from app.models.contractor import Contractor as ContractorModel
            contractor = await db.get(ContractorModel, entry.contractor_id)

        items.append(
            ExtractionSearchResult(
                index_entry=ExtractionIndexResponse.model_validate(entry),
                document_id=entry.document_id,
                document_title=doc.title if doc else "",
                document_type=doc.document_type if doc else "",
                contractor_id=entry.contractor_id,
                contractor_name=(
                    f"{contractor.first_name} {contractor.last_name}" if contractor else ""
                ),
            )
        )

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if page_size else 0,
    )
