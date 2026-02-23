"""Prompt builder for Invitación (Solicitud de Propuesta) document."""

from __future__ import annotations

from typing import Any


# AI-generated fields — data fields like contractor_nombre, contractor_cedula,
# objeto, obligaciones_texto, valor_total, plazo_meses, dependencia,
# supervisor_nombre, supervisor_cargo come from contract/contractor data
_AI_FIELDS: dict[str, str] = {
    "antecedentes": "Antecedentes y marco legal de la contratación (1-2 párrafos)",
    "justificacion_contratacion_directa": "Justificación de la modalidad de contratación directa (1 párrafo)",
    "descripcion_perfil_detallado": "Descripción del perfil y requisitos del proponente (1-2 párrafos)",
    "criterios_evaluacion": "Criterios de evaluación de la propuesta (1 párrafo o lista breve)",
    "condiciones_propuesta": "Condiciones que debe contener la propuesta (1 párrafo o lista breve)",
}


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana, especializado en "
        "contratos de prestación de servicios bajo contratación directa.\n\n"
        "IMPORTANTE:\n"
        "- Tu respuesta debe ser ÚNICAMENTE un objeto JSON válido.\n"
        "- Sé conciso: cada campo llena un espacio específico en el formato del documento.\n"
        "- NO generes textos extensos ni repitas datos que ya están en el formato.\n"
        "- Usa lenguaje jurídico colombiano formal pero breve."
    )


def get_template_schema() -> dict[str, str]:
    return _AI_FIELDS


def _build_experience_summary(contractor_data: dict[str, Any]) -> str:
    experiences = contractor_data.get("work_experiences") or []
    if not experiences:
        return "Sin experiencia laboral registrada en el sistema."
    total_months = sum(we.get("duration_months") or 0 for we in experiences)
    entities = list({we["entity_name"] for we in experiences})
    years = total_months // 12
    months = total_months % 12
    duration = f"{years} años y {months} meses" if years else f"{months} meses"
    entity_sample = ", ".join(entities[:5])
    if len(entities) > 5:
        entity_sample += f" y {len(entities) - 5} más"
    return (
        f"Experiencia acreditada: {duration} ({len(experiences)} contratos/cargos). "
        f"Entidades: {entity_sample}."
    )


def build_prompt(
    contract_data: dict[str, Any],
    contractor_data: dict[str, Any],
    additional_context: str | None = None,
    template_vars: list[str] | None = None,
) -> str:
    obligaciones = contract_data.get("obligaciones") or []
    obligaciones_text = "\n".join(f"- {o}" for o in obligaciones) if obligaciones else "N/A"
    experience_summary = _build_experience_summary(contractor_data)

    # Determine which AI fields to request
    ai_fields = _AI_FIELDS
    if template_vars:
        ai_fields = {k: v for k, v in _AI_FIELDS.items() if k in template_vars}
        if not ai_fields:
            ai_fields = _AI_FIELDS

    schema_desc = "\n".join(f'  "{k}": "{v}"' for k, v in ai_fields.items())

    prompt = f"""Genera el contenido para una INVITACIÓN A PRESENTAR PROPUESTA de prestación de servicios.

DATOS DEL CONTRATO:
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- Dependencia: {contract_data.get("dependencia", "N/A")}
- Objeto: {contract_data.get("objeto", "N/A")}
- Descripción de la necesidad: {contract_data.get("descripcion_necesidad", "N/A")}
- Obligaciones:
{obligaciones_text}
- Perfil requerido: {contract_data.get("perfil_requerido", "N/A")}
- Valor total: ${contract_data.get("valor_total", "N/A")} COP
- Plazo: {contract_data.get("plazo_meses", "N/A")} meses

DATOS DEL CONTRATISTA INVITADO:
- Nombre: {contractor_data.get("first_name", "")} {contractor_data.get("last_name", "")}
- Cédula: {contractor_data.get("cedula_number", "N/A")}
- Profesión: {contractor_data.get("profession", "N/A")}
- {experience_summary}

INSTRUCCIONES:
- Genera SOLO los campos solicitados en el JSON.
- Sé conciso: cada campo llena un espacio en el formato del documento.
- NO repitas datos que ya están en el formato (nombre, cédula, objeto, valor, plazo, obligaciones, etc.) — esos se insertan automáticamente.

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}"""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    return "INVITACIÓN A PRESENTAR PROPUESTA - CONTRATACIÓN DIRECTA"
