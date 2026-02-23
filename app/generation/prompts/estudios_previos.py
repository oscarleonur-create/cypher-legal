"""Prompt builder for Estudios Previos document."""

from __future__ import annotations

from typing import Any


# AI-generated fields — data fields like objeto_contratar, valor_total, valor_mensual,
# plazo_meses, dependencia, supervisor_nombre, supervisor_cargo come from contract data
_AI_FIELDS: dict[str, str] = {
    "descripcion_necesidad": "Descripción de la necesidad que la entidad pretende satisfacer (2-3 párrafos)",
    "objeto_contratar": "Párrafo describiendo el objeto a contratar (1 párrafo)",
    "obligaciones_contratista": "Obligaciones del contratista (lista numerada)",
    "obligaciones_supervisor": "Obligaciones del supervisor (lista numerada)",
    "fundamentos_juridicos": "Fundamentos jurídicos de la contratación (1-2 párrafos)",
    "analisis_sector": "Análisis del sector económico relevante (1-2 párrafos)",
    "justificacion_valor": "Justificación del valor estimado del contrato (1 párrafo)",
    "forma_pago": "Descripción de la forma de pago (1 párrafo breve)",
    "analisis_riesgos": "Análisis de riesgos previsibles (1-2 párrafos)",
    "garantias": "Párrafo sobre garantías aplicables (1 párrafo breve)",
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

    prompt = f"""Genera el contenido para los ESTUDIOS PREVIOS de un contrato de prestación de servicios.

DATOS DEL CONTRATO:
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- NIT: {contract_data.get("entidad_nit", "N/A")}
- Dependencia: {contract_data.get("dependencia", "N/A")}
- Objeto: {contract_data.get("objeto", "N/A")}
- Descripción de la necesidad: {contract_data.get("descripcion_necesidad", "N/A")}
- Obligaciones:
{obligaciones_text}
- Perfil requerido: {contract_data.get("perfil_requerido", "N/A")}
- Valor total: ${contract_data.get("valor_total", "N/A")} COP
- Valor mensual: ${contract_data.get("valor_mensual", "N/A")} COP
- Plazo: {contract_data.get("plazo_meses", "N/A")} meses
- Rubro presupuestal: {contract_data.get("rubro_presupuestal", "N/A")}
- Fuente de financiación: {contract_data.get("fuente_financiacion", "N/A")}

DATOS DEL CONTRATISTA:
- Nombre: {contractor_data.get("first_name", "")} {contractor_data.get("last_name", "")}
- Cédula: {contractor_data.get("cedula_number", "N/A")}
- Profesión: {contractor_data.get("profession", "N/A")}
- {experience_summary}

INSTRUCCIONES:
- Genera SOLO los campos solicitados en el JSON.
- Sé conciso: cada campo llena un espacio en el formato del documento.
- NO repitas datos que ya están en el formato (valor, plazo, dependencia, supervisor, etc.) — esos se insertan automáticamente.
- Para obligaciones_contratista, usa las obligaciones proporcionadas y agrégales formato numerado.
- Para obligaciones_supervisor, genera obligaciones genéricas de supervisión.

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}"""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    return "ESTUDIOS Y DOCUMENTOS PREVIOS - CONTRATO DE PRESTACIÓN DE SERVICIOS"
