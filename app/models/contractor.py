from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import GUID, Base, JSONType, StringArray, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.contract import Contract
    from app.models.document import Document, UploadBundle


class Contractor(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "contractors"

    cedula_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    nit: Mapped[str | None] = mapped_column(String(20))
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    phone: Mapped[str | None] = mapped_column(String(20))
    city: Mapped[str | None] = mapped_column(String(100))
    department: Mapped[str | None] = mapped_column(String(100))
    address: Mapped[str | None] = mapped_column(Text)
    profession: Mapped[str | None] = mapped_column(String(200))
    professional_card_number: Mapped[str | None] = mapped_column(String(50))
    specializations: Mapped[list[str] | None] = mapped_column(StringArray())
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships — lazy="raise" by default; use selectinload() explicitly in queries
    documents: Mapped[list[Document]] = relationship(
        back_populates="contractor", lazy="raise", cascade="all, delete-orphan"
    )
    work_experiences: Mapped[list[WorkExperience]] = relationship(
        back_populates="contractor", lazy="raise", cascade="all, delete-orphan"
    )
    recurring_declarations: Mapped[list[RecurringDeclaration]] = relationship(
        back_populates="contractor", lazy="raise", cascade="all, delete-orphan"
    )
    upload_bundles: Mapped[list[UploadBundle]] = relationship(
        back_populates="contractor", lazy="raise"
    )
    contracts: Mapped[list[Contract]] = relationship(back_populates="contractor", lazy="raise")

    __table_args__ = (Index("ix_contractors_name", "first_name", "last_name"),)


class WorkExperience(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "work_experiences"

    contractor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("contractors.id", ondelete="CASCADE"), nullable=False
    )
    entity_name: Mapped[str] = mapped_column(String(300), nullable=False)
    entity_nit: Mapped[str | None] = mapped_column(String(20))
    entity_type: Mapped[str | None] = mapped_column(String(50))
    position_title: Mapped[str] = mapped_column(String(300), nullable=False)
    contract_object: Mapped[str | None] = mapped_column(Text)
    contract_number: Mapped[str | None] = mapped_column(String(100))
    contract_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="COP")
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    duration_months: Mapped[int | None] = mapped_column()
    source_document_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("documents.id", ondelete="SET NULL")
    )
    was_extracted: Mapped[bool] = mapped_column(Boolean, default=False)
    keywords: Mapped[list[str] | None] = mapped_column(StringArray())

    # Relationships
    contractor: Mapped[Contractor] = relationship(back_populates="work_experiences", lazy="raise")
    source_document: Mapped[Document | None] = relationship(lazy="raise")

    __table_args__ = (
        Index("ix_work_experiences_contractor", "contractor_id"),
        Index("ix_work_experiences_entity", "entity_name"),
    )


class RecurringDeclaration(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "recurring_declarations"

    contractor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("contractors.id", ondelete="CASCADE"), nullable=False
    )
    declaration_type: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    template_data: Mapped[dict | None] = mapped_column(JSONType())
    last_document_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), ForeignKey("documents.id", ondelete="SET NULL")
    )

    # Relationships
    contractor: Mapped[Contractor] = relationship(
        back_populates="recurring_declarations", lazy="raise"
    )
    last_document: Mapped[Document | None] = relationship(lazy="raise")

    __table_args__ = (Index("ix_recurring_declarations_contractor", "contractor_id"),)
