"""Add contracts and contract_documents tables

Revision ID: 002_add_contracts
Revises:
Create Date: 2026-02-18
"""

import sqlalchemy as sa

from alembic import op

revision = "002_add_contracts"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "contracts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "contractor_id",
            sa.String(36),
            sa.ForeignKey("contractors.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("contract_number", sa.String(100), unique=True, nullable=True),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("objeto", sa.Text, nullable=False),
        sa.Column("descripcion_necesidad", sa.Text, nullable=False),
        sa.Column("obligaciones", sa.Text, nullable=True),
        sa.Column("perfil_requerido", sa.Text, nullable=True),
        sa.Column("valor_total", sa.Numeric(18, 2), nullable=False),
        sa.Column("valor_mensual", sa.Numeric(18, 2), nullable=True),
        sa.Column("plazo_meses", sa.Integer, nullable=False),
        sa.Column("rubro_presupuestal", sa.String(200), nullable=True),
        sa.Column("fuente_financiacion", sa.String(100), nullable=True),
        sa.Column("cdp_number", sa.String(100), nullable=True),
        sa.Column("cdp_date", sa.Date, nullable=True),
        sa.Column("cdp_valor", sa.Numeric(18, 2), nullable=True),
        sa.Column("phase", sa.String(30), nullable=False, server_default="pre_contractual"),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column("entidad_nombre", sa.String(300), nullable=True),
        sa.Column("entidad_nit", sa.String(20), nullable=True),
        sa.Column("dependencia", sa.String(300), nullable=True),
        sa.Column("supervisor_nombre", sa.String(300), nullable=True),
        sa.Column("supervisor_cargo", sa.String(300), nullable=True),
        sa.Column("generation_context", sa.Text, nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default="1"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_contracts_contractor", "contracts", ["contractor_id"])
    op.create_index("ix_contracts_status", "contracts", ["status"])
    op.create_index("ix_contracts_year", "contracts", ["year"])

    op.create_table(
        "contract_documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "contract_id",
            sa.String(36),
            sa.ForeignKey("contracts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "document_id",
            sa.String(36),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("contract_doc_type", sa.String(50), nullable=False),
        sa.Column("generation_method", sa.String(30), nullable=False),
        sa.Column("generation_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("claude_model_used", sa.String(100), nullable=True),
        sa.Column("claude_input_tokens", sa.Integer, nullable=True),
        sa.Column("claude_output_tokens", sa.Integer, nullable=True),
        sa.Column("processing_time_ms", sa.Integer, nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("contract_id", "contract_doc_type", name="uq_contract_doc_type"),
    )
    op.create_index("ix_contract_documents_contract", "contract_documents", ["contract_id"])


def downgrade() -> None:
    op.drop_table("contract_documents")
    op.drop_table("contracts")
