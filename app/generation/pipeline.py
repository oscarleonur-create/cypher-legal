"""Document generation pipeline.

Orchestrates dependency validation, generation routing, storage, and status updates.
"""

from __future__ import annotations

import logging
import uuid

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
    # Ignore failed records — they don't block retries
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
        # Soft-delete the orphaned Document
        old_doc = await db.get(Document, old_doc_id)
        if old_doc:
            old_doc.is_active = False
        await db.flush()

    # 8. Generate content
    contract_data = _build_contract_data(contract)
    contractor_data = _build_contractor_data(contractor)

    if method == GenerationMethod.STATIC_TEMPLATE:
        content_bytes, gen_info = await _generate_static(
            doc_type, contract_data, contractor_data, request_data
        )
    else:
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
        generation_method=method or GenerationMethod.CLAUDE_AI,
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
        method=method,
    )

    return GenerateDocumentResponse(
        contract_document=ContractDocumentResponse.model_validate(contract_doc),
        message=f"Document '{doc_type}' generated successfully.",
    )


async def _generate_static(
    doc_type: str,
    contract_data: dict,
    contractor_data: dict,
    request_data: GenerateDocumentRequest,
) -> tuple[bytes, dict]:
    """Generate using docxtpl static template."""
    from app.generation.engine import render_template

    template_map = {
        ContractDocType.REQUERIMIENTO_TECNICO: "requerimiento_tecnico.docx",
        ContractDocType.SOLICITUD_CDP: "solicitud_cdp.docx",
        ContractDocType.INVITACION: "invitacion.docx",
    }

    template_name = template_map.get(doc_type)  # type: ignore[arg-type]
    if not template_name:
        raise GenerationError(f"No template defined for {doc_type}")

    context = {**contract_data, "contractor": contractor_data}
    if request_data.requisitos:
        context["requisitos"] = request_data.requisitos

    content_bytes = render_template(template_name, context)
    return content_bytes, {}


async def _generate_ai(
    doc_type: str,
    contract_data: dict,
    contractor_data: dict,
    request_data: GenerateDocumentRequest,
) -> tuple[bytes, dict]:
    """Generate using Claude AI."""
    from app.generation.claude_generator import generate_document_content

    result = await generate_document_content(
        doc_type=doc_type,
        contract_data=contract_data,
        contractor_data=contractor_data,
        additional_context=request_data.additional_context,
    )

    return result["content_bytes"], {
        "model": result["model"],
        "input_tokens": result["input_tokens"],
        "output_tokens": result["output_tokens"],
        "processing_time_ms": result["processing_time_ms"],
    }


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
        "supervisor_nombre": contract.supervisor_nombre,
        "supervisor_cargo": contract.supervisor_cargo,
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
