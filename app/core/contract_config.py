"""Shared contract workflow configuration.

Extracted to avoid circular imports between contract_service and pipeline.
"""

from __future__ import annotations

from app.core.enums import ContractDocType, ContractStatus, GenerationMethod

# Document dependencies map
DOCUMENT_DEPENDENCIES: dict[str, list[str]] = {
    ContractDocType.REQUERIMIENTO_TECNICO: [],
    ContractDocType.SOLICITUD_CDP: [ContractDocType.REQUERIMIENTO_TECNICO],
    ContractDocType.ESTUDIOS_PREVIOS: [ContractDocType.REQUERIMIENTO_TECNICO],
    ContractDocType.ESTUDIOS_SECTOR: [ContractDocType.ESTUDIOS_PREVIOS],
    ContractDocType.CERTIFICADO_INEXISTENCIA: [ContractDocType.REQUERIMIENTO_TECNICO],
    ContractDocType.INVITACION: [
        ContractDocType.REQUERIMIENTO_TECNICO,
        ContractDocType.SOLICITUD_CDP,
        ContractDocType.ESTUDIOS_PREVIOS,
        ContractDocType.ESTUDIOS_SECTOR,
        ContractDocType.CERTIFICADO_INEXISTENCIA,
    ],
    ContractDocType.CERTIFICADO_IDONEIDAD: [ContractDocType.INVITACION],
    ContractDocType.MINUTA: [
        ContractDocType.INVITACION,
        ContractDocType.CERTIFICADO_IDONEIDAD,
    ],
}

# Generation method for each doc type
GENERATION_METHODS: dict[str, str] = {
    ContractDocType.REQUERIMIENTO_TECNICO: GenerationMethod.STATIC_TEMPLATE,
    ContractDocType.SOLICITUD_CDP: GenerationMethod.STATIC_TEMPLATE,
    ContractDocType.CDP: GenerationMethod.UPLOADED,
    ContractDocType.ESTUDIOS_PREVIOS: GenerationMethod.CLAUDE_AI,
    ContractDocType.ESTUDIOS_SECTOR: GenerationMethod.UPLOADED,
    ContractDocType.CERTIFICADO_INEXISTENCIA: GenerationMethod.CLAUDE_AI,
    ContractDocType.INVITACION: GenerationMethod.STATIC_TEMPLATE,
    ContractDocType.CERTIFICADO_IDONEIDAD: GenerationMethod.CLAUDE_AI,
    ContractDocType.MINUTA: GenerationMethod.CLAUDE_AI,
}

# Status progression — ordered by workflow position (index = rank)
STATUS_ORDER: list[str] = [
    ContractStatus.DRAFT,
    ContractStatus.REQUERIMIENTO,
    ContractStatus.CDP_SOLICITADO,
    ContractStatus.ESTUDIOS_PREVIOS,
    ContractStatus.ESTUDIOS_SECTOR,
    ContractStatus.INEXISTENCIA,
    ContractStatus.INVITACION,
    ContractStatus.HOJA_VIDA,
    ContractStatus.IDONEIDAD,
    ContractStatus.MINUTA,
    ContractStatus.FIRMADO,
]

# Status after each document type is generated
STATUS_AFTER_DOC: dict[str, str] = {
    ContractDocType.REQUERIMIENTO_TECNICO: ContractStatus.REQUERIMIENTO,
    ContractDocType.SOLICITUD_CDP: ContractStatus.CDP_SOLICITADO,
    ContractDocType.ESTUDIOS_PREVIOS: ContractStatus.ESTUDIOS_PREVIOS,
    ContractDocType.ESTUDIOS_SECTOR: ContractStatus.ESTUDIOS_SECTOR,
    ContractDocType.CERTIFICADO_INEXISTENCIA: ContractStatus.INEXISTENCIA,
    ContractDocType.INVITACION: ContractStatus.INVITACION,
    ContractDocType.CERTIFICADO_IDONEIDAD: ContractStatus.IDONEIDAD,
    ContractDocType.MINUTA: ContractStatus.MINUTA,
}

# Pre-contractual doc types required before advancing to contractual phase
PRE_CONTRACTUAL_DOCS: set[str] = {
    ContractDocType.REQUERIMIENTO_TECNICO,
    ContractDocType.SOLICITUD_CDP,
    ContractDocType.ESTUDIOS_PREVIOS,
    ContractDocType.ESTUDIOS_SECTOR,
    ContractDocType.CERTIFICADO_INEXISTENCIA,
}
