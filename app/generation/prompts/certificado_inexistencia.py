"""Prompt builder for Certificado de Inexistencia document."""

from __future__ import annotations

from typing import Any


# AI-generated fields — the rest (entidad_nombre, objeto, perfil_requerido,
# supervisor_nombre, supervisor_cargo) come from contract/contractor data
_AI_FIELDS: dict[str, str] = {
    "certificacion_texto": "Texto de la certificación de inexistencia de personal (1-2 párrafos)",
    "justificacion_necesidad": "Justificación de la necesidad del servicio externo (1-2 párrafos)",
    "fundamento_legal": "Fundamento legal: Decreto 1082 de 2015, art. 2.2.1.2.1.4.9 (1 párrafo)",
}


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana. Genera el contenido "
        "para un certificado de inexistencia o insuficiencia de personal de planta.\n\n"
        "IMPORTANTE:\n"
        "- Tu respuesta debe ser ÚNICAMENTE un objeto JSON válido.\n"
        "- Sé conciso: cada campo debe tener solo el texto necesario para llenar "
        "el espacio del documento, NO generes textos extensos.\n"
        "- Usa lenguaje jurídico colombiano formal pero breve."
    )


def get_template_schema() -> dict[str, str]:
    return _AI_FIELDS


def _experience_level(contractor_data: dict[str, Any]) -> str:
    experiences = contractor_data.get("work_experiences") or []
    if not experiences:
        return "sin experiencia laboral registrada"
    total_months = sum(we.get("duration_months") or 0 for we in experiences)
    years = total_months // 12
    months = total_months % 12
    duration = f"{years} años y {months} meses" if years else f"{months} meses"
    return f"con experiencia acreditada de {duration} en {len(experiences)} contratos/cargos"


def build_prompt(
    contract_data: dict[str, Any],
    contractor_data: dict[str, Any],
    additional_context: str | None = None,
    template_vars: list[str] | None = None,
) -> str:
    exp_level = _experience_level(contractor_data)

    # Determine which AI fields to request
    ai_fields = _AI_FIELDS
    if template_vars:
        ai_fields = {k: v for k, v in _AI_FIELDS.items() if k in template_vars}
        if not ai_fields:
            ai_fields = _AI_FIELDS

    schema_desc = "\n".join(f'  "{k}": "{v}"' for k, v in ai_fields.items())

    prompt = f"""Genera el contenido para un CERTIFICADO DE INEXISTENCIA O INSUFICIENCIA DE PERSONAL.

DATOS DE LA ENTIDAD:
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- NIT: {contract_data.get("entidad_nit", "N/A")}
- Dependencia solicitante: {contract_data.get("dependencia", "N/A")}

DATOS DEL REQUERIMIENTO:
- Objeto: {contract_data.get("objeto", "N/A")}
- Descripción de la necesidad: {contract_data.get("descripcion_necesidad", "N/A")}
- Perfil requerido: {contract_data.get("perfil_requerido", "N/A")}
- Nivel de experiencia: se requiere un profesional {exp_level}

INSTRUCCIONES:
- Genera SOLO los campos solicitados en el JSON.
- Sé conciso: cada campo debe llenar un espacio en el formato del documento.
- NO repitas datos que ya están en el formato (entidad, objeto, perfil, supervisor, etc.) — esos se insertan automáticamente.
- El certificado debe certificar que la entidad no cuenta con personal de planta suficiente.

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}"""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    return "CERTIFICACIÓN DE INEXISTENCIA O INSUFICIENCIA DE PERSONAL"
