"""Prompt builder for Certificado de Inexistencia document."""

from __future__ import annotations

from typing import Any


def get_system_prompt() -> str:
    return (
        "Eres un experto en contratación pública colombiana. Genera certificados "
        "de inexistencia o insuficiencia de personal de planta, de acuerdo con el "
        "Decreto 1082 de 2015 y la normatividad vigente. El certificado debe "
        "justificar la necesidad de contratar servicios profesionales externos. "
        "Usa lenguaje jurídico colombiano formal.\n\n"
        "IMPORTANTE: Tu respuesta debe ser ÚNICAMENTE un objeto JSON válido, sin markdown, "
        "sin comentarios, sin texto adicional. Solo el JSON."
    )


def get_template_schema() -> dict[str, str]:
    """JSON keys that Claude must fill for the format template."""
    return {
        "certificacion_texto": "Texto completo de la certificación de inexistencia de personal",
        "justificacion_necesidad": "Justificación detallada de la necesidad del servicio externo",
        "fundamento_legal": "Párrafo con el fundamento legal (Decreto 1082 de 2015, art. 2.2.1.2.1.4.9)",
    }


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
) -> str:
    exp_level = _experience_level(contractor_data)

    schema = get_template_schema()
    schema_desc = "\n".join(f'  "{k}": "{v}"' for k, v in schema.items())

    prompt = f"""Genera un CERTIFICADO DE INEXISTENCIA O INSUFICIENCIA DE PERSONAL para:

DATOS DE LA ENTIDAD:
- Entidad: {contract_data.get("entidad_nombre", "N/A")}
- NIT: {contract_data.get("entidad_nit", "N/A")}
- Dependencia solicitante: {contract_data.get("dependencia", "N/A")}

DATOS DEL REQUERIMIENTO:
- Objeto: {contract_data.get("objeto", "N/A")}
- Descripción de la necesidad: {contract_data.get("descripcion_necesidad", "N/A")}
- Perfil requerido: {contract_data.get("perfil_requerido", "N/A")}
- Nivel de experiencia requerido: se requiere un profesional {exp_level}

El certificado debe:
1. Certificar que la entidad no cuenta con personal de planta suficiente
2. Justificar la necesidad del servicio con base en el requerimiento técnico
3. Hacer referencia al artículo 2.2.1.2.1.4.9 del Decreto 1082 de 2015
4. Incluir firma del jefe de recursos humanos o quien haga sus veces

Responde ÚNICAMENTE con un objeto JSON con estas claves:
{{
{schema_desc}
}}

Cada valor debe ser un string con el texto completo y formal para esa sección."""

    if additional_context:
        prompt += f"\n\nCONTEXTO ADICIONAL:\n{additional_context}"

    return prompt


def get_document_title(contract_data: dict[str, Any]) -> str:
    return "CERTIFICACIÓN DE INEXISTENCIA O INSUFICIENCIA DE PERSONAL"
