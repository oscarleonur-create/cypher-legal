from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str | Path) -> tuple[str, int]:
    """Extract text from PDF using PyMuPDF. Returns (text, page_count)."""
    import fitz  # PyMuPDF

    doc = fitz.open(str(file_path))
    pages = []
    for page in doc:
        pages.append(page.get_text())
    doc.close()
    return "\n\n".join(pages), len(pages)


def extract_text_from_pdf_bytes(content: bytes) -> tuple[str, int]:
    """Extract text from PDF bytes. Returns (text, page_count)."""
    import fitz

    doc = fitz.open(stream=content, filetype="pdf")
    pages = []
    for page in doc:
        pages.append(page.get_text())
    doc.close()
    return "\n\n".join(pages), len(pages)


def extract_text_per_page(content: bytes) -> list[str]:
    """Extract text per page from PDF bytes. Returns list of page texts."""
    import fitz

    doc = fitz.open(stream=content, filetype="pdf")
    pages = []
    for page in doc:
        pages.append(page.get_text())
    doc.close()
    return pages


def extract_text_from_docx(file_path: str | Path) -> str:
    """Extract text from DOCX file."""
    from docx import Document

    doc = Document(str(file_path))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n\n".join(paragraphs)


def extract_text_from_docx_bytes(content: bytes) -> str:
    """Extract text from DOCX bytes."""
    import io

    from docx import Document

    doc = Document(io.BytesIO(content))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n\n".join(paragraphs)


def extract_text(content: bytes, mime_type: str) -> tuple[str, int | None]:
    """Extract text based on mime type. Returns (text, page_count or None)."""
    if mime_type == "application/pdf":
        return extract_text_from_pdf_bytes(content)
    elif mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return extract_text_from_docx_bytes(content), None
    else:
        logger.warning("Unsupported mime type for text extraction: %s", mime_type)
        return "", None
