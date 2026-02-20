from enum import StrEnum


class DocumentType(StrEnum):
    CEDULA = "cedula"
    RUT = "rut"
    CERTIFICACION_LABORAL = "certificacion_laboral"
    CERTIFICACION_EDUCATIVA = "certificacion_educativa"
    HOJA_DE_VIDA = "hoja_de_vida"
    ANTECEDENTES_DISCIPLINARIOS = "antecedentes_disciplinarios"
    ANTECEDENTES_FISCALES = "antecedentes_fiscales"
    ANTECEDENTES_JUDICIALES = "antecedentes_judiciales"
    LIBRETA_MILITAR = "libreta_militar"
    TARJETA_PROFESIONAL = "tarjeta_profesional"
    POLIZA = "poliza"
    EXAMEN_MEDICO = "examen_medico"
    CERTIFICACION_BANCARIA = "certificacion_bancaria"
    DECLARACION_JURAMENTADA = "declaracion_juramentada"
    OTHER = "other"


class ExtractionStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    APPROVED = "approved"


class AlertStatus(StrEnum):
    NONE = "none"
    UPCOMING = "upcoming"
    WARNING = "warning"
    URGENT = "urgent"
    EXPIRED = "expired"


class TagCategory(StrEnum):
    DOCUMENT_TYPE = "document_type"
    LEGAL = "legal"
    PROCUREMENT = "procurement"
    STATUS = "status"
    CUSTOM = "custom"


class BundleStatus(StrEnum):
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DeclarationType(StrEnum):
    INHABILIDADES = "inhabilidades"
    CONFLICTO_INTERESES = "conflicto_intereses"
    TRATAMIENTO_DATOS = "tratamiento_datos"
    SEGURIDAD_SOCIAL = "seguridad_social"
    OTHER = "other"


class ContractPhase(StrEnum):
    PRE_CONTRACTUAL = "pre_contractual"
    CONTRACTUAL = "contractual"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ContractStatus(StrEnum):
    DRAFT = "draft"
    REQUERIMIENTO = "requerimiento"
    CDP_SOLICITADO = "cdp_solicitado"
    ESTUDIOS_PREVIOS = "estudios_previos"
    ESTUDIOS_SECTOR = "estudios_sector"
    INEXISTENCIA = "inexistencia"
    INVITACION = "invitacion"
    HOJA_VIDA = "hoja_vida"
    IDONEIDAD = "idoneidad"
    MINUTA = "minuta"
    FIRMADO = "firmado"
    CANCELLED = "cancelled"


class ContractDocType(StrEnum):
    REQUERIMIENTO_TECNICO = "requerimiento_tecnico"
    SOLICITUD_CDP = "solicitud_cdp"
    CDP = "cdp"
    ESTUDIOS_PREVIOS = "estudios_previos"
    ESTUDIOS_SECTOR = "estudios_sector"
    CERTIFICADO_INEXISTENCIA = "certificado_inexistencia"
    INVITACION = "invitacion"
    CERTIFICADO_IDONEIDAD = "certificado_idoneidad"
    MINUTA = "minuta"


class GenerationMethod(StrEnum):
    STATIC_TEMPLATE = "static_template"
    CLAUDE_AI = "claude_ai"
    UPLOADED = "uploaded"
