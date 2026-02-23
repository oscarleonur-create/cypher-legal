"""Prompt builder for Solicitud de CDP document."""

from __future__ import annotations

from typing import Any


# AI-generated fields — data fields like entidad_nombre, objeto, dependencia,
# rubro_presupuestal, fuente_financiacion, valor_total, supervisor_nombre,
# supervisor_cargo come from contract data
_AI_FIELDS: dict[str, str] = {
    "justificacion_gasto": "Justificación de la necesidad del gasto (1-2 párrafos)",
    "concepto_gasto": "Descripción del concepto del gasto para el CDP (1 párrafo breve)",
    "detalle_rubro": "Detalle del rubro presupuestal (1 línea)",
    "soporte_juridico": "Soporte jurídico de la solicitud (1 párrafo breve)",
}


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana, especializado en "
        "presupuesto público y trámites de disponibilidad presupuestal.\n\n"
        "IMPORTANTE:\n"
        "- Tu respuesta debe ser ÚNICAMENTE un objeto JSON válido.\n"
        "- Sé conciso: cada campo llena un espacio específico en el formato del documento.\n"
        "- NO generes textos extensos.\n"
        "- Usa lenguaje jurídico colombiano formal pero breve."
    )


def get_template_schema() -> dict[str, str]:
    return _AI_FIELDS


def build_prompt(
    contract_data: dict[str, Any],
    contractor_data: dict[str, Any],
    additional_context: str | None = None,
    template_vars: list[str] | None = None,
) -> str:
    # Determine which AI fields to request
    ai_fields = _AI_FIELDS
    if template_vars:
        ai_fields = {k: v for k, v in _AI_FIELDS.items() if k in template_vars}
        if not ai_fields:
            ai_fields = _AI_FIELDS

    schema_desc = "\n".join(f'  "{k}": "{v}"' for k, v in ai_fields.items())

    prompt = f"""Genera el contenido para una SOLICITUD DE CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL (CDP).

DATOS DEL CONTRATO:
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- NIT: {contract_data.get("entidad_nit", "N/A")}
- Dependencia solicitante: {contract_data.get("dependencia", "N/A")}
- Objeto: {contract_data.get("objeto", "N/A")}
- Descripción de la necesidad: {contract_data.get("descripcion_necesidad", "N/A")}
- Valor total: ${contract_data.get("valor_total", "N/A")} COP
- Rubro presupuestal: {contract_data.get("rubro_presupuestal", "N/A")}
- Fuente de financiación: {contract_data.get("fuente_financiacion", "N/A")}

INSTRUCCIONES:
- Genera SOLO los campos solicitados en el JSON.
- Sé conciso: cada campo llena un espacio en el formato del documento.
- NO repitas datos que ya están en el formato (entidad, objeto, valor, rubro, fuente, supervisor, etc.) — esos se insertan automáticamente.

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}"""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    return "SOLICITUD DE CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL"
