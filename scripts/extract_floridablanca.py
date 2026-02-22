#!/usr/bin/env python3
"""Extract full text content from all .docx files in the Floridablanca formats directory."""

from pathlib import Path
from docx import Document


FORMATS_DIR = Path("/Users/oscarleonuribe/Documents/legal/formats/floridablanca")

FILES = [
    "certificado_idoneidad.docx",
    "certificado_inexistencia.docx",
    "estudios_previos.docx",
    "invitacion.docx",
    "minuta.docx",
    "requerimiento_tecnico.docx",
    "solicitud_cdp.docx",
]


def extract_docx(filepath: Path) -> None:
    doc = Document(str(filepath))

    print(f"\n{'=' * 100}")
    print(f"FILE: {filepath.name}")
    print(f"{'=' * 100}")

    # --- Paragraphs ---
    print(f"\n--- PARAGRAPHS ({len(doc.paragraphs)} total) ---\n")
    for i, para in enumerate(doc.paragraphs):
        text = para.text.strip()
        if text:
            print(f"[P{i}] {text}")

    # --- Tables ---
    print(f"\n--- TABLES ({len(doc.tables)} total) ---\n")
    for t_idx, table in enumerate(doc.tables):
        print(f"  [Table {t_idx}] rows={len(table.rows)}, cols={len(table.columns)}")
        for r_idx, row in enumerate(table.rows):
            for c_idx, cell in enumerate(row.cells):
                text = cell.text.strip()
                if text:
                    print(f"    [T{t_idx} R{r_idx} C{c_idx}] {text}")
        print()

    print(f"\n{'─' * 100}")


def main():
    for filename in FILES:
        filepath = FORMATS_DIR / filename
        if filepath.exists():
            extract_docx(filepath)
        else:
            print(f"WARNING: {filepath} not found!")


if __name__ == "__main__":
    main()
