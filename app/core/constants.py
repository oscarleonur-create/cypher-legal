from __future__ import annotations

from app.core.enums import DocumentType, TagCategory

# Document types that expire and their default validity in days
EXPIRABLE_DOCUMENT_TYPES: dict[DocumentType, int] = {
    DocumentType.ANTECEDENTES_DISCIPLINARIOS: 90,
    DocumentType.ANTECEDENTES_FISCALES: 90,
    DocumentType.ANTECEDENTES_JUDICIALES: 90,
    DocumentType.CERTIFICACION_BANCARIA: 30,
    DocumentType.EXAMEN_MEDICO: 365,
    DocumentType.POLIZA: 365,
    DocumentType.DECLARACION_JURAMENTADA: 365,
}

# Auto-tags assigned based on document type
DOCUMENT_TYPE_TAGS: dict[DocumentType, list[tuple[str, TagCategory]]] = {
    DocumentType.CEDULA: [
        ("identificacion", TagCategory.DOCUMENT_TYPE),
        ("persona_natural", TagCategory.LEGAL),
    ],
    DocumentType.RUT: [
        ("tributario", TagCategory.DOCUMENT_TYPE),
        ("dian", TagCategory.LEGAL),
    ],
    DocumentType.CERTIFICACION_LABORAL: [
        ("experiencia", TagCategory.DOCUMENT_TYPE),
        ("habilitante", TagCategory.PROCUREMENT),
    ],
    DocumentType.CERTIFICACION_EDUCATIVA: [
        ("educacion", TagCategory.DOCUMENT_TYPE),
        ("habilitante", TagCategory.PROCUREMENT),
    ],
    DocumentType.HOJA_DE_VIDA: [
        ("perfil", TagCategory.DOCUMENT_TYPE),
        ("funcion_publica", TagCategory.LEGAL),
    ],
    DocumentType.ANTECEDENTES_DISCIPLINARIOS: [
        ("antecedentes", TagCategory.DOCUMENT_TYPE),
        ("procuraduria", TagCategory.LEGAL),
        ("habilitante", TagCategory.PROCUREMENT),
    ],
    DocumentType.ANTECEDENTES_FISCALES: [
        ("antecedentes", TagCategory.DOCUMENT_TYPE),
        ("contraloria", TagCategory.LEGAL),
        ("habilitante", TagCategory.PROCUREMENT),
    ],
    DocumentType.ANTECEDENTES_JUDICIALES: [
        ("antecedentes", TagCategory.DOCUMENT_TYPE),
        ("policia", TagCategory.LEGAL),
        ("habilitante", TagCategory.PROCUREMENT),
    ],
    DocumentType.TARJETA_PROFESIONAL: [
        ("profesional", TagCategory.DOCUMENT_TYPE),
        ("habilitante", TagCategory.PROCUREMENT),
    ],
    DocumentType.POLIZA: [
        ("seguro", TagCategory.DOCUMENT_TYPE),
        ("contractual", TagCategory.PROCUREMENT),
    ],
    DocumentType.EXAMEN_MEDICO: [
        ("salud", TagCategory.DOCUMENT_TYPE),
        ("habilitante", TagCategory.PROCUREMENT),
    ],
    DocumentType.CERTIFICACION_BANCARIA: [
        ("financiero", TagCategory.DOCUMENT_TYPE),
    ],
    DocumentType.LIBRETA_MILITAR: [
        ("militar", TagCategory.DOCUMENT_TYPE),
        ("habilitante", TagCategory.PROCUREMENT),
    ],
}

# Supported MIME types for upload
SUPPORTED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "image/jpeg",
    "image/png",
}

MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
