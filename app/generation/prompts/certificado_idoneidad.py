"""Prompt builder for Certificado de Idoneidad y Experiencia document."""

from __future__ import annotations

from typing import Any


# AI-generated fields — only these need Claude; the rest come from contract/contractor data
_AI_FIELDS: dict[str, str] = {
    "perfil_requerido_texto": "Descripción breve del perfil requerido según el requerimiento técnico (1-2 párrafos)",
    "analisis_hoja_vida": "Análisis de la hoja de vida contrastada con el perfil requerido (1-2 párrafos)",
    "experiencia_detallada": "Resumen de la experiencia laboral relevante del contratista (1-2 párrafos)",
    "certificacion_idoneidad": "Texto de certificación de idoneidad y experiencia (1 párrafo)",
    "recomendacion": "Recomendación de contratación con fundamento legal (1 párrafo)",
}


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana. Genera el contenido "
        "para un certificado de idoneidad y experiencia. El certificado contrasta "
        "el perfil requerido con la hoja de vida del contratista.\n\n"
        "IMPORTANTE:\n"
        "- Tu respuesta debe ser ÚNICAMENTE un objeto JSON válido.\n"
        "- Sé conciso: cada campo debe tener solo el texto necesario para llenar "
        "el espacio del documento, NO generes textos extensos.\n"
        "- Usa lenguaje jurídico colombiano formal pero breve."
    )


def get_template_schema() -> dict[str, str]:
    return _AI_FIELDS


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
    template_vars: list[str] | None = None,
) -> str:
    specializations = contractor_data.get("specializations") or []
    spec_text = ", ".join(specializations) if specializations else "N/A"
    work_exp_text = _format_work_experiences(contractor_data.get("work_experiences", []))
    dossier_text = _format_dossier_texts(contractor_data.get("dossier_texts", {}))

    # Determine which AI fields to request
    ai_fields = _AI_FIELDS
    if template_vars:
        # Only request fields that the template actually uses AND that are AI-generated
        ai_fields = {k: v for k, v in _AI_FIELDS.items() if k in template_vars}
        if not ai_fields:
            ai_fields = _AI_FIELDS  # fallback if no overlap

    schema_desc = "\n".join(f'  "{k}": "{v}"' for k, v in ai_fields.items())

    prompt = f"""Genera el contenido para un CERTIFICADO DE IDONEIDAD Y EXPERIENCIA.

PERFIL REQUERIDO (del requerimiento técnico):
- Objeto: {contract_data.get("objeto", "N/A")}
- Perfil requerido: {contract_data.get("perfil_requerido", "N/A")}
- Obligaciones: {", ".join(contract_data.get("obligaciones", [])) or "N/A"}

DATOS DEL CONTRATISTA:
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

INSTRUCCIONES:
- Genera SOLO los campos solicitados en el JSON.
- Sé conciso: cada campo debe llenar un espacio en el formato del documento, no generes textos extensos.
- NO repitas datos que ya están en el formato (nombre, cédula, objeto, valor, plazo, etc.) — esos se insertan automáticamente.

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}"""

    if dossier_text:
        prompt += f"\n\nDOCUMENTOS DEL EXPEDIENTE DEL CONTRATISTA:{dossier_text}"

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    return "CERTIFICADO DE IDONEIDAD Y EXPERIENCIA"
