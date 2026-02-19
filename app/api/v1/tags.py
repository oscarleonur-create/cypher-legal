from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.dependencies import DBSession
from app.schemas.common import MessageResponse
from app.schemas.document import DocumentTagResponse, TagCountResponse, TagCreate
from app.services import tag_service

router = APIRouter(tags=["tags"])


@router.post(
    "/documents/{doc_id}/tags",
    response_model=DocumentTagResponse,
    status_code=201,
)
async def add_tag(doc_id: uuid.UUID, data: TagCreate, db: DBSession):
    return await tag_service.add_tag(db, doc_id, data.tag_name, data.tag_category)


@router.get("/documents/{doc_id}/tags", response_model=list[DocumentTagResponse])
async def get_tags(doc_id: uuid.UUID, db: DBSession):
    return await tag_service.get_tags(db, doc_id)


@router.delete("/documents/{doc_id}/tags/{tag_id}", response_model=MessageResponse)
async def remove_tag(doc_id: uuid.UUID, tag_id: uuid.UUID, db: DBSession):
    await tag_service.remove_tag(db, doc_id, tag_id)
    return MessageResponse(message="Tag removed")


@router.get("/tags", response_model=list[TagCountResponse])
async def list_all_tags(db: DBSession):
    return await tag_service.list_all_tags(db)
