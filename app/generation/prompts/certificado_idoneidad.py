"""Prompt builder for Certificado de Idoneidad y Experiencia document."""

from __future__ import annotations

from typing import Any


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana. Genera certificados "
        "de idoneidad y experiencia que contrastan el perfil requerido en el "
        "requerimiento técnico con la hoja de vida del contratista. El certificado "
        "debe justificar que el contratista cumple con los requisitos de idoneidad "
        "y experiencia conforme al numeral 4 del artículo 2 de la Ley 1150 de 2007. "
        "Usa lenguaje jurídico colombiano formal.\n\n"
        "IMPORTANTE: Tu respuesta debe ser ÚNICAMENTE un objeto JSON válido, sin markdown, "
        "sin comentarios, sin texto adicional. Solo el JSON."
    )


def get_template_schema() -> dict[str, str]:
    """JSON keys that Claude must fill for the format template."""
    return {
        "perfil_requerido_texto": "Descripción del perfil requerido según el requerimiento técnico",
        "analisis_hoja_vida": "Análisis detallado de la hoja de vida del contratista contrastada con el perfil",
        "experiencia_detallada": "Detalle de la experiencia laboral del contratista y cómo cumple los requisitos",
        "certificacion_idoneidad": "Texto formal de certificación de idoneidad y experiencia",
        "recomendacion": "Recomendación de contratación con fundamento legal",
    }


def _format_work_experiences(experiences: list[dict[str, Any]]) -> str:
    if not experiences:
        return "No se registra experiencia laboral en el sistema."
    lines = []
    for i, we in enumerate(experiences, 1):
        duration = f"{we['duration_months']} meses" if we.get("duration_months") else "N/A"
        dates = ""
        if we.get("start_date"):
            dates = f" ({we['start_date']} — {we.get('end_date') or 'presente'})"
        value = f" | Valor: ${we['contract_value']}" if we.get("contract_value") else ""
        lines.append(
            f"  {i}. {we['entity_name']} — {we['position_title']}{dates}\n"
            f"     Duración: {duration}{value}\n"
            f"     Objeto: {we.get('contract_object') or 'N/A'}"
        )
    return "\n".join(lines)


def _format_dossier_texts(dossier_texts: dict[str, str]) -> str:
    if not dossier_texts:
        return ""
    sections = []
    labels = {
        "hoja_de_vida": "HOJA DE VIDA (extracto)",
        "certificacion_laboral": "CERTIFICACIONES LABORALES (extracto)",
        "certificacion_educativa": "CERTIFICACIONES EDUCATIVAS (extracto)",
        "tarjeta_profesional": "TARJETA PROFESIONAL (extracto)",
    }
    for doc_type, text in dossier_texts.items():
        label = labels.get(doc_type, doc_type.upper())
        sections.append(f"\n{label}:\n{text}")
    return "\n".join(sections)


def build_prompt(
    contract_data: dict[str, Any],
    contractor_data: dict[str, Any],
    additional_context: str | None = None,
) -> str:
    specializations = contractor_data.get("specializations") or []
    spec_text = ", ".join(specializations) if specializations else "N/A"
    work_exp_text = _format_work_experiences(contractor_data.get("work_experiences", []))
    dossier_text = _format_dossier_texts(contractor_data.get("dossier_texts", {}))

    schema = get_template_schema()
    schema_desc = "\n".join(f'  "{k}": "{v}"' for k, v in schema.items())

    prompt = f"""Genera un CERTIFICADO DE IDONEIDAD Y EXPERIENCIA para:

PERFIL REQUERIDO (del requerimiento técnico):
- Objeto: {contract_data.get("objeto", "N/A")}
- Perfil requerido: {contract_data.get("perfil_requerido", "N/A")}
- Obligaciones: {", ".join(contract_data.get("obligaciones", [])) or "N/A"}

DATOS DEL CONTRATISTA (hoja de vida):
- Nombre: {contractor_data.get("first_name", "")} {contractor_data.get("last_name", "")}
- Cédula: {contractor_data.get("cedula_number", "N/A")}
- Profesión: {contractor_data.get("profession", "N/A")}
- Tarjeta profesional: {contractor_data.get("professional_card_number", "N/A")}
- Especializaciones: {spec_text}

EXPERIENCIA LABORAL ACREDITADA:
{work_exp_text}

DATOS DE LA ENTIDAD:
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- Dependencia: {contract_data.get("dependencia", "N/A")}
- Ordenador del Gasto: {contract_data.get("ordenador_nombre", "N/A")} - {contract_data.get("ordenador_cargo", "N/A")}

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}

Cada valor debe ser un string con el texto completo y formal para esa sección."""

    if dossier_text:
        prompt += f"\n\nDOCUMENTOS DEL EXPEDIENTE DEL CONTRATISTA:{dossier_text}"

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    return "CERTIFICADO DE IDONEIDAD Y EXPERIENCIA"
