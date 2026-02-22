#!/usr/bin/env python3
"""
Extract ALL images from .docx files in /formats/ (root only, not subdirectories)
and save them to /formats/floridablanca/images/.

Extracts from:
  1. Document body (word/media/)
  2. Headers and footers (also in word/media/ within the zip)

Uses both zipfile (direct extraction) and python-docx (for relationship analysis).
Also identifies the municipal logo/shield (~1.6x1.6cm, small image appearing in most docs).
"""

import os
import zipfile
import hashlib
import shutil
from pathlib import Path
from io import BytesIO

from docx import Document
from PIL import Image

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
FORMATS_DIR = Path("/Users/oscarleonuribe/Documents/legal/formats")
OUTPUT_DIR = FORMATS_DIR / "floridablanca" / "images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Only .docx files in the root of formats/ (skip subdirectories, skip .doc)
DOCX_FILES = sorted(FORMATS_DIR.glob("*.docx"))

print(f"Found {len(DOCX_FILES)} .docx files to process:\n")
for f in DOCX_FILES:
    print(f"  - {f.name}")
print()

# ---------------------------------------------------------------------------
# Helper: sanitize document name for use in filenames
# ---------------------------------------------------------------------------
def sanitize_name(name: str) -> str:
    """Turn a document filename into a clean prefix."""
    stem = Path(name).stem
    clean = stem.lower().replace(" ", "_").replace(".", "_")
    replacements = {
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
        "ñ": "n", "ü": "u",
    }
    for old, new in replacements.items():
        clean = clean.replace(old, new)
    return clean


# ---------------------------------------------------------------------------
# Extract images
# ---------------------------------------------------------------------------
all_extracted = []
hash_to_files = {}

for docx_path in DOCX_FILES:
    doc_prefix = sanitize_name(docx_path.name)
    print(f"{'='*60}")
    print(f"Processing: {docx_path.name}")
    print(f"  Prefix: {doc_prefix}")
    print(f"{'='*60}")

    # ---- Method 1: zipfile (gets ALL media, including header/footer images) ----
    image_count = 0
    with zipfile.ZipFile(docx_path, "r") as zf:
        media_files = [
            n for n in zf.namelist()
            if n.startswith("word/media/")
            and not n.endswith("/")
        ]
        print(f"  Found {len(media_files)} media file(s) in zip:\n")

        for media_path in sorted(media_files):
            image_count += 1
            ext = Path(media_path).suffix.lstrip(".")
            out_name = f"{doc_prefix}_{image_count}.{ext}"
            out_path = OUTPUT_DIR / out_name

            data = zf.read(media_path)
            content_hash = hashlib.md5(data).hexdigest()

            # Get image dimensions using Pillow
            try:
                img = Image.open(BytesIO(data))
                width_px, height_px = img.size
                dpi = img.info.get("dpi", (96, 96))
                width_cm = width_px / dpi[0] * 2.54
                height_cm = height_px / dpi[1] * 2.54
                img_format = img.format
            except Exception as e:
                width_px, height_px = 0, 0
                width_cm, height_cm = 0.0, 0.0
                dpi = (96, 96)
                img_format = "unknown"

            with open(out_path, "wb") as fout:
                fout.write(data)

            record = {
                "source_doc": docx_path.name,
                "zip_path": media_path,
                "output_name": out_name,
                "output_path": str(out_path),
                "size_bytes": len(data),
                "width_px": width_px,
                "height_px": height_px,
                "width_cm": round(width_cm, 2),
                "height_cm": round(height_cm, 2),
                "dpi": dpi,
                "format": img_format,
                "md5": content_hash,
            }
            all_extracted.append(record)
            hash_to_files.setdefault(content_hash, []).append(out_name)

            print(f"    [{image_count}] {media_path}")
            print(f"        -> Saved as: {out_name}")
            print(f"        -> Size: {len(data):,} bytes | {width_px}x{height_px}px | {width_cm:.2f}x{height_cm:.2f}cm @ {dpi} DPI | {img_format}")
            print(f"        -> MD5: {content_hash}")
            print()

    # ---- Method 2: python-docx relationship analysis (informational) ----
    try:
        doc = Document(str(docx_path))

        header_images = set()
        footer_images = set()
        for section in doc.sections:
            for header in [section.header, section.first_page_header, section.even_page_header]:
                if header:
                    try:
                        for rel in header.part.rels.values():
                            if "image" in rel.reltype:
                                header_images.add(rel.target_ref)
                    except Exception:
                        pass
            for footer in [section.footer, section.first_page_footer, section.even_page_footer]:
                if footer:
                    try:
                        for rel in footer.part.rels.values():
                            if "image" in rel.reltype:
                                footer_images.add(rel.target_ref)
                    except Exception:
                        pass

        body_images = set()
        for rel in doc.part.rels.values():
            if "image" in rel.reltype:
                body_images.add(rel.target_ref)

        if header_images:
            print(f"  [python-docx] Header image refs: {header_images}")
        if footer_images:
            print(f"  [python-docx] Footer image refs: {footer_images}")
        if body_images:
            print(f"  [python-docx] Body image refs: {body_images}")
    except Exception as e:
        print(f"  [python-docx] Could not analyze relationships: {e}")

    print()

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print("\n" + "=" * 60)
print("EXTRACTION SUMMARY")
print("=" * 60)
print(f"Total images extracted: {len(all_extracted)}")
print(f"Output directory: {OUTPUT_DIR}\n")

print("All extracted files:")
for rec in all_extracted:
    print(f"  {rec['output_name']:55s} {rec['size_bytes']:>8,} bytes  {rec['width_px']:>4}x{rec['height_px']:<4}px  {rec['width_cm']:.1f}x{rec['height_cm']:.1f}cm  MD5:{rec['md5'][:8]}...")

# ---------------------------------------------------------------------------
# Identify duplicates (same image used across documents)
# ---------------------------------------------------------------------------
print("\n" + "-" * 60)
print("DUPLICATE IMAGES (same content, different source docs):")
print("-" * 60)
found_dup = False
for md5, files in hash_to_files.items():
    if len(files) > 1:
        found_dup = True
        print(f"  MD5 {md5[:12]}... appears in {len(files)} files:")
        for f in files:
            print(f"    - {f}")
if not found_dup:
    print("  No exact duplicates found (images may be similar but not byte-identical).")

# ---------------------------------------------------------------------------
# Identify the municipal logo/shield
# ---------------------------------------------------------------------------
print("\n" + "-" * 60)
print("MUNICIPAL LOGO/SHIELD IDENTIFICATION")
print("-" * 60)
print("Looking for small images (~1.6x1.6cm) that appear in multiple documents...\n")

logo_candidates = []
for rec in all_extracted:
    is_small = (rec["width_cm"] < 5 and rec["height_cm"] < 5) or rec["size_bytes"] < 20000
    if is_small:
        logo_candidates.append(rec)

# Deduplicate candidates by hash
seen_hashes = set()
unique_candidates = []
for rec in logo_candidates:
    if rec["md5"] not in seen_hashes:
        seen_hashes.add(rec["md5"])
        unique_candidates.append(rec)

print("Logo/shield candidates (small images):")
for rec in unique_candidates:
    dup_count = len(hash_to_files[rec["md5"]])
    marker = " <-- LIKELY LOGO (appears in multiple docs)" if dup_count >= 2 else ""
    print(f"  {rec['output_name']:55s} {rec['width_cm']:.1f}x{rec['height_cm']:.1f}cm  {rec['size_bytes']:>6,}B  in {dup_count} doc(s){marker}")

# Pick the best logo: prefer one appearing in most documents, then smallest
print()
best_logo = None
best_dup_count = 0
for rec in unique_candidates:
    dup_count = len(hash_to_files[rec["md5"]])
    if dup_count > best_dup_count:
        best_dup_count = dup_count
        best_logo = rec
    elif dup_count == best_dup_count and best_logo and rec["size_bytes"] < best_logo["size_bytes"]:
        best_logo = rec

if best_logo:
    ext = Path(best_logo["output_name"]).suffix
    logo_path = OUTPUT_DIR / f"logo_floridablanca{ext}"
    shutil.copy2(best_logo["output_path"], logo_path)
    print(f"IDENTIFIED LOGO saved as: {logo_path.name}")
    print(f"  Source: {best_logo['source_doc']} -> {best_logo['zip_path']}")
    print(f"  Dimensions: {best_logo['width_px']}x{best_logo['height_px']}px ({best_logo['width_cm']:.2f}x{best_logo['height_cm']:.2f}cm)")
    print(f"  Size: {best_logo['size_bytes']:,} bytes")
    print(f"  MD5: {best_logo['md5']}")
    print(f"  Appears in {len(hash_to_files[best_logo['md5']])} document(s)")
else:
    print("Could not automatically identify a logo. Please review the extracted images manually.")

print(f"\nAll images saved to: {OUTPUT_DIR}")
print(f"Total files in output: {len(list(OUTPUT_DIR.iterdir()))}")
