"""Claude AI document generation.

Calls the Anthropic API to generate legal document content,
then converts the structured output into DOCX via the engine.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import anthropic

from app.config import settings
from app.core.enums import ContractDocType
from app.generation.engine import render_from_text
from app.generation.prompts import (
    certificado_idoneidad,
    certificado_inexistencia,
    estudios_previos,
    minuta,
)

logger = logging.getLogger(__name__)

# Singleton client — reuses connection pool across calls
_client: anthropic.AsyncAnthropic | None = None


def _get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(
            api_key=settings.ANTHROPIC_API_KEY,
            timeout=120.0,
        )
    return _client


# Map doc type -> prompt builder module
PROMPT_BUILDERS: dict[str, Any] = {
    ContractDocType.ESTUDIOS_PREVIOS: estudios_previos,
    ContractDocType.CERTIFICADO_INEXISTENCIA: certificado_inexistencia,
    ContractDocType.CERTIFICADO_IDONEIDAD: certificado_idoneidad,
    ContractDocType.MINUTA: minuta,
}


async def generate_document_content(
    doc_type: str,
    contract_data: dict[str, Any],
    contractor_data: dict[str, Any],
    additional_context: str | None = None,
) -> dict[str, Any]:
    """Generate document content using Claude API.

    Returns:
        {
            "content_bytes": bytes,  # DOCX file bytes
            "model": str,
            "input_tokens": int,
            "output_tokens": int,
            "processing_time_ms": int,
        }
    """
    builder = PROMPT_BUILDERS.get(doc_type)
    if not builder:
        raise ValueError(f"No prompt builder for doc type: {doc_type}")

    system_prompt = builder.get_system_prompt()
    user_prompt = builder.build_prompt(contract_data, contractor_data, additional_context)

    client = _get_client()
    model = settings.CLAUDE_GENERATION_MODEL

    start = time.monotonic()
    response = await client.messages.create(
        model=model,
        max_tokens=8192,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    elapsed_ms = int((time.monotonic() - start) * 1000)

    # Extract text content
    raw_text = response.content[0].text  # type: ignore[union-attr]

    # Parse sections from the response
    sections = _parse_sections(raw_text)
    metadata = {
        "title": builder.get_document_title(contract_data),
        "subtitle": contract_data.get("entidad_nombre", ""),
    }

    content_bytes = render_from_text(sections, metadata)

    return {
        "content_bytes": content_bytes,
        "model": model,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "processing_time_ms": elapsed_ms,
    }


def _parse_sections(text: str) -> list[dict[str, Any]]:
    """Parse Claude's response into sections.

    Expects output formatted with markdown-style headings:
    ## Section Title       -> level 1
    ### Subsection Title   -> level 2
    Content paragraphs...
    """
    sections: list[dict[str, Any]] = []
    current_title = ""
    current_level = 1
    current_content_lines: list[str] = []

    def _flush() -> None:
        if current_title or current_content_lines:
            sections.append({
                "title": current_title,
                "content": "\n".join(current_content_lines).strip(),
                "level": current_level,
            })

    for line in text.split("\n"):
        if line.startswith("## ") and not line.startswith("### "):
            _flush()
            current_title = line[3:].strip()
            current_level = 1
            current_content_lines = []
        elif line.startswith("### "):
            _flush()
            current_title = line[4:].strip()
            current_level = 2
            current_content_lines = []
        else:
            current_content_lines.append(line)

    _flush()

    # If no sections were parsed, wrap all text as a single section
    if not sections:
        sections = [{"title": "", "content": text.strip(), "level": 1}]

    return sections
