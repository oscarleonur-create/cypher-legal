from __future__ import annotations

import json
import logging
from typing import Any

import anthropic

from app.config import settings
from app.parsing.schemas import DetectedDocument, DocumentDetectionResult

logger = logging.getLogger(__name__)

DETECTION_PROMPT = """Analiza el siguiente texto extraído de un PDF que contiene MÚLTIPLES documentos escaneados.
Identifica cada documento individual presente en el PDF.

Para cada documento detectado, indica:
- document_type: Tipo de documento (cedula, rut, certificacion_laboral, certificacion_educativa, hoja_de_vida, antecedentes_disciplinarios, antecedentes_fiscales, antecedentes_judiciales, libreta_militar, tarjeta_profesional, poliza, examen_medico, certificacion_bancaria, declaracion_juramentada, other)
- title: Título descriptivo del documento
- start_page: Página donde inicia el documento (1-indexed)
- end_page: Página donde termina el documento (inclusive)
- confidence: Nivel de confianza (0.0 a 1.0)

El PDF tiene {total_pages} páginas en total.

Texto por página:
{pages_text}

Responde ÚNICAMENTE con un JSON con esta estructura:
{{
  "documents": [
    {{
      "document_type": "...",
      "title": "...",
      "start_page": 1,
      "end_page": 1,
      "confidence": 0.95
    }}
  ],
  "total_pages": {total_pages}
}}"""


def detect_documents(page_texts: list[str]) -> DocumentDetectionResult:
    """Detect individual documents within a multi-document PDF."""
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    total_pages = len(page_texts)
    pages_text = ""
    for i, text in enumerate(page_texts, 1):
        truncated = text[:1500]
        pages_text += f"\n--- PÁGINA {i} ---\n{truncated}\n"

    prompt = DETECTION_PROMPT.format(
        total_pages=total_pages,
        pages_text=pages_text,
    )

    message = client.messages.create(
        model=settings.CLAUDE_MODEL,
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = message.content[0].text.strip()
    try:
        if raw_text.startswith("```"):
            raw_text = raw_text.split("```")[1]
            if raw_text.startswith("json"):
                raw_text = raw_text[4:]
            raw_text = raw_text.strip()

        data = json.loads(raw_text)
        return DocumentDetectionResult(**data)
    except (json.JSONDecodeError, Exception) as e:
        logger.error("Failed to parse document detection response: %s", e)
        # Fallback: treat entire PDF as one document
        return DocumentDetectionResult(
            documents=[
                DetectedDocument(
                    document_type="other",
                    title="Documento no clasificado",
                    start_page=1,
                    end_page=total_pages,
                    confidence=0.0,
                )
            ],
            total_pages=total_pages,
        )
