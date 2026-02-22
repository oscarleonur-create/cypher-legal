"""Prompt builder for Minuta (contract draft) document."""

from __future__ import annotations

from typing import Any


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana, especializado en "
        "la redacción de minutas de contratos de prestación de servicios profesionales "
        "y de apoyo a la gestión. Genera minutas completas conforme a la Ley 80 de 1993, "
        "Ley 1150 de 2007, Decreto 1082 de 2015 y demás normas concordantes. "
        "Usa lenguaje jurídico colombiano formal y preciso.\n\n"
        "IMPORTANTE: Tu respuesta debe ser ÚNICAMENTE un objeto JSON válido, sin markdown, "
        "sin comentarios, sin texto adicional. Solo el JSON."
    )


def get_template_schema() -> dict[str, str]:
    """JSON keys that Claude must fill for the format template."""
    return {
        "considerandos": "Texto de los CONSIDERANDO de la minuta (antecedentes, marco legal, idoneidad)",
        "clausula_objeto": "Cláusula PRIMERA: Objeto del contrato",
        "clausula_alcance": "Cláusula SEGUNDA: Alcance",
        "clausula_obligaciones_contratista": "Cláusula TERCERA: Obligaciones del contratista (numeradas)",
        "clausula_obligaciones_entidad": "Cláusula CUARTA: Obligaciones de la entidad contratante",
        "clausula_valor_pago": "Cláusula QUINTA: Valor y forma de pago",
        "clausula_plazo": "Cláusula SEXTA: Plazo de ejecución",
        "clausula_supervision": "Cláusula SÉPTIMA: Supervisión",
        "clausula_garantias": "Cláusula OCTAVA: Garantías y pólizas",
        "clausula_inhabilidades": "Cláusula NOVENA: Inhabilidades e incompatibilidades",
        "clausula_penal": "Cláusula DÉCIMA: Cláusula penal",
        "clausula_indemnidad": "Cláusula DÉCIMA PRIMERA: Indemnidad",
        "clausula_cesion": "Cláusula DÉCIMA SEGUNDA: Cesión y subcontratación",
        "clausula_suspension": "Cláusula DÉCIMA TERCERA: Suspensión",
        "clausula_terminacion": "Cláusula DÉCIMA CUARTA: Terminación anticipada",
        "clausula_liquidacion": "Cláusula DÉCIMA QUINTA: Liquidación",
        "clausula_domicilio": "Cláusula DÉCIMA SEXTA: Domicilio contractual y perfeccionamiento",
    }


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
) -> str:
    obligaciones = contract_data.get("obligaciones") or []
    obligaciones_text = "\n".join(f"  {i + 1}. {o}" for i, o in enumerate(obligaciones))
    credentials = _build_credentials_text(contractor_data)

    schema = get_template_schema()
    schema_desc = "\n".join(f'  "{k}": "{v}"' for k, v in schema.items())

    prompt = f"""Genera la MINUTA DEL CONTRATO DE PRESTACIÓN DE SERVICIOS:

DATOS DE LA ENTIDAD (CONTRATANTE):
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- NIT: {contract_data.get("entidad_nit", "N/A")}
- Ordenador del Gasto: {contract_data.get("ordenador_nombre", "N/A")}
- Cargo: {contract_data.get("ordenador_cargo", "N/A")}

DATOS DEL CONTRATISTA:
- Nombre: {contractor_data.get("first_name", "")} {contractor_data.get("last_name", "")}
- Cédula: {contractor_data.get("cedula_number", "N/A")}
- Dirección: {contractor_data.get("address", "N/A")}
- Teléfono: {contractor_data.get("phone", "N/A")}
- Email: {contractor_data.get("email", "N/A")}
- Credenciales: {credentials}

DATOS DEL CONTRATO:
- Número: {contract_data.get("contract_number", "Por asignar")}
- Objeto: {contract_data.get("objeto", "N/A")}
- Valor total: ${contract_data.get("valor_total", "N/A")} COP
- Valor mensual: ${contract_data.get("valor_mensual", "N/A")} COP
- Plazo: {contract_data.get("plazo_meses", "N/A")} meses
- CDP: {contract_data.get("cdp_number", "N/A")} del {contract_data.get("cdp_date", "N/A")}
- Rubro: {contract_data.get("rubro_presupuestal", "N/A")}

OBLIGACIONES DEL CONTRATISTA:
{obligaciones_text or "N/A"}

En la sección CONSIDERANDO, incluye que el contratista acredita {credentials}, lo cual lo hace idóneo para el cumplimiento del objeto contractual.

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}

Cada valor debe ser un string con el texto completo y formal para cada cláusula."""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    number = contract_data.get("contract_number", "___")
    year = contract_data.get("year", "____")
    return f"CONTRATO DE PRESTACIÓN DE SERVICIOS No. {number} DE {year}"
