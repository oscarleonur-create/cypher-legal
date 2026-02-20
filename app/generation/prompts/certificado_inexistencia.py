"""Prompt builder for Certificado de Inexistencia document."""

from __future__ import annotations

from typing import Any


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana. Genera certificados "
        "de inexistencia o insuficiencia de personal de planta, de acuerdo con el "
        "Decreto 1082 de 2015 y la normatividad vigente. El certificado debe "
        "justificar la necesidad de contratar servicios profesionales externos. "
        "Usa lenguaje jurídico colombiano formal. "
        "Estructura tu respuesta con secciones usando encabezados ## para cada sección."
    )


def build_prompt(
    contract_data: dict[str, Any],
    contractor_data: dict[str, Any],
    additional_context: str | None = None,
) -> str:
    prompt = f"""Genera un CERTIFICADO DE INEXISTENCIA O INSUFICIENCIA DE PERSONAL para:

DATOS DE LA ENTIDAD:
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- NIT: {contract_data.get("entidad_nit", "N/A")}
- Dependencia solicitante: {contract_data.get("dependencia", "N/A")}

DATOS DEL REQUERIMIENTO:
- Objeto: {contract_data.get("objeto", "N/A")}
- Descripción de la necesidad: {contract_data.get("descripcion_necesidad", "N/A")}
- Perfil requerido: {contract_data.get("perfil_requerido", "N/A")}

El certificado debe:
1. Certificar que la entidad no cuenta con personal de planta suficiente para realizar las actividades descritas
2. Justificar la necesidad del servicio con base en el requerimiento técnico
3. Hacer referencia al artículo 2.2.1.2.1.4.9 del Decreto 1082 de 2015
4. Incluir firma del jefe de recursos humanos o quien haga sus veces"""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    return "CERTIFICACIÓN DE INEXISTENCIA O INSUFICIENCIA DE PERSONAL"
