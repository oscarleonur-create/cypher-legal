from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import GUID, Base, JSONType, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.document import Document, DocumentVersion


class Extraction(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "extractions"

    document_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    document_version_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    extraction_type: Mapped[str] = mapped_column(String(50), nullable=False)
    claude_model_used: Mapped[str | None] = mapped_column(String(100))
    claude_input_tokens: Mapped[int | None] = mapped_column(Integer)
    claude_output_tokens: Mapped[int | None] = mapped_column(Integer)
    processing_time_ms: Mapped[int | None] = mapped_column(Integer)
    raw_response: Mapped[dict | None] = mapped_column(JSONType())
    error_message: Mapped[str | None] = mapped_column(Text)
    confidence_score: Mapped[float | None] = mapped_column(Float)

    # Relationships — lazy="raise" by default
    document: Mapped[Document] = relationship(back_populates="extractions", lazy="raise")
    document_version: Mapped[DocumentVersion] = relationship(lazy="raise")
    fields: Mapped[list[ExtractionField]] = relationship(
        back_populates="extraction", lazy="raise", cascade="all, delete-orphan"
    )
    index_entries: Mapped[list[ExtractionIndex]] = relationship(
        back_populates="extraction", lazy="raise", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_extractions_document", "document_id"),
        Index("ix_extractions_status", "status"),
    )


class ExtractionField(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "extraction_fields"

    extraction_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("extractions.id", ondelete="CASCADE"), nullable=False
    )
    field_name: Mapped[str] = mapped_column(String(100), nullable=False)
    field_value: Mapped[str | None] = mapped_column(Text)
    field_type: Mapped[str] = mapped_column(String(50), default="string")
    confidence: Mapped[float | None] = mapped_column(Float)
    normalized_value: Mapped[str | None] = mapped_column(Text)

    # Relationships
    extraction: Mapped[Extraction] = relationship(back_populates="fields", lazy="raise")

    __table_args__ = (
        Index("ix_extraction_fields_extraction", "extraction_id"),
        Index("ix_extraction_fields_name", "field_name"),
    )


class ExtractionIndex(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "extraction_index"

    extraction_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("extractions.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    contractor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("contractors.id", ondelete="CASCADE"), nullable=False
    )
    index_type: Mapped[str] = mapped_column(String(50), nullable=False)
    index_value: Mapped[str] = mapped_column(String(500), nullable=False)
    index_year: Mapped[int | None] = mapped_column(Integer)
    entity_name: Mapped[str | None] = mapped_column(String(300))
    contract_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))

    # Relationships
    extraction: Mapped[Extraction] = relationship(back_populates="index_entries", lazy="raise")

    __table_args__ = (
        Index("ix_extraction_index_type_value", "index_type", "index_value"),
        Index("ix_extraction_index_contractor", "contractor_id"),
        Index("ix_extraction_index_entity", "entity_name"),
        Index("ix_extraction_index_year", "index_year"),
    )
