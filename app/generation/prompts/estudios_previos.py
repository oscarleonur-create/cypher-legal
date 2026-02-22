"""Prompt builder for Estudios Previos document."""

from __future__ import annotations

from typing import Any


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana, especializado en "
        "contratos de prestación de servicios profesionales y de apoyo a la gestión "
        "bajo la modalidad de contratación directa (Ley 80 de 1993, Ley 1150 de 2007, "
        "Decreto 1082 de 2015). Genera documentos de estudios previos completos, "
        "formales y técnicamente rigurosos. Usa lenguaje jurídico colombiano.\n\n"
        "IMPORTANTE: Tu respuesta debe ser ÚNICAMENTE un objeto JSON válido, sin markdown, "
        "sin comentarios, sin texto adicional. Solo el JSON."
    )


def get_template_schema() -> dict[str, str]:
    """JSON keys that Claude must fill for the format template."""
    return {
        "descripcion_necesidad": "Descripción detallada de la necesidad que la entidad pretende satisfacer",
        "objeto_contratar": "Párrafo describiendo el objeto a contratar",
        "obligaciones_contratista": "Texto detallado de obligaciones del contratista (numeradas)",
        "obligaciones_supervisor": "Texto detallado de obligaciones del supervisor",
        "fundamentos_juridicos": "Párrafo(s) con los fundamentos jurídicos de la contratación",
        "analisis_sector": "Párrafo(s) con análisis del sector económico relevante",
        "justificacion_valor": "Justificación del valor estimado del contrato",
        "forma_pago": "Descripción de la forma de pago",
        "analisis_riesgos": "Análisis de riesgos previsibles del contrato",
        "garantias": "Párrafo sobre garantías aplicables (si aplica para CPS)",
    }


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
) -> str:
    obligaciones = contract_data.get("obligaciones") or []
    obligaciones_text = "\n".join(f"- {o}" for o in obligaciones) if obligaciones else "N/A"
    experience_summary = _build_experience_summary(contractor_data)

    schema = get_template_schema()
    schema_desc = "\n".join(f'  "{k}": "{v}"' for k, v in schema.items())

    prompt = f"""Genera los ESTUDIOS PREVIOS para el siguiente contrato de prestación de servicios:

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

Usa la experiencia laboral del contratista para justificar que el perfil es adecuado para el objeto contractual.

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}

Cada valor debe ser un string con el texto completo y formal para esa sección."""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    return "ESTUDIOS Y DOCUMENTOS PREVIOS - CONTRATO DE PRESTACIÓN DE SERVICIOS"
