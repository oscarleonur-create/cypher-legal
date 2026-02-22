"""Prompt builder for Minuta (contract draft) document."""

from __future__ import annotations

from typing import Any


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana, especializado en "
        "la redacción de minutas de contratos de prestación de servicios profesionales "
        "y de apoyo a la gestión. Genera minutas completas conforme a la Ley 80 de 1993, "
        "Ley 1150 de 2007, Decreto 1082 de 2015 y demás normas concordantes. "
        "Usa lenguaje jurídico colombiano formal y preciso. "
        "Estructura tu respuesta con secciones usando encabezados ## para cada cláusula."
    )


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

    prompt = f"""Genera la MINUTA DEL CONTRATO DE PRESTACIÓN DE SERVICIOS:

DATOS DE LA ENTIDAD (CONTRATANTE):
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- NIT: {contract_data.get("entidad_nit", "N/A")}
- Representante/Supervisor: {contract_data.get("supervisor_nombre", "N/A")}
- Cargo: {contract_data.get("supervisor_cargo", "N/A")}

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

En la sección CONSIDERANDO de la minuta, incluye que el contratista acredita {credentials}, lo cual lo hace idóneo para el cumplimiento del objeto contractual.

La minuta debe incluir las siguientes cláusulas:
1. Objeto del contrato
2. Alcance
3. Obligaciones del contratista
4. Obligaciones de la entidad contratante
5. Valor y forma de pago
6. Plazo de ejecución
7. Supervisión
8. Garantías y pólizas
9. Inhabilidades e incompatibilidades
10. Cláusula penal
11. Indemnidad
12. Cesión y subcontratación
13. Suspensión
14. Terminación anticipada
15. Liquidación
16. Domicilio contractual
17. Perfeccionamiento y ejecución"""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    number = contract_data.get("contract_number", "___")
    year = contract_data.get("year", "____")
    return f"CONTRATO DE PRESTACIÓN DE SERVICIOS No. {number} DE {year}"
