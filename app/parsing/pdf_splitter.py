from __future__ import annotations

import uuid
from pathlib import Path


def split_pdf_by_pages(
    pdf_content: bytes,
    start_page: int,
    end_page: int,
    output_dir: Path,
) -> tuple[bytes, str]:
    """Split a PDF extracting pages from start_page to end_page (1-indexed, inclusive).

    Returns (split_pdf_bytes, output_filename).
    """
    import fitz

    src_doc = fitz.open(stream=pdf_content, filetype="pdf")
    new_doc = fitz.open()

    # Convert to 0-indexed
    for page_num in range(start_page - 1, min(end_page, len(src_doc))):
        new_doc.insert_pdf(src_doc, from_page=page_num, to_page=page_num)

    output_filename = f"{uuid.uuid4().hex}.pdf"
    output_path = output_dir / output_filename

    output_dir.mkdir(parents=True, exist_ok=True)
    new_doc.save(str(output_path))

    split_bytes = output_path.read_bytes()

    new_doc.close()
    src_doc.close()

    return split_bytes, output_filename
