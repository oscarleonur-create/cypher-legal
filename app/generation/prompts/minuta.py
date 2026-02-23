"""Prompt builder for Minuta (contract draft) document."""

from __future__ import annotations

from typing import Any


# AI-generated fields — data fields like contract_number, year, contractor_cedula,
# contractor_nombre, entidad_nombre, entidad_nit, supervisor_nombre, supervisor_cargo,
# ciudad come from contract/contractor data
_AI_FIELDS: dict[str, str] = {
    "considerandos": "Texto de los CONSIDERANDO (antecedentes, marco legal, idoneidad) — 2-3 párrafos",
    "clausula_objeto": "Cláusula PRIMERA: Objeto del contrato (1 párrafo)",
    "clausula_alcance": "Cláusula SEGUNDA: Alcance (1 párrafo)",
    "clausula_obligaciones_contratista": "Cláusula TERCERA: Obligaciones del contratista (lista numerada)",
    "clausula_obligaciones_entidad": "Cláusula CUARTA: Obligaciones de la entidad (lista numerada breve)",
    "clausula_valor_pago": "Cláusula QUINTA: Valor y forma de pago (1-2 párrafos)",
    "clausula_plazo": "Cláusula SEXTA: Plazo de ejecución (1 párrafo breve)",
    "clausula_supervision": "Cláusula SÉPTIMA: Supervisión (1 párrafo breve)",
    "clausula_garantias": "Cláusula OCTAVA: Garantías y pólizas (1 párrafo)",
    "clausula_inhabilidades": "Cláusula NOVENA: Inhabilidades e incompatibilidades (1 párrafo)",
    "clausula_penal": "Cláusula DÉCIMA: Cláusula penal (1 párrafo breve)",
    "clausula_indemnidad": "Cláusula DÉCIMA PRIMERA: Indemnidad (1 párrafo breve)",
    "clausula_cesion": "Cláusula DÉCIMA SEGUNDA: Cesión y subcontratación (1 párrafo breve)",
    "clausula_suspension": "Cláusula DÉCIMA TERCERA: Suspensión (1 párrafo breve)",
    "clausula_terminacion": "Cláusula DÉCIMA CUARTA: Terminación anticipada (1 párrafo breve)",
    "clausula_liquidacion": "Cláusula DÉCIMA QUINTA: Liquidación (1 párrafo breve)",
    "clausula_domicilio": "Cláusula DÉCIMA SEXTA: Domicilio contractual y perfeccionamiento (1 párrafo breve)",
}


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana, especializado en "
        "minutas de contratos de prestación de servicios profesionales.\n\n"
        "IMPORTANTE:\n"
        "- Tu respuesta debe ser ÚNICAMENTE un objeto JSON válido.\n"
        "- Sé conciso: cada cláusula llena un espacio específico en el formato del contrato.\n"
        "- NO generes textos extensos. Cada cláusula debe ser breve y directa.\n"
        "- NO repitas datos que ya están en el formato (número, año, nombre, cédula, etc.).\n"
        "- Usa lenguaje jurídico colombiano formal pero breve."
    )


def get_template_schema() -> dict[str, str]:
    return _AI_FIELDS


def _build_credentials_text(contractor_data: dict[str, Any]) -> str:
    parts = []
    if contractor_data.get("profession"):
        parts.append(f"profesión de {contractor_data['profession']}")
    if contractor_data.get("professional_card_number"):
        parts.append(f"tarjeta profesional No. {contractor_data['professional_card_number']}")
    specs = contractor_data.get("specializations") or []
    if specs:
        parts.append(f"especializaciones en {', '.join(specs)}")
    experiences = contractor_data.get("work_experiences") or []
    if experiences:
        total_months = sum(we.get("duration_months") or 0 for we in experiences)
        years = total_months // 12
        months = total_months % 12
        duration = f"{years} años y {months} meses" if years else f"{months} meses"
        parts.append(f"experiencia acreditada de {duration} en {len(experiences)} contratos/cargos")
    return "; ".join(parts) if parts else "N/A"


def build_prompt(
    contract_data: dict[str, Any],
    contractor_data: dict[str, Any],
    additional_context: str | None = None,
    template_vars: list[str] | None = None,
) -> str:
    obligaciones = contract_data.get("obligaciones") or []
    obligaciones_text = "\n".join(f"  {i + 1}. {o}" for i, o in enumerate(obligaciones))
    credentials = _build_credentials_text(contractor_data)

    # Determine which AI fields to request
    ai_fields = _AI_FIELDS
    if template_vars:
        ai_fields = {k: v for k, v in _AI_FIELDS.items() if k in template_vars}
        if not ai_fields:
            ai_fields = _AI_FIELDS

    schema_desc = "\n".join(f'  "{k}": "{v}"' for k, v in ai_fields.items())

    prompt = f"""Genera el contenido para la MINUTA DEL CONTRATO DE PRESTACIÓN DE SERVICIOS.

DATOS DE LA ENTIDAD:
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- NIT: {contract_data.get("entidad_nit", "N/A")}
- Ordenador del Gasto: {contract_data.get("ordenador_nombre", "N/A")} - {contract_data.get("ordenador_cargo", "N/A")}

DATOS DEL CONTRATISTA:
- Nombre: {contractor_data.get("first_name", "")} {contractor_data.get("last_name", "")}
- Cédula: {contractor_data.get("cedula_number", "N/A")}
- Credenciales: {credentials}

DATOS DEL CONTRATO:
- Objeto: {contract_data.get("objeto", "N/A")}
- Valor total: ${contract_data.get("valor_total", "N/A")} COP
- Valor mensual: ${contract_data.get("valor_mensual", "N/A")} COP
- Plazo: {contract_data.get("plazo_meses", "N/A")} meses
- CDP: {contract_data.get("cdp_number", "N/A")} del {contract_data.get("cdp_date", "N/A")}
- Rubro: {contract_data.get("rubro_presupuestal", "N/A")}

OBLIGACIONES DEL CONTRATISTA:
{obligaciones_text or "N/A"}

INSTRUCCIONES:
- Genera SOLO las cláusulas solicitadas en el JSON.
- Sé conciso: cada cláusula llena un espacio en el formato del contrato.
- NO repitas datos que ya están en el formato (número, año, nombre, cédula, NIT, entidad, supervisor) — esos se insertan automáticamente.
- Para clausula_obligaciones_contratista, usa las obligaciones proporcionadas.
- En CONSIDERANDO, menciona que el contratista acredita {credentials}.

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}"""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    number = contract_data.get("contract_number", "___")
    year = contract_data.get("year", "____")
    return f"CONTRATO DE PRESTACIÓN DE SERVICIOS No. {number} DE {year}"
