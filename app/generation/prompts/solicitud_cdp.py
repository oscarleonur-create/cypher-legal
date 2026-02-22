"""Prompt builder for Solicitud de CDP document."""

from __future__ import annotations

from typing import Any


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana, especializado en "
        "presupuesto público y trámites de disponibilidad presupuestal. "
        "Genera solicitudes de Certificado de Disponibilidad Presupuestal (CDP) "
        "formales y completas. Usa lenguaje jurídico colombiano formal.\n\n"
        "IMPORTANTE: Tu respuesta debe ser ÚNICAMENTE un objeto JSON válido, sin markdown, "
        "sin comentarios, sin texto adicional. Solo el JSON."
    )


def get_template_schema() -> dict[str, str]:
    """JSON keys that Claude must fill for the format template."""
    return {
        "justificacion_gasto": "Párrafo justificando la necesidad del gasto",
        "concepto_gasto": "Descripción del concepto del gasto para el CDP",
    }


def build_prompt(
    contract_data: dict[str, Any],
    contractor_data: dict[str, Any],
    additional_context: str | None = None,
) -> str:
    schema = get_template_schema()
    schema_desc = "\n".join(f'  "{k}": "{v}"' for k, v in schema.items())

    prompt = f"""Genera el contenido para una SOLICITUD DE CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL (CDP):

DATOS DEL CONTRATO:
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- NIT: {contract_data.get("entidad_nit", "N/A")}
- Dependencia solicitante: {contract_data.get("dependencia", "N/A")}
- Objeto: {contract_data.get("objeto", "N/A")}
- Descripción de la necesidad: {contract_data.get("descripcion_necesidad", "N/A")}
- Valor total: ${contract_data.get("valor_total", "N/A")} COP
- Rubro presupuestal: {contract_data.get("rubro_presupuestal", "N/A")}
- Fuente de financiación: {contract_data.get("fuente_financiacion", "N/A")}
- Ordenador del Gasto: {contract_data.get("ordenador_nombre", "N/A")} - {contract_data.get("ordenador_cargo", "N/A")}

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}

Cada valor debe ser un string con el texto completo y formal para esa sección."""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    return "SOLICITUD DE CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL"
