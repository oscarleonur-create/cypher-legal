"""DOCX rendering engine.

- render_template: Renders a .docx Jinja2 template using docxtpl.
- render_format_template: Renders an entity-specific format template with context.
- render_from_text: Creates a .docx from structured text sections using python-docx.
"""

from __future__ import annotations

import io
import logging
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from docxtpl import DocxTemplate  # type: ignore[import-untyped]

from app.config import settings

logger = logging.getLogger(__name__)


def render_template(template_name: str, context: dict[str, Any]) -> bytes:
    """Render a .docx Jinja2 template and return the document bytes."""
    template_path = settings.TEMPLATES_DIR / template_name
    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")

    tpl = DocxTemplate(str(template_path))
    tpl.render(context)

    buffer = io.BytesIO()
    tpl.save(buffer)
    return buffer.getvalue()


def render_format_template(template_path: Path, context: dict[str, Any]) -> bytes:
    """Render an entity-specific format DOCX template with the given context."""
    if not template_path.exists():
        raise FileNotFoundError(f"Format template not found: {template_path}")

    tpl = DocxTemplate(str(template_path))
    tpl.render(context)

    buffer = io.BytesIO()
    tpl.save(buffer)
    return buffer.getvalue()


def get_template_variables(template_path: Path) -> set[str]:
    """Extract Jinja2 variable names from a DOCX template."""
    if not template_path.exists():
        return set()

    tpl = DocxTemplate(str(template_path))
    # docxtpl exposes undeclared variables
    try:
        variables = tpl.get_undeclared_template_variables()
    except Exception:
        logger.warning("Could not extract variables from %s", template_path)
        variables = set()

    return variables


def render_from_text(
    sections: list[dict[str, Any]],
    metadata: dict[str, Any] | None = None,
) -> bytes:
    """Create a .docx document from structured text sections.

    Each section dict has:
        - title: str (section heading)
        - content: str (paragraph text)
        - level: int (heading level, default 1)
    """
    doc = Document()

    # Set default font
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Arial"
    font.size = Pt(11)

    # Add title from metadata
    if metadata and metadata.get("title"):
        heading = doc.add_heading(metadata["title"], level=0)
        heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if metadata and metadata.get("subtitle"):
        p = doc.add_paragraph(metadata["subtitle"])
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for section in sections:
        level = section.get("level", 1)
        if section.get("title"):
            doc.add_heading(section["title"], level=int(level))

        content = section.get("content", "")
        if content:
            for paragraph_text in content.split("\n\n"):
                paragraph_text = paragraph_text.strip()
                if paragraph_text:
                    doc.add_paragraph(paragraph_text)

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
