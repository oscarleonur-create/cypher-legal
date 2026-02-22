from __future__ import annotations

from pydantic import BaseModel

# --- Per-document-type extraction schemas ---


class CedulaExtraction(BaseModel):
    full_name: str | None = None
    cedula_number: str | None = None
    date_of_birth: str | None = None
    place_of_birth: str | None = None
    issue_date: str | None = None
    blood_type: str | None = None


class RUTExtraction(BaseModel):
    full_name: str | None = None
    nit: str | None = None
    economic_activity_codes: list[str] = []
    tax_regime: str | None = None
    address: str | None = None
    city: str | None = None
    department: str | None = None


class CertificacionLaboralExtraction(BaseModel):
    entity_name: str | None = None
    entity_nit: str | None = None
    entity_type: str | None = None
    position_title: str | None = None
    contract_object: str | None = None
    contract_number: str | None = None
    contract_value: str | None = None
    currency: str = "COP"
    start_date: str | None = None
    end_date: str | None = None
    duration_months: int | None = None
    keywords: list[str] = []
    issuer_name: str | None = None
    issue_date: str | None = None


class EducationEntry(BaseModel):
    institution: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    start_year: int | None = None
    end_year: int | None = None


class WorkExperienceEntry(BaseModel):
    entity_name: str | None = None
    entity_nit: str | None = None
    entity_type: str | None = None  # "public" or "private"
    position_title: str | None = None
    contract_object: str | None = None
    contract_number: str | None = None
    contract_value: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    duration_months: int | None = None
    keywords: list[str] = []


class HojaDeVidaExtraction(BaseModel):
    full_name: str | None = None
    cedula_number: str | None = None
    email: str | None = None
    phone: str | None = None
    city: str | None = None
    department: str | None = None
    address: str | None = None
    profession: str | None = None
    professional_card_number: str | None = None
    specializations: list[str] = []
    education: list[EducationEntry] = []
    work_experiences: list[WorkExperienceEntry] = []
    languages: list[str] = []


class GenericExtraction(BaseModel):
    people: list[str] = []
    organizations: list[str] = []
    dates: list[str] = []
    id_numbers: list[str] = []
    monetary_values: list[str] = []
    key_phrases: list[str] = []
    summary: str | None = None


# --- Document detection schema (for bulk upload) ---


class DetectedDocument(BaseModel):
    document_type: str
    title: str
    start_page: int  # 1-indexed
    end_page: int  # inclusive
    confidence: float = 0.0


class DocumentDetectionResult(BaseModel):
    documents: list[DetectedDocument]
    total_pages: int


# Map document types to extraction schemas
EXTRACTION_SCHEMA_MAP: dict[str, type[BaseModel]] = {
    "cedula": CedulaExtraction,
    "rut": RUTExtraction,
    "certificacion_laboral": CertificacionLaboralExtraction,
    "certificacion_educativa": GenericExtraction,
    "hoja_de_vida": HojaDeVidaExtraction,
    "antecedentes_disciplinarios": GenericExtraction,
    "antecedentes_fiscales": GenericExtraction,
    "antecedentes_judiciales": GenericExtraction,
    "libreta_militar": GenericExtraction,
    "tarjeta_profesional": GenericExtraction,
    "poliza": GenericExtraction,
    "examen_medico": GenericExtraction,
    "certificacion_bancaria": GenericExtraction,
    "declaracion_juramentada": GenericExtraction,
    "other": GenericExtraction,
}
