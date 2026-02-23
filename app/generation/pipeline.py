"""Document generation pipeline.

Orchestrates dependency validation, generation routing, storage, and status updates.
All 7 generatable doc types use Claude AI. If an entity-specific format template
exists, AI content is rendered into it; otherwise a plain DOCX fallback is produced.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.contract_config import (
    DOCUMENT_DEPENDENCIES,
    GENERATION_METHODS,
)
from app.core.enums import ContractDocType, GenerationMethod
from app.core.events import event_bus
from app.exceptions import GenerationError, NotFoundError, WorkflowError
from app.generation.format_resolver import get_format_template_path, resolve_entity_slug
from app.models.contract import Contract, ContractDocument
from app.models.contractor import Contractor
from app.models.document import Document, DocumentVersion
from app.schemas.contract import (
    ContractDocumentResponse,
    GenerateDocumentRequest,
    GenerateDocumentResponse,
)
from app.services.storage_service import BaseStorageService

logger = logging.getLogger(__name__)


async def generate_contract_document(
    db: AsyncSession,
    storage: BaseStorageService,
    contract_id: uuid.UUID,
    doc_type: str,
    request_data: GenerateDocumentRequest,
) -> GenerateDocumentResponse:
    """Full pipeline: validate -> generate -> store -> update status."""
    from app.services.contract_service import advance_status, maybe_advance_phase

    # 1. Load contract with relationships
    result = await db.execute(
        select(Contract)
        .where(Contract.id == contract_id, Contract.is_active.is_(True))
        .options(selectinload(Contract.contract_documents))
    )
    contract = result.scalar_one_or_none()
    if not contract:
        raise NotFoundError("Contract", str(contract_id))

    # Load contractor with dossier data for AI prompts
    contractor_result = await db.execute(
        select(Contractor)
        .where(Contractor.id == contract.contractor_id)
        .options(
            selectinload(Contractor.work_experiences),
            selectinload(Contractor.documents).selectinload(Document.versions),
        )
    )
    contractor = contractor_result.scalar_one_or_none()
    if not contractor:
        raise NotFoundError("Contractor", str(contract.contractor_id))

    # 1b. Auto-extract unprocessed hoja_de_vida before generating
    extracted = await _ensure_hoja_de_vida_extracted(db, storage, contractor)
    if extracted:
        # Reload contractor to pick up auto-populated profile + work experiences
        contractor_result = await db.execute(
            select(Contractor)
            .where(Contractor.id == contract.contractor_id)
            .options(
                selectinload(Contractor.work_experiences),
                selectinload(Contractor.documents).selectinload(Document.versions),
            )
        )
        contractor = contractor_result.scalar_one_or_none()

    # 2. Validate doc type
    try:
        ContractDocType(doc_type)
    except ValueError:
        raise WorkflowError(f"Invalid document type: {doc_type}")

    # 3. Check generation method — uploaded docs can't be generated
    method = GENERATION_METHODS.get(doc_type)
    if method == GenerationMethod.UPLOADED:
        raise WorkflowError(
            f"Document type '{doc_type}' must be uploaded, not generated. "
            "Use the attach endpoint instead."
        )

    # 4. Check if already exists (unless force_regenerate)
    existing_docs = {
        cd.contract_doc_type: cd
        for cd in contract.contract_documents
    }
    existing_completed = {
        cd.contract_doc_type: cd
        for cd in contract.contract_documents
        if cd.generation_status == "completed"
    }
    if doc_type in existing_completed and not request_data.force_regenerate:
        raise WorkflowError(
            f"Document type '{doc_type}' already exists. "
            "Use force_regenerate=true or the regenerate endpoint."
        )

    # 5. Validate dependencies
    deps = DOCUMENT_DEPENDENCIES.get(doc_type, [])
    completed_types = set(existing_completed.keys())
    missing_deps = [d for d in deps if d not in completed_types]
    if missing_deps:
        raise WorkflowError(
            f"Missing required documents before generating '{doc_type}': "
            f"{', '.join(missing_deps)}"
        )

    # 6. Apply request data to contract if provided
    if request_data.rubro_presupuestal:
        contract.rubro_presupuestal = request_data.rubro_presupuestal
    if request_data.fuente_financiacion:
        contract.fuente_financiacion = request_data.fuente_financiacion

    # 7. If regenerating or retrying after failure, clean up old records
    if doc_type in existing_docs:
        old_cd = existing_docs[doc_type]
        old_doc_id = old_cd.document_id
        await db.delete(old_cd)
        old_doc = await db.get(Document, old_doc_id)
        if old_doc:
            old_doc.is_active = False
        await db.flush()

    # 8. Unified generation: resolve entity format → Claude AI → render
    contract_data = _build_contract_data(contract)
    contractor_data = _build_contractor_data(contractor)

    content_bytes, gen_info = await _generate_ai(
        doc_type, contract_data, contractor_data, request_data
    )

    # 9. Store as Document + DocumentVersion
    filename = f"{doc_type}_{contract_id.hex[:8]}.docx"
    file_hash = storage.compute_hash(content_bytes)
    stored_filename, file_path = await storage.save_file(
        content_bytes, contract.contractor_id, filename
    )

    doc = Document(
        contractor_id=contract.contractor_id,
        title=_get_doc_title(doc_type, contract),
        document_type=f"contract_{doc_type}",
        description=f"Generated {doc_type} for contract {contract.id}",
    )
    db.add(doc)
    await db.flush()

    version = DocumentVersion(
        document_id=doc.id,
        version_number=1,
        original_filename=filename,
        stored_filename=stored_filename,
        file_path=file_path,
        file_size_bytes=len(content_bytes),
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        file_hash=file_hash,
    )
    db.add(version)
    await db.flush()

    doc.current_version_id = version.id

    # 10. Create ContractDocument record
    contract_doc = ContractDocument(
        contract_id=contract.id,
        document_id=doc.id,
        contract_doc_type=doc_type,
        generation_method=GenerationMethod.CLAUDE_AI,
        generation_status="completed",
        claude_model_used=gen_info.get("model"),
        claude_input_tokens=gen_info.get("input_tokens"),
        claude_output_tokens=gen_info.get("output_tokens"),
        processing_time_ms=gen_info.get("processing_time_ms"),
    )
    db.add(contract_doc)

    # 11. Update contract status (forward-only)
    advance_status(contract, doc_type)

    await maybe_advance_phase(db, contract)
    await db.flush()
    await db.refresh(contract_doc)

    event_bus.emit_background(
        "contract.document_generated",
        contract_id=contract.id,
        doc_type=doc_type,
        method=GenerationMethod.CLAUDE_AI,
    )

    return GenerateDocumentResponse(
        contract_document=ContractDocumentResponse.model_validate(contract_doc),
        message=f"Document '{doc_type}' generated successfully.",
    )


async def _generate_ai(
    doc_type: str,
    contract_data: dict,
    contractor_data: dict,
    request_data: GenerateDocumentRequest,
) -> tuple[bytes, dict]:
    """Generate using Claude AI, then render into entity format template or fallback."""
    from app.generation.claude_generator import generate_document_content
    from app.generation.engine import render_format_template, render_from_text

    # Resolve entity format template
    entity_slug = resolve_entity_slug(contract_data.get("entidad_nombre"))
    format_path = None
    template_vars: list[str] | None = None

    if entity_slug:
        format_path = get_format_template_path(entity_slug, doc_type)
        if format_path:
            from app.generation.engine import get_template_variables
            template_vars = list(get_template_variables(format_path))

    # Call Claude AI
    result = await generate_document_content(
        doc_type=doc_type,
        contract_data=contract_data,
        contractor_data=contractor_data,
        additional_context=request_data.additional_context,
        template_vars=template_vars,
    )

    ai_content = result.get("ai_content") or {}
    gen_info = {
        "model": result["model"],
        "input_tokens": result["input_tokens"],
        "output_tokens": result["output_tokens"],
        "processing_time_ms": result["processing_time_ms"],
    }

    # If format template exists and AI returned JSON content, render into format
    if format_path and ai_content:
        context = _build_template_context(contract_data, contractor_data, ai_content)
        try:
            content_bytes = render_format_template(format_path, context)
            return content_bytes, gen_info
        except Exception:
            logger.warning(
                "Format template rendering failed for %s/%s, falling back to plain DOCX",
                entity_slug, doc_type, exc_info=True,
            )

    # Fallback: if Claude already produced content_bytes (section-parsed), use that
    if result.get("content_bytes"):
        return result["content_bytes"], gen_info

    # Last resort: render ai_content as plain DOCX sections
    from app.generation.claude_generator import PROMPT_BUILDERS
    builder = PROMPT_BUILDERS.get(doc_type)
    title = builder.get_document_title(contract_data) if builder else doc_type
    sections = [
        {"title": k.replace("_", " ").title(), "content": str(v), "level": 1}
        for k, v in ai_content.items()
    ]
    metadata = {"title": title, "subtitle": contract_data.get("entidad_nombre", "")}
    content_bytes = render_from_text(sections, metadata)
    return content_bytes, gen_info


def _build_template_context(
    contract_data: dict[str, Any],
    contractor_data: dict[str, Any],
    ai_content: dict[str, Any],
) -> dict[str, Any]:
    """Merge contract data + contractor data + AI-generated content into a single context."""
    from datetime import date

    context: dict[str, Any] = {}
    # Flat contract fields
    context.update(contract_data)
    # Contractor as nested dict
    context["contractor"] = contractor_data
    # Convenience shortcuts
    context["contractor_nombre"] = (
        f"{contractor_data.get('first_name', '')} {contractor_data.get('last_name', '')}".strip()
    )
    context["contractor_cedula"] = contractor_data.get("cedula_number", "")
    context["contractor_profesion"] = contractor_data.get("profession", "")
    context["contractor_tarjeta"] = contractor_data.get("professional_card_number", "")
    context["contractor_email"] = contractor_data.get("email", "")
    context["contractor_telefono"] = contractor_data.get("phone", "")
    context["contractor_direccion"] = contractor_data.get("address", "")
    specs = contractor_data.get("specializations") or []
    context["contractor_especializaciones"] = ", ".join(specs) if specs else "N/A"
    # Obligaciones as formatted text
    obligaciones = contract_data.get("obligaciones") or []
    context["obligaciones_texto"] = "\n".join(
        f"{i + 1}. {o}" for i, o in enumerate(obligaciones)
    )
    # Supervisor defaults to ordenador del gasto
    context.setdefault("supervisor_nombre", contract_data.get("ordenador_nombre", ""))
    context.setdefault("supervisor_cargo", contract_data.get("ordenador_cargo", ""))
    # Ordenador shortcut
    context.setdefault("ordenador_gasto", (
        f"{contract_data.get('ordenador_nombre', '')} - {contract_data.get('ordenador_cargo', '')}"
    ))
    # Responsable tecnico defaults to ordenador
    context.setdefault("responsable_tecnico", contract_data.get("ordenador_nombre", ""))
    context.setdefault("responsable_tecnico_cargo", contract_data.get("ordenador_cargo", ""))
    # Date/city
    today = date.today()
    context.setdefault("fecha", today.strftime("%d de %B de %Y").replace(
        "January", "enero").replace("February", "febrero").replace("March", "marzo"
    ).replace("April", "abril").replace("May", "mayo").replace("June", "junio"
    ).replace("July", "julio").replace("August", "agosto").replace("September", "septiembre"
    ).replace("October", "octubre").replace("November", "noviembre").replace("December", "diciembre"))
    context.setdefault("ciudad", "Bucaramanga")
    # AI-generated prose fields
    context.update(ai_content)
    return context


def _build_contract_data(contract: Contract) -> dict:
    return {
        "id": str(contract.id),
        "contract_number": contract.contract_number,
        "year": contract.year,
        "objeto": contract.objeto,
        "descripcion_necesidad": contract.descripcion_necesidad,
        "obligaciones": contract.obligaciones or [],
        "perfil_requerido": contract.perfil_requerido,
        "valor_total": str(contract.valor_total),
        "valor_mensual": str(contract.valor_mensual) if contract.valor_mensual else None,
        "plazo_meses": contract.plazo_meses,
        "rubro_presupuestal": contract.rubro_presupuestal,
        "fuente_financiacion": contract.fuente_financiacion,
        "cdp_number": contract.cdp_number,
        "cdp_date": str(contract.cdp_date) if contract.cdp_date else None,
        "cdp_valor": str(contract.cdp_valor) if contract.cdp_valor else None,
        "entidad_nombre": contract.entidad_nombre,
        "entidad_nit": contract.entidad_nit,
        "dependencia": contract.dependencia,
        "ordenador_nombre": contract.ordenador_nombre,
        "ordenador_cargo": contract.ordenador_cargo,
    }


_DOSSIER_DOC_TYPES = {
    "hoja_de_vida",
    "certificacion_laboral",
    "certificacion_educativa",
    "tarjeta_profesional",
}
_DOSSIER_TEXT_CAP = 3_000


def _build_contractor_data(contractor: Contractor) -> dict:
    data = {
        "id": str(contractor.id),
        "first_name": contractor.first_name,
        "last_name": contractor.last_name,
        "cedula_number": contractor.cedula_number,
        "email": contractor.email,
        "phone": contractor.phone,
        "address": contractor.address,
        "profession": contractor.profession,
        "professional_card_number": contractor.professional_card_number,
        "specializations": contractor.specializations or [],
    }

    # Work experiences (structured, small per record)
    data["work_experiences"] = [
        {
            "entity_name": we.entity_name,
            "position_title": we.position_title,
            "contract_object": we.contract_object,
            "contract_value": str(we.contract_value) if we.contract_value else None,
            "start_date": str(we.start_date) if we.start_date else None,
            "end_date": str(we.end_date) if we.end_date else None,
            "duration_months": we.duration_months,
        }
        for we in contractor.work_experiences
    ]

    # Dossier texts — extracted text from relevant uploaded documents
    dossier_texts: dict[str, str] = {}
    for doc in contractor.documents:
        if doc.document_type not in _DOSSIER_DOC_TYPES or not doc.is_active:
            continue
        for ver in doc.versions:
            if ver.extracted_text:
                dossier_texts[doc.document_type] = ver.extracted_text[:_DOSSIER_TEXT_CAP]
                break  # use first version with text
    data["dossier_texts"] = dossier_texts

    return data


async def _ensure_hoja_de_vida_extracted(
    db: AsyncSession,
    storage: BaseStorageService,
    contractor: Contractor,
) -> bool:
    """Ensure the latest hoja_de_vida version has been extracted.

    Triggers extraction if no extraction exists or a newer version was uploaded.
    Returns True if extraction was run (caller should reload contractor).
    """
    from app.models.extraction import Extraction
    from app.parsing.pipeline import run_extraction_pipeline

    for doc in contractor.documents:
        if doc.document_type != "hoja_de_vida" or not doc.is_active:
            continue

        # Find latest version with a file
        latest_version = None
        for ver in sorted(doc.versions, key=lambda v: v.version_number, reverse=True):
            if ver.file_path:
                latest_version = ver
                break

        if not latest_version:
            return False

        # Check if this specific version has already been extracted
        result = await db.execute(
            select(Extraction.id)
            .where(
                Extraction.document_id == doc.id,
                Extraction.document_version_id == latest_version.id,
            )
            .limit(1)
        )
        if result.scalar_one_or_none() is not None:
            return False  # latest version already extracted

        logger.info(
            "Auto-extracting hoja_de_vida %s (version %s) for contractor %s",
            doc.id, latest_version.version_number, contractor.id,
        )
        try:
            await run_extraction_pipeline(db, storage, doc, latest_version)
            return True
        except Exception:
            logger.warning(
                "Auto-extraction of hoja_de_vida %s failed, continuing without it",
                doc.id, exc_info=True,
            )
            return False

    return False


def _get_doc_title(doc_type: str, contract: Contract) -> str:
    titles = {
        ContractDocType.REQUERIMIENTO_TECNICO: "Requerimiento Técnico",
        ContractDocType.SOLICITUD_CDP: "Solicitud de CDP",
        ContractDocType.ESTUDIOS_PREVIOS: "Estudios Previos",
        ContractDocType.ESTUDIOS_SECTOR: "Estudios del Sector",
        ContractDocType.CERTIFICADO_INEXISTENCIA: "Certificado de Inexistencia",
        ContractDocType.INVITACION: "Invitación",
        ContractDocType.CERTIFICADO_IDONEIDAD: "Certificado de Idoneidad",
        ContractDocType.MINUTA: "Minuta del Contrato",
    }
    base = titles.get(doc_type, doc_type)  # type: ignore[arg-type]
    return f"{base} - {contract.objeto[:80]}" if contract.objeto else base
