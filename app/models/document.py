from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import GUID, Base, JSONType, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.contractor import Contractor
    from app.models.extraction import Extraction


class Document(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "documents"

    contractor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("contractors.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    document_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expiration_alert_status: Mapped[str] = mapped_column(String(20), default="none")
    current_version_id: Mapped[uuid.UUID | None] = mapped_column(GUID())
    bundle_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("upload_bundles.id", ondelete="SET NULL")
    )
    bundle_page_start: Mapped[int | None] = mapped_column(Integer)
    bundle_page_end: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships — lazy="raise" by default; use selectinload() explicitly in queries
    contractor: Mapped[Contractor] = relationship(back_populates="documents", lazy="raise")
    versions: Mapped[list[DocumentVersion]] = relationship(
        back_populates="document", lazy="raise", cascade="all, delete-orphan"
    )
    tags: Mapped[list[DocumentTag]] = relationship(
        back_populates="document", lazy="raise", cascade="all, delete-orphan"
    )
    extractions: Mapped[list[Extraction]] = relationship(
        back_populates="document", lazy="raise"
    )
    bundle: Mapped[UploadBundle | None] = relationship(
        back_populates="documents", lazy="raise"
    )

    __table_args__ = (
        Index("ix_documents_contractor", "contractor_id"),
        Index("ix_documents_expires", "expires_at"),
    )


class DocumentVersion(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "document_versions"

    document_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text)
    page_count: Mapped[int | None] = mapped_column(Integer)
    upload_note: Mapped[str | None] = mapped_column(Text)

    # Relationships
    document: Mapped[Document] = relationship(back_populates="versions", lazy="raise")

    __table_args__ = (
        Index("ix_document_versions_document", "document_id"),
        Index("ix_document_versions_hash", "file_hash"),
    )


class DocumentTag(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "document_tags"

    document_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    tag_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    tag_category: Mapped[str] = mapped_column(String(50), nullable=False)
    is_auto_tagged: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    document: Mapped[Document] = relationship(back_populates="tags", lazy="raise")

    __table_args__ = (
        UniqueConstraint("document_id", "tag_name", name="uq_document_tag"),
        Index("ix_document_tags_document", "document_id"),
    )


class UploadBundle(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "upload_bundles"

    contractor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("contractors.id", ondelete="CASCADE"), nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    page_count: Mapped[int | None] = mapped_column(Integer)
    documents_detected: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="processing", nullable=False)
    detection_result: Mapped[dict | None] = mapped_column(JSONType())

    # Relationships
    contractor: Mapped[Contractor] = relationship(back_populates="upload_bundles", lazy="raise")
    documents: Mapped[list[Document]] = relationship(back_populates="bundle", lazy="raise")

    __table_args__ = (Index("ix_upload_bundles_contractor", "contractor_id"),)
