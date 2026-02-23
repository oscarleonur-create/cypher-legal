from __future__ import annotations

import json
import logging
import math
import uuid
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.enums import ExtractionStatus
from app.exceptions import NotFoundError
from app.models.contractor import Contractor, WorkExperience
from app.models.document import Document
from app.models.extraction import Extraction, ExtractionField, ExtractionIndex
from app.schemas.common import PaginatedResponse
from app.schemas.extraction import (
    ExtractionDetailResponse,
    ExtractionIndexResponse,
    ExtractionResponse,
    ExtractionSearchResult,
)

logger = logging.getLogger(__name__)


def _parse_date(s: str | None):
    """Parse a YYYY-MM-DD string into a date, or None."""
    from datetime import date

    if not s:
        return None
    try:
        parts = s.split("-")
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    except (ValueError, IndexError):
        return None


def _parse_contract_value(raw: str | None) -> Decimal | None:
    if not raw:
        return None
    try:
        return Decimal(str(raw))
    except (InvalidOperation, ValueError):
        return None


def _build_work_experience(
    contractor_id: uuid.UUID,
    data: dict,
    source_document_id: uuid.UUID | None = None,
) -> WorkExperience:
    """Build a WorkExperience from a flat dict of extracted fields."""
    return WorkExperience(
        contractor_id=contractor_id,
        entity_name=data["entity_name"],
        entity_nit=data.get("entity_nit"),
        entity_type=data.get("entity_type"),
        position_title=data["position_title"],
        contract_object=data.get("contract_object"),
        contract_number=data.get("contract_number"),
        contract_value=_parse_contract_value(data.get("contract_value")),
        currency=data.get("currency", "COP"),
        start_date=_parse_date(data.get("start_date")),
        end_date=_parse_date(data.get("end_date")),
        duration_months=data.get("duration_months"),
        source_document_id=source_document_id,
        was_extracted=True,
        keywords=data.get("keywords", []),
    )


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
            db.add(
                ExtractionIndex(
                    extraction_id=extraction.id,
                    document_id=document.id,
                    contractor_id=contractor_id,
                    index_type="person",
                    index_value=person,
                )
            )

    # Index organizations
    for org in data.get("organizations", []):
        if org:
            db.add(
                ExtractionIndex(
                    extraction_id=extraction.id,
                    document_id=document.id,
                    contractor_id=contractor_id,
                    index_type="organization",
                    index_value=org,
                    entity_name=org,
                )
            )

    # Index ID numbers
    for id_num in data.get("id_numbers", []):
        if id_num:
            db.add(
                ExtractionIndex(
                    extraction_id=extraction.id,
                    document_id=document.id,
                    contractor_id=contractor_id,
                    index_type="id_number",
                    index_value=id_num,
                )
            )

    # Index cedula/NIT from specific fields
    for field in ("cedula_number", "nit"):
        value = data.get(field)
        if value:
            db.add(
                ExtractionIndex(
                    extraction_id=extraction.id,
                    document_id=document.id,
                    contractor_id=contractor_id,
                    index_type="id_number",
                    index_value=str(value),
                )
            )

    await db.flush()


async def auto_populate_work_experience(
    db: AsyncSession, document: Document, data: dict, document_type: str
) -> None:
    """Auto-populate WorkExperience from certificacion_laboral extractions."""
    if document_type != "certificacion_laboral":
        return
    if not data.get("entity_name") or not data.get("position_title"):
        return

    db.add(_build_work_experience(document.contractor_id, data, document.id))
    await db.flush()


async def auto_populate_from_hoja_de_vida(
    db: AsyncSession, document: Document, data: dict, document_type: str
) -> None:
    """Auto-populate contractor profile and work experiences from hoja_de_vida extraction.

    On re-extraction (newer CV version), profile fields are overwritten with new values
    and previously extracted work experiences from this document are replaced.
    """
    if document_type != "hoja_de_vida":
        return

    contractor = await db.get(Contractor, document.contractor_id)
    if not contractor:
        return

    # --- Update contractor profile (overwrite with extracted values) ---
    for field in ("phone", "city", "department", "address", "profession", "professional_card_number"):
        value = data.get(field)
        if value:
            setattr(contractor, field, value)

    extracted_specs = data.get("specializations", [])
    if extracted_specs:
        contractor.specializations = extracted_specs

    # --- Replace old extracted work experiences from this document ---
    old_experiences = await db.execute(
        select(WorkExperience).where(
            WorkExperience.source_document_id == document.id,
            WorkExperience.was_extracted.is_(True),
        )
    )
    for old_exp in old_experiences.scalars().all():
        await db.delete(old_exp)

    # --- Create new WorkExperience records ---
    work_experiences = data.get("work_experiences", [])
    created = 0
    for we in work_experiences:
        if not we.get("entity_name") or not we.get("position_title"):
            continue
        db.add(_build_work_experience(document.contractor_id, we, document.id))
        created += 1

    await db.flush()
    logger.info(
        "Auto-populated contractor %s from hoja_de_vida: %d work experiences",
        document.contractor_id,
        created,
    )


# --- Query functions ---


async def list_extractions(db: AsyncSession, document_id: uuid.UUID) -> list[ExtractionResponse]:
    result = await db.execute(
        select(Extraction)
        .where(Extraction.document_id == document_id)
        .order_by(Extraction.created_at.desc())
    )
    return [ExtractionResponse.model_validate(e) for e in result.scalars().all()]


async def get_extraction_detail(
    db: AsyncSession, extraction_id: uuid.UUID
) -> ExtractionDetailResponse:
    result = await db.execute(
        select(Extraction)
        .where(Extraction.id == extraction_id)
        .options(
            selectinload(Extraction.fields),
            selectinload(Extraction.index_entries),
        )
    )
    extraction = result.scalar_one_or_none()
    if not extraction:
        raise NotFoundError("Extraction", str(extraction_id))
    return ExtractionDetailResponse.model_validate(extraction)


async def approve_extraction(
    db: AsyncSession, extraction_id: uuid.UUID, corrections: dict[str, str] | None = None
) -> ExtractionDetailResponse:
    result = await db.execute(
        select(Extraction)
        .where(Extraction.id == extraction_id)
        .options(
            selectinload(Extraction.fields),
            selectinload(Extraction.index_entries),
        )
    )
    extraction = result.scalar_one_or_none()
    if not extraction:
        raise NotFoundError("Extraction", str(extraction_id))

    extraction.status = ExtractionStatus.APPROVED

    if corrections:
        # Build a lookup of existing fields
        existing_fields = {f.field_name: f for f in extraction.fields}
        for field_name, new_value in corrections.items():
            if field_name in existing_fields:
                existing_fields[field_name].normalized_value = new_value
            else:
                db.add(
                    ExtractionField(
                        extraction_id=extraction_id,
                        field_name=field_name,
                        field_value=new_value,
                        field_type="string",
                        normalized_value=new_value,
                    )
                )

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
    # Use a joined query to avoid N+1
    query = (
        select(
            ExtractionIndex,
            Document.title.label("doc_title"),
            Document.document_type.label("doc_type"),
            Contractor.first_name,
            Contractor.last_name,
        )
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
    rows = result.all()

    items = [
        ExtractionSearchResult(
            index_entry=ExtractionIndexResponse.model_validate(row.ExtractionIndex),
            document_id=row.ExtractionIndex.document_id,
            document_title=row.doc_title,
            document_type=row.doc_type,
            contractor_id=row.ExtractionIndex.contractor_id,
            contractor_name=f"{row.first_name} {row.last_name}",
        )
        for row in rows
    ]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if page_size else 0,
    )
