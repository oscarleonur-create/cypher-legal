from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ConflictError, NotFoundError
from app.models.document import DocumentTag
from app.schemas.document import DocumentTagResponse, TagCountResponse


async def add_tag(
    db: AsyncSession, doc_id: uuid.UUID, tag_name: str, tag_category: str = "custom"
) -> DocumentTagResponse:
    # Check duplicate
    existing = await db.execute(
        select(DocumentTag).where(
            DocumentTag.document_id == doc_id,
            DocumentTag.tag_name == tag_name,
        )
    )
    if existing.scalar_one_or_none():
        raise ConflictError(f"Tag '{tag_name}' already exists on this document")

    tag = DocumentTag(
        document_id=doc_id,
        tag_name=tag_name,
        tag_category=tag_category,
        is_auto_tagged=False,
    )
    db.add(tag)
    await db.flush()
    await db.refresh(tag)
    return DocumentTagResponse.model_validate(tag)


async def get_tags(db: AsyncSession, doc_id: uuid.UUID) -> list[DocumentTagResponse]:
    result = await db.execute(
        select(DocumentTag)
        .where(DocumentTag.document_id == doc_id)
        .order_by(DocumentTag.tag_name)
    )
    return [DocumentTagResponse.model_validate(t) for t in result.scalars().all()]


async def remove_tag(db: AsyncSession, doc_id: uuid.UUID, tag_id: uuid.UUID) -> None:
    tag = await db.get(DocumentTag, tag_id)
    if not tag or tag.document_id != doc_id:
        raise NotFoundError("DocumentTag", str(tag_id))
    await db.delete(tag)
    await db.flush()


async def list_all_tags(db: AsyncSession) -> list[TagCountResponse]:
    result = await db.execute(
        select(
            DocumentTag.tag_name,
            DocumentTag.tag_category,
            func.count(DocumentTag.id).label("count"),
        )
        .group_by(DocumentTag.tag_name, DocumentTag.tag_category)
        .order_by(func.count(DocumentTag.id).desc())
    )
    return [
        TagCountResponse(tag_name=row.tag_name, tag_category=row.tag_category, count=row.count)
        for row in result.all()
    ]
