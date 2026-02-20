from __future__ import annotations

import uuid
from decimal import Decimal

from fastapi import APIRouter, Query

from app.dependencies import DBSession
from app.schemas.common import PaginatedResponse
from app.schemas.extraction import (
    AlertResponse,
    ExtractionApproveRequest,
    ExtractionDetailResponse,
    ExtractionResponse,
    ExtractionSearchResult,
)
from app.services import alert_service, document_service, extraction_service
from app.services.storage_service import get_storage_service

router = APIRouter(tags=["extractions"])


@router.post(
    "/documents/{doc_id}/extract",
    response_model=ExtractionDetailResponse,
    status_code=201,
)
async def trigger_extraction(doc_id: uuid.UUID, db: DBSession):
    from app.parsing.pipeline import run_extraction_pipeline

    doc = await document_service.get_document_model(db, doc_id)
    assert doc.current_version_id is not None
    version = await document_service.get_version(db, doc_id, doc.current_version_id)
    storage = get_storage_service()

    await run_extraction_pipeline(db, storage, doc, version)

    # Return the latest extraction
    extractions = await extraction_service.list_extractions(db, doc_id)
    if extractions:
        return await extraction_service.get_extraction_detail(db, extractions[0].id)
    raise Exception("Extraction was not created")


@router.get(
    "/documents/{doc_id}/extractions",
    response_model=list[ExtractionResponse],
)
async def list_extractions(doc_id: uuid.UUID, db: DBSession):
    return await extraction_service.list_extractions(db, doc_id)


@router.get(
    "/extractions/{extraction_id}",
    response_model=ExtractionDetailResponse,
)
async def get_extraction(extraction_id: uuid.UUID, db: DBSession):
    return await extraction_service.get_extraction_detail(db, extraction_id)


@router.post(
    "/extractions/{extraction_id}/approve",
    response_model=ExtractionDetailResponse,
)
async def approve_extraction(
    extraction_id: uuid.UUID, data: ExtractionApproveRequest, db: DBSession
):
    return await extraction_service.approve_extraction(db, extraction_id, data.corrections)


@router.get(
    "/search/extractions",
    response_model=PaginatedResponse[ExtractionSearchResult],
)
async def search_extractions(
    db: DBSession,
    entity_name: str | None = Query(None),
    year: int | None = Query(None),
    index_type: str | None = Query(None),
    contractor_id: uuid.UUID | None = Query(None),
    min_contract_value: Decimal | None = Query(None),
    max_contract_value: Decimal | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return await extraction_service.search_extractions(
        db=db,
        entity_name=entity_name,
        year=year,
        index_type=index_type,
        contractor_id=contractor_id,
        min_contract_value=min_contract_value,
        max_contract_value=max_contract_value,
        page=page,
        page_size=page_size,
    )


# --- Alerts ---


@router.get(
    "/contractors/{contractor_id}/alerts",
    response_model=list[AlertResponse],
    tags=["alerts"],
)
async def get_contractor_alerts(contractor_id: uuid.UUID, db: DBSession):
    return await alert_service.get_contractor_alerts(db, contractor_id)


@router.get("/alerts/expiring", response_model=list[AlertResponse], tags=["alerts"])
async def get_all_expiring(db: DBSession):
    return await alert_service.get_all_expiring_alerts(db)
