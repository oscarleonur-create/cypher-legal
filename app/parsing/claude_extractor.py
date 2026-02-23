from __future__ import annotations

import json
import logging
import time
from typing import Any

import anthropic

from app.config import settings
from app.parsing.prompts.base import CLASSIFICATION_PROMPT, SYSTEM_PROMPT
from app.parsing.prompts.cedula import PROMPT as CEDULA_PROMPT
from app.parsing.prompts.certificacion import PROMPT as CERTIFICACION_PROMPT
from app.parsing.prompts.hoja_de_vida import PROMPT as HOJA_DE_VIDA_PROMPT
from app.parsing.prompts.rut import PROMPT as RUT_PROMPT
from app.parsing.schemas import EXTRACTION_SCHEMA_MAP, GenericExtraction

logger = logging.getLogger(__name__)

PROMPT_MAP: dict[str, str] = {
    "cedula": CEDULA_PROMPT,
    "rut": RUT_PROMPT,
    "certificacion_laboral": CERTIFICACION_PROMPT,
    "hoja_de_vida": HOJA_DE_VIDA_PROMPT,
}

GENERIC_PROMPT = """Extrae la siguiente información de este documento legal colombiano:

- people: Lista de personas mencionadas
- organizations: Lista de organizaciones/entidades mencionadas
- dates: Lista de fechas relevantes (formato YYYY-MM-DD)
- id_numbers: Lista de números de identificación (cédula, NIT, etc.)
- monetary_values: Lista de valores monetarios
- key_phrases: Frases clave del documento
- summary: Resumen breve del contenido del documento

Texto del documento:
{text}"""


def _get_client() -> anthropic.AsyncAnthropic:
    return anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)


async def classify_document(text: str) -> str:
    """Classify document type using Claude."""
    client = _get_client()
    prompt = CLASSIFICATION_PROMPT.format(text=text[:3000])

    message = await client.messages.create(
        model=settings.CLAUDE_MODEL,
        max_tokens=100,
        messages=[{"role": "user", "content": prompt}],
    )

    result = message.content[0].text.strip().lower()  # type: ignore[union-attr]
    if result in EXTRACTION_SCHEMA_MAP:
        return result
    return "other"


async def extract_structured_data(text: str, document_type: str) -> dict[str, Any]:
    """Extract structured data from document text using Claude.

    Returns dict with keys: data, model, input_tokens, output_tokens, processing_time_ms
    """
    client = _get_client()

    prompt_template = PROMPT_MAP.get(document_type, GENERIC_PROMPT)
    is_hoja_de_vida = document_type == "hoja_de_vida"
    # CVs can be long — allow more text and output tokens
    max_chars = 20000 if is_hoja_de_vida else 8000
    max_tokens = 4000 if is_hoja_de_vida else 2000
    prompt = prompt_template.format(text=text[:max_chars])

    schema_class = EXTRACTION_SCHEMA_MAP.get(document_type, GenericExtraction)
    schema_json = json.dumps(schema_class.model_json_schema(), ensure_ascii=False)

    full_prompt = (
        f"{prompt}\n\n"
        f"Responde con un JSON que cumpla exactamente este schema:\n{schema_json}\n\n"
        f"Responde SOLO con el JSON, sin texto adicional."
    )

    start_time = time.time()

    message = await client.messages.create(
        model=settings.CLAUDE_MODEL,
        max_tokens=max_tokens,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": full_prompt}],
    )

    processing_time_ms = int((time.time() - start_time) * 1000)

    raw_text = message.content[0].text.strip()  # type: ignore[union-attr]
    try:
        if raw_text.startswith("```"):
            raw_text = raw_text.split("```")[1]
            if raw_text.startswith("json"):
                raw_text = raw_text[4:]
            raw_text = raw_text.strip()

        data = json.loads(raw_text)
    except json.JSONDecodeError:
        logger.error("Failed to parse Claude response as JSON: %s", raw_text[:500])
        data = {}

    return {
        "data": data,
        "model": message.model,
        "input_tokens": message.usage.input_tokens,
        "output_tokens": message.usage.output_tokens,
        "processing_time_ms": processing_time_ms,
        "raw_response": data,
    }
