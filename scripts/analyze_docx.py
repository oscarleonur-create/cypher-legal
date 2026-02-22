"""
Analyze .docx and .doc files in formats/ and formats/floridablanca/
to understand their structure: tables, images, paragraph styles, content.
"""

import os
import sys
from pathlib import Path
from collections import Counter

try:
    from docx import Document
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
except ImportError:
    print("python-docx not installed. Run: pip install python-docx")
    sys.exit(1)


def analyze_docx(filepath: str) -> dict:
    """Analyze a single .docx file and return structured info."""
    result = {
        "filename": os.path.basename(filepath),
        "filesize": os.path.getsize(filepath),
        "error": None,
        "tables": [],
        "num_images": 0,
        "inline_shapes": [],
        "paragraph_styles": Counter(),
        "paragraphs": [],
        "num_sections": 0,
        "headers_footers": {"headers": 0, "footers": 0},
    }

    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".doc":
        result["error"] = "SKIPPED: .doc format (binary OLE) not supported by python-docx. Only .docx (Open XML) is supported."
        return result

    try:
        doc = Document(filepath)
    except Exception as e:
        result["error"] = f"ERROR opening file: {e}"
        return result

    # --- Tables ---
    for i, table in enumerate(doc.tables):
        num_rows = len(table.rows)
        num_cols = len(table.columns)
        first_cell = ""
        if num_rows > 0 and num_cols > 0:
            first_cell = table.cell(0, 0).text[:80].strip()
        result["tables"].append({
            "index": i,
            "rows": num_rows,
            "cols": num_cols,
            "first_cell_preview": first_cell,
        })

    # --- Images / Inline Shapes ---
    result["num_images"] = len(doc.inline_shapes)
    for i, shape in enumerate(doc.inline_shapes):
        shape_info = {
            "index": i,
            "type": str(shape.type),
            "width": shape.width,
            "height": shape.height,
        }
        result["inline_shapes"].append(shape_info)

    # Also count images via relationships
    image_rels = 0
    for rel in doc.part.rels.values():
        if "image" in rel.reltype:
            image_rels += 1
    result["image_rels"] = image_rels

    # --- Sections (page layout) ---
    result["num_sections"] = len(doc.sections)

    # --- Headers/Footers ---
    header_count = 0
    footer_count = 0
    header_texts = []
    footer_texts = []
    for section in doc.sections:
        if section.header and section.header.paragraphs:
            h_text = " ".join(p.text for p in section.header.paragraphs).strip()
            if h_text:
                header_count += 1
                header_texts.append(h_text[:100])
        if section.footer and section.footer.paragraphs:
            f_text = " ".join(p.text for p in section.footer.paragraphs).strip()
            if f_text:
                footer_count += 1
                footer_texts.append(f_text[:100])
    result["headers_footers"] = {
        "headers": header_count,
        "footers": footer_count,
        "header_texts": header_texts,
        "footer_texts": footer_texts,
    }

    # --- Paragraphs ---
    for i, para in enumerate(doc.paragraphs):
        style_name = para.style.name if para.style else "(None)"
        result["paragraph_styles"][style_name] += 1

        text = para.text.strip()
        if not text:
            continue

        has_bold = any(run.bold for run in para.runs if run.bold)

        result["paragraphs"].append({
            "index": i,
            "style": style_name,
            "bold": has_bold,
            "text_preview": text[:120],
            "full_length": len(text),
        })

    return result


def print_analysis(result: dict, indent: str = ""):
    """Pretty-print one file's analysis."""
    print(f"\n{'='*90}")
    print(f"{indent}FILE: {result['filename']}  ({result['filesize']:,} bytes)")
    print(f"{'='*90}")

    if result["error"]:
        print(f"  {result['error']}")
        return

    # Tables
    print(f"\n  TABLES: {len(result['tables'])}")
    for t in result["tables"]:
        print(f"    Table #{t['index']}: {t['rows']} rows x {t['cols']} cols")
        if t["first_cell_preview"]:
            print(f"      First cell: \"{t['first_cell_preview']}\"")

    # Images
    print(f"\n  INLINE SHAPES: {result['num_images']}  |  Image relationships: {result.get('image_rels', '?')}")
    for s in result["inline_shapes"]:
        w_cm = s["width"] / 914400 * 2.54 if s["width"] else 0
        h_cm = s["height"] / 914400 * 2.54 if s["height"] else 0
        print(f"    Shape #{s['index']}: type={s['type']}, size={w_cm:.1f}cm x {h_cm:.1f}cm")

    # Sections
    print(f"\n  SECTIONS: {result['num_sections']}")
    hf = result["headers_footers"]
    print(f"    Headers with content: {hf['headers']}, Footers with content: {hf['footers']}")
    for ht in hf.get("header_texts", []):
        print(f"      Header: \"{ht}\"")
    for ft in hf.get("footer_texts", []):
        print(f"      Footer: \"{ft}\"")

    # Paragraph styles
    print(f"\n  PARAGRAPH STYLES (count):")
    for style, count in sorted(result["paragraph_styles"].items(), key=lambda x: -x[1]):
        print(f"    {style}: {count}")

    # Paragraphs (content preview)
    print(f"\n  PARAGRAPHS (non-empty): {len(result['paragraphs'])} of total in document")
    for p in result["paragraphs"]:
        bold_marker = " [BOLD]" if p["bold"] else ""
        trunc = "..." if p["full_length"] > 120 else ""
        print(f"    [{p['index']:3d}] ({p['style']}{bold_marker}) \"{p['text_preview']}{trunc}\"")


def main():
    base_dir = Path("/Users/oscarleonuribe/Documents/legal/formats")
    florida_dir = base_dir / "floridablanca"

    # --- Analyze formats/ (top-level only) ---
    print("\n" + "#"*90)
    print("#  SECTION 1: SOURCE FORMATS  (formats/)")
    print("#"*90)

    for f in sorted(base_dir.iterdir()):
        if f.is_dir():
            continue
        if f.name.startswith("."):
            continue
        if f.suffix.lower() in (".docx", ".doc"):
            result = analyze_docx(str(f))
            print_analysis(result)

    # --- Analyze floridablanca/ ---
    print("\n\n" + "#"*90)
    print("#  SECTION 2: FLORIDABLANCA GENERATED  (formats/floridablanca/)")
    print("#"*90)

    for f in sorted(florida_dir.iterdir()):
        if f.name.startswith("."):
            continue
        if f.suffix.lower() in (".docx", ".doc"):
            result = analyze_docx(str(f))
            print_analysis(result)

    # --- Summary comparison ---
    print("\n\n" + "#"*90)
    print("#  SUMMARY COMPARISON")
    print("#"*90)

    print(f"\n  {'Source formats/':40s} | {'Floridablanca/'}")
    print(f"  {'-'*40} | {'-'*40}")

    source_files = sorted([f for f in base_dir.iterdir() if f.is_file() and f.suffix.lower() in (".docx", ".doc") and not f.name.startswith(".")])
    florida_files = sorted([f for f in florida_dir.iterdir() if f.is_file() and f.suffix.lower() in (".docx", ".doc") and not f.name.startswith(".")])

    print(f"  {'File count: ' + str(len(source_files)):40s} | File count: {len(florida_files)}")
    print()

    print("  SOURCE FILES:")
    for f in source_files:
        if f.suffix.lower() == ".doc":
            print(f"    {f.name:45s} -> .doc (cannot analyze)")
            continue
        r = analyze_docx(str(f))
        tables = len(r["tables"])
        imgs = r["num_images"]
        img_rels = r.get("image_rels", 0)
        styles = len(r["paragraph_styles"])
        paras = len(r["paragraphs"])
        print(f"    {f.name:45s} -> tables={tables}, images={imgs}(rels={img_rels}), styles={styles}, paras={paras}")

    print("\n  FLORIDABLANCA FILES:")
    for f in florida_files:
        r = analyze_docx(str(f))
        tables = len(r["tables"])
        imgs = r["num_images"]
        img_rels = r.get("image_rels", 0)
        styles = len(r["paragraph_styles"])
        paras = len(r["paragraphs"])
        print(f"    {f.name:45s} -> tables={tables}, images={imgs}(rels={img_rels}), styles={styles}, paras={paras}")


if __name__ == "__main__":
    main()
