from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import GUID, Base, JSONType, StringArray, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.contractor import Contractor
    from app.models.document import Document


class Contract(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "contracts"

    contractor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("contractors.id", ondelete="CASCADE"), nullable=False
    )
    contract_number: Mapped[str | None] = mapped_column(String(100), unique=True)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    objeto: Mapped[str] = mapped_column(Text, nullable=False)
    descripcion_necesidad: Mapped[str] = mapped_column(Text, nullable=False)
    obligaciones: Mapped[list[str] | None] = mapped_column(StringArray())
    perfil_requerido: Mapped[str | None] = mapped_column(Text)
    valor_total: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    valor_mensual: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    plazo_meses: Mapped[int] = mapped_column(Integer, nullable=False)
    rubro_presupuestal: Mapped[str | None] = mapped_column(String(200))
    fuente_financiacion: Mapped[str | None] = mapped_column(String(100))
    cdp_number: Mapped[str | None] = mapped_column(String(100))
    cdp_date: Mapped[date | None] = mapped_column(Date)
    cdp_valor: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    phase: Mapped[str] = mapped_column(String(30), default="pre_contractual", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="draft", nullable=False)
    entidad_nombre: Mapped[str | None] = mapped_column(String(300))
    entidad_nit: Mapped[str | None] = mapped_column(String(20))
    dependencia: Mapped[str | None] = mapped_column(String(300))
    supervisor_nombre: Mapped[str | None] = mapped_column(String(300))
    supervisor_cargo: Mapped[str | None] = mapped_column(String(300))
    generation_context: Mapped[dict | None] = mapped_column(JSONType())
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    contractor: Mapped[Contractor] = relationship(back_populates="contracts", lazy="raise")
    contract_documents: Mapped[list[ContractDocument]] = relationship(
        back_populates="contract", lazy="raise", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_contracts_contractor", "contractor_id"),
        Index("ix_contracts_status", "status"),
        Index("ix_contracts_year", "year"),
    )


class ContractDocument(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "contract_documents"

    contract_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("contracts.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    contract_doc_type: Mapped[str] = mapped_column(String(50), nullable=False)
    generation_method: Mapped[str] = mapped_column(String(30), nullable=False)
    generation_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    claude_model_used: Mapped[str | None] = mapped_column(String(100))
    claude_input_tokens: Mapped[int | None] = mapped_column(Integer)
    claude_output_tokens: Mapped[int | None] = mapped_column(Integer)
    processing_time_ms: Mapped[int | None] = mapped_column(Integer)
    error_message: Mapped[str | None] = mapped_column(Text)

    # Relationships
    contract: Mapped[Contract] = relationship(back_populates="contract_documents", lazy="raise")
    document: Mapped[Document] = relationship(lazy="raise")

    __table_args__ = (
        UniqueConstraint("contract_id", "contract_doc_type", name="uq_contract_doc_type"),
        Index("ix_contract_documents_contract", "contract_id"),
    )
