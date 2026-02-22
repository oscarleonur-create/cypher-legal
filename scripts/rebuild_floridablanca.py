#!/usr/bin/env python3
"""
Rebuild ALL 7 floridablanca .docx template files.

For .docx sources (5 files): copy source, keep tables/headers/footers/images,
clear body paragraphs, insert template text with proper formatting.

For .doc sources (2 files): build from scratch with institutional header table.
"""

import os
import shutil
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

BASE = "/Users/oscarleonuribe/Documents/legal"
FORMATS = os.path.join(BASE, "formats")
FLORIDA = os.path.join(FORMATS, "floridablanca")
BACKUP = "/tmp/floridablanca_backup"
LOGO_PATH = os.path.join(FLORIDA, "images", "requerimiento_tecnico_1.jpeg")


# --- Helpers ----------------------------------------------------------------

def backup_existing():
    """Back up existing floridablanca files."""
    if os.path.exists(BACKUP):
        shutil.rmtree(BACKUP)
    os.makedirs(BACKUP, exist_ok=True)
    for f in os.listdir(FLORIDA):
        src = os.path.join(FLORIDA, f)
        if os.path.isfile(src) and f.endswith(".docx"):
            shutil.copy2(src, os.path.join(BACKUP, f))
            print(f"  Backed up: {f}")


def set_run_font(run, size=10, bold=False, name="Arial", color=None):
    """Set font properties on a run."""
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = parse_xml(
            f'<w:rFonts {nsdecls("w")} w:ascii="{name}" w:hAnsi="{name}" w:cs="{name}"/>'
        )
        rPr.insert(0, rFonts)
    else:
        rFonts.set(qn("w:ascii"), name)
        rFonts.set(qn("w:hAnsi"), name)
        rFonts.set(qn("w:cs"), name)
    if color:
        run.font.color.rgb = RGBColor(*color)


def clear_body_paragraphs(doc):
    """Remove all <w:p> elements from document body that are NOT inside tables."""
    body = doc.element.body
    for child in list(body):
        if child.tag == qn("w:p"):
            body.remove(child)


def clear_cell_text(cell):
    """Clear all text from a cell while preserving formatting."""
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.text = ""
        # Also clear direct text nodes
        p_elem = paragraph._element
        for r in list(p_elem.findall(qn("w:r"))):
            for t in r.findall(qn("w:t")):
                t.text = ""


def set_cell_text(cell, text, bold=False, size=10, alignment=None):
    """Set cell text preserving cell formatting, replacing all content."""
    # Clear existing content
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.text = ""

    # Use first paragraph
    if cell.paragraphs:
        p = cell.paragraphs[0]
        if alignment is not None:
            p.alignment = alignment
        if p.runs:
            p.runs[0].text = text
            set_run_font(p.runs[0], size=size, bold=bold)
        else:
            run = p.add_run(text)
            set_run_font(run, size=size, bold=bold)
    else:
        p = cell.add_paragraph()
        if alignment is not None:
            p.alignment = alignment
        run = p.add_run(text)
        set_run_font(run, size=size, bold=bold)


def clear_cell_verification(cell):
    """Clear verification cells (Si/No/N.A.) in checklist tables."""
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.text = ""


def copy_source(source_name):
    """Copy source .docx to temp, return path."""
    src = os.path.join(FORMATS, source_name)
    tmp = os.path.join("/tmp", f"temp_{source_name.replace(' ', '_')}")
    shutil.copy2(src, tmp)
    return tmp


def add_body_paragraph(doc, text, bold=False, size=10,
                       alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
                       space_after=6, space_before=0):
    """Add a body paragraph to the document with proper formatting."""
    p = doc.add_paragraph()
    if alignment is not None:
        p.alignment = alignment
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold)
    pf = p.paragraph_format
    if space_after is not None:
        pf.space_after = Pt(space_after)
    if space_before is not None:
        pf.space_before = Pt(space_before)
    pf.line_spacing = Pt(12)
    return p


def add_section_header(doc, text, size=10):
    """Add a bold section header paragraph."""
    return add_body_paragraph(doc, text, bold=True, size=size,
                              alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
                              space_after=3, space_before=6)


def add_template_var(doc, text, size=10):
    """Add a template variable paragraph."""
    return add_body_paragraph(doc, text, bold=False, size=size,
                              alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
                              space_after=3, space_before=0)


def create_institutional_header_table(doc, title_text, office_text,
                                       codigo, version, fecha_elab,
                                       fecha_aprob, trd, proceso_text):
    """Create a 5x4 institutional header table with logo."""
    table = doc.add_table(rows=5, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Set column widths
    for row in table.rows:
        row.cells[0].width = Cm(3.5)
        row.cells[1].width = Cm(9.0)
        row.cells[2].width = Cm(2.5)
        row.cells[3].width = Cm(2.5)

    GREEN_SHADING = "C5DFB3"

    # Add borders and shading to all cells
    for ri, row in enumerate(table.rows):
        for ci, cell in enumerate(row.cells):
            tc = cell._tc
            tcPr = tc.get_or_add_tcPr()
            borders = parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                '  <w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                '  <w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                '  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                '  <w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                '</w:tcBorders>'
            )
            tcPr.append(borders)
            if ci == 2:
                shading = parse_xml(
                    f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{GREEN_SHADING}"/>'
                )
                tcPr.append(shading)

    # Merge column 0 vertically (logo column)
    for ri in range(1, 5):
        table.cell(0, 0).merge(table.cell(ri, 0))

    # Merge title cells (rows 0-1, col 1)
    table.cell(0, 1).merge(table.cell(1, 1))

    # Merge office cells (rows 2-3, col 1)
    table.cell(2, 1).merge(table.cell(3, 1))

    # Add logo to first cell
    cell_0_0 = table.cell(0, 0)
    p = cell_0_0.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    if os.path.exists(LOGO_PATH):
        run.add_picture(LOGO_PATH, width=Cm(2.5))

    # Title (merged rows 0-1, col 1)
    set_cell_text(table.cell(0, 1), title_text, bold=True, size=9,
                  alignment=WD_ALIGN_PARAGRAPH.CENTER)

    # Office (merged rows 2-3, col 1)
    set_cell_text(table.cell(2, 1), office_text, bold=False, size=9,
                  alignment=WD_ALIGN_PARAGRAPH.CENTER)

    # Process row (row 4, col 1)
    set_cell_text(table.cell(4, 1), proceso_text, bold=False, size=8,
                  alignment=WD_ALIGN_PARAGRAPH.CENTER)

    # Metadata labels and values
    labels = ["CODIGO", "VERSION", "FECHA ELAB", "FECHA APROB", "TRD"]
    values = [codigo, version, fecha_elab, fecha_aprob, trd]
    for ri, (label, value) in enumerate(zip(labels, values)):
        set_cell_text(table.cell(ri, 2), label, bold=True, size=7,
                      alignment=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(table.cell(ri, 3), value, bold=False, size=7,
                      alignment=WD_ALIGN_PARAGRAPH.CENTER)

    return table


def get_file_info(path):
    """Get file size and document info."""
    size = os.path.getsize(path)
    doc = Document(path)
    tables = len(doc.tables)
    images = 0
    for section in doc.sections:
        images += len(section.header._element.findall(".//" + qn("wp:inline")))
        images += len(section.header._element.findall(".//" + qn("wp:anchor")))
        images += len(section.footer._element.findall(".//" + qn("wp:inline")))
        images += len(section.footer._element.findall(".//" + qn("wp:anchor")))
    body = doc.element.body
    images += len(body.findall(".//" + qn("wp:inline")))
    images += len(body.findall(".//" + qn("wp:anchor")))
    return size, tables, images


# --- File Builders ----------------------------------------------------------

def build_certificado_idoneidad():
    """Build certificado_idoneidad.docx from source copy."""
    print("\n[1/7] Building certificado_idoneidad.docx...")
    tmp = copy_source("Certificado de idoneidad.docx")
    doc = Document(tmp)

    # === TABLE[0]: Contract header (5x2) ===
    t0 = doc.tables[0]
    set_cell_text(t0.cell(0, 1), "{{ciudad}}, {{fecha}}", size=10)
    set_cell_text(t0.cell(1, 1), "{{contractor_nombre}}", size=10)
    set_cell_text(t0.cell(2, 1), "{{objeto}}", size=10)
    set_cell_text(t0.cell(3, 1), "${{valor_total}} COP", size=10)
    set_cell_text(t0.cell(4, 1), "{{plazo_meses}} meses", size=10)

    # === TABLE[1]: Document checklist (9x5) ===
    t1 = doc.tables[1]
    for ri in range(2, len(t1.rows)):
        for ci in [1, 2, 3, 4]:
            clear_cell_verification(t1.cell(ri, ci))

    # === TABLE[2]: Experience checklist (11x5) ===
    t2 = doc.tables[2]
    for ri in range(2, len(t2.rows)):
        for ci in [1, 2, 3, 4]:
            clear_cell_verification(t2.cell(ri, ci))

    # === TABLE[3]: Background checks header (2x3) ===
    t3 = doc.tables[3]
    clear_cell_verification(t3.cell(1, 1))
    clear_cell_verification(t3.cell(1, 2))

    # === TABLE[4]: Background checks (8x3) ===
    t4 = doc.tables[4]
    for ri in range(1, len(t4.rows)):
        for ci in [1, 2]:
            clear_cell_verification(t4.cell(ri, ci))

    # === TABLE[5]: Profile verification (4x4) ===
    t5 = doc.tables[5]
    for ri in range(1, len(t5.rows)):
        for ci in [1, 2, 3]:
            clear_cell_verification(t5.cell(ri, ci))

    # === TABLE[6]: Signature block (2x1) ===
    t6 = doc.tables[6]
    set_cell_text(t6.cell(0, 0), "ORDENADOR DEL GASTO", bold=True, size=10,
                  alignment=WD_ALIGN_PARAGRAPH.CENTER)
    cell_sig = t6.cell(1, 0)
    for p in cell_sig.paragraphs:
        for run in p.runs:
            run.text = ""
    p = cell_sig.paragraphs[0]
    if not p.runs:
        p.add_run("")
    p.runs[0].text = "{{supervisor_nombre}}"
    set_run_font(p.runs[0], size=10, bold=True)
    run2 = p.add_run("\n{{supervisor_cargo}}")
    set_run_font(run2, size=10, bold=False)

    # === BODY PARAGRAPHS: Clear and replace ===
    clear_body_paragraphs(doc)

    add_body_paragraph(doc, "CERTIFICADO DE IDONEIDAD Y EXPERIENCIA",
                       bold=True, size=12,
                       alignment=WD_ALIGN_PARAGRAPH.CENTER,
                       space_after=12, space_before=12)

    add_section_header(doc, "1. PERFIL REQUERIDO")
    add_template_var(doc, "{{perfil_requerido_texto}}")
    add_template_var(doc, "Objeto contractual: {{objeto}}")
    add_template_var(doc, "Perfil minimo: {{perfil_requerido}}")

    add_section_header(doc, "2. ANALISIS DE LA HOJA DE VIDA")
    add_template_var(doc, "Contratista: {{contractor_nombre}}")
    add_template_var(doc, "Cedula: {{contractor_cedula}}")
    add_template_var(doc, "Profesion: {{contractor_profesion}}")
    add_template_var(doc, "Tarjeta profesional: {{contractor_tarjeta}}")
    add_template_var(doc, "Especializaciones: {{contractor_especializaciones}}")
    add_template_var(doc, "{{analisis_hoja_vida}}")

    add_section_header(doc, "3. EXPERIENCIA ACREDITADA")
    add_template_var(doc, "{{experiencia_detallada}}")

    add_section_header(doc, "4. CERTIFICACION")
    add_template_var(doc, "{{certificacion_idoneidad}}")

    add_section_header(doc, "5. RECOMENDACION")
    add_template_var(doc, "{{recomendacion}}")

    output = os.path.join(FLORIDA, "certificado_idoneidad.docx")
    doc.save(output)
    os.remove(tmp)
    print(f"  Saved: {output}")
    return output


def build_certificado_inexistencia():
    """Build certificado_inexistencia.docx from source copy."""
    print("\n[2/7] Building certificado_inexistencia.docx...")
    tmp = copy_source("Certificado de inexestencia o insuficiencia de personal.docx")
    doc = Document(tmp)

    # TABLE[0]: Header table (5x4) with logo - keep as-is

    # === BODY PARAGRAPHS: Clear and replace ===
    clear_body_paragraphs(doc)

    add_body_paragraph(doc, "CERTIFICACION DE INEXISTENCIA O INSUFICIENCIA DE PERSONAL",
                       bold=True, size=12, alignment=WD_ALIGN_PARAGRAPH.CENTER,
                       space_after=12, space_before=12)

    add_template_var(doc, "{{certificacion_texto}}")

    add_section_header(doc, "JUSTIFICACION:")
    add_template_var(doc, "{{justificacion_necesidad}}")

    add_section_header(doc, "OBJETO CONTRACTUAL:")
    add_template_var(doc, "{{objeto}}")

    add_section_header(doc, "PERFIL REQUERIDO:")
    add_template_var(doc, "{{perfil_requerido}}")

    add_section_header(doc, "FUNDAMENTO LEGAL:")
    add_template_var(doc, "{{fundamento_legal}}")

    add_body_paragraph(doc,
        "Se expide la presente certificacion para los fines pertinentes.",
        space_after=12, space_before=12)

    add_body_paragraph(doc, "{{supervisor_nombre}}", bold=True,
                       space_after=0, space_before=12)
    add_body_paragraph(doc, "{{supervisor_cargo}}", space_after=0, space_before=0)
    add_body_paragraph(doc, "{{entidad_nombre}}", space_after=6, space_before=0)

    output = os.path.join(FLORIDA, "certificado_inexistencia.docx")
    doc.save(output)
    os.remove(tmp)
    print(f"  Saved: {output}")
    return output


def build_invitacion():
    """Build invitacion.docx from source copy."""
    print("\n[3/7] Building invitacion.docx...")
    tmp = copy_source("Invitacion a presentar propuesta.docx")
    doc = Document(tmp)

    # Header table and footer preserved.
    # No body tables.

    # === BODY PARAGRAPHS: Clear and replace ===
    clear_body_paragraphs(doc)

    add_body_paragraph(doc, "INVITACION A PRESENTAR PROPUESTA",
                       bold=True, size=12,
                       alignment=WD_ALIGN_PARAGRAPH.CENTER,
                       space_after=3, space_before=12)
    add_body_paragraph(doc, "CONTRATACION DIRECTA - PRESTACION DE SERVICIOS",
                       bold=True, size=11,
                       alignment=WD_ALIGN_PARAGRAPH.CENTER,
                       space_after=12, space_before=0)

    add_body_paragraph(doc, "Senor(a)", space_after=0, space_before=6)
    add_body_paragraph(doc, "{{contractor_nombre}}", bold=True,
                       space_after=0, space_before=0)
    add_body_paragraph(doc, "C.C. {{contractor_cedula}}",
                       space_after=0, space_before=0)
    add_body_paragraph(doc, "Ciudad", space_after=6, space_before=0)

    add_body_paragraph(doc,
        "Asunto: Invitacion a presentar propuesta para contratacion directa",
        bold=True, space_after=12, space_before=6)

    add_section_header(doc, "1. ANTECEDENTES")
    add_template_var(doc, "{{antecedentes}}")

    add_section_header(doc, "2. OBJETO")
    add_template_var(doc, "{{objeto}}")

    add_section_header(doc, "3. JUSTIFICACION DE LA CONTRATACION DIRECTA")
    add_template_var(doc, "{{justificacion_contratacion_directa}}")

    add_section_header(doc, "4. DESCRIPCION DEL PERFIL REQUERIDO")
    add_template_var(doc, "{{descripcion_perfil_detallado}}")

    add_section_header(doc, "5. OBLIGACIONES")
    add_template_var(doc, "{{obligaciones_texto}}")

    add_section_header(doc, "6. VALOR Y PLAZO")
    add_template_var(doc, "Valor total: ${{valor_total}} COP")
    add_template_var(doc, "Plazo: {{plazo_meses}} meses")

    add_section_header(doc, "7. CRITERIOS DE EVALUACION")
    add_template_var(doc, "{{criterios_evaluacion}}")

    add_section_header(doc, "8. CONDICIONES DE LA PROPUESTA")
    add_template_var(doc, "{{condiciones_propuesta}}")

    add_body_paragraph(doc, "Atentamente,", space_after=12, space_before=12)

    add_body_paragraph(doc, "{{supervisor_nombre}}", bold=True,
                       space_after=0, space_before=0)
    add_body_paragraph(doc, "{{supervisor_cargo}}",
                       space_after=0, space_before=0)
    add_body_paragraph(doc, "{{dependencia}}",
                       space_after=6, space_before=0)

    output = os.path.join(FLORIDA, "invitacion.docx")
    doc.save(output)
    os.remove(tmp)
    print(f"  Saved: {output}")
    return output


def build_requerimiento_tecnico():
    """Build requerimiento_tecnico.docx from source copy."""
    print("\n[4/7] Building requerimiento_tecnico.docx...")
    tmp = copy_source("Requerimiento tecnico.docx")
    doc = Document(tmp)

    # Header table preserved in header section.

    # === TABLE[0]: Main form (10x3 with merged cells) ===
    t0 = doc.tables[0]

    # Row 0: DIRIGIDO A (cols 0-1 merged) | value in col 2
    set_cell_text(t0.cell(0, 2), "{{ordenador_gasto}}", size=10)

    # Row 1: SECRETARIA (cols 0-1 merged) | value in col 2
    set_cell_text(t0.cell(1, 2), "{{dependencia}}", size=10)

    # Row 2: FECHA (cols 0-1 merged) | value in col 2
    set_cell_text(t0.cell(2, 2), "{{fecha}}", size=10)

    # Row 3: RESPONSABLE TECNICO (cols 0-1 merged) | value in col 2
    set_cell_text(t0.cell(3, 2), "{{responsable_tecnico}}", size=10)

    # Row 4: ALCANCE (all 3 cols merged) - keep header text as-is

    # Row 5: DESCRIPCION | content (cols 1-2 merged)
    set_cell_text(t0.cell(5, 1), "{{justificacion_necesidad}}", size=10)

    # Row 6: OBJETO PROPUESTO | content (cols 1-2 merged)
    set_cell_text(t0.cell(6, 1), "{{objeto}}", size=10)

    # Row 7: OBLIGACIONES | content (cols 1-2 merged)
    set_cell_text(t0.cell(7, 1), "{{obligaciones_texto}}", size=10)

    # Row 8: PLAZO | content (cols 1-2 merged)
    set_cell_text(t0.cell(8, 1), "{{plazo_meses}} meses", size=10)

    # Row 9: PERFIL | content (cols 1-2 merged)
    set_cell_text(t0.cell(9, 1), "{{perfil_requerido}}", size=10)

    # === TABLE[1]: Budget & signatures (13x3 with merged cells) ===
    t1 = doc.tables[1]

    # Row 0: ANALISIS DEL PRESUPUESTO | content (cols 1-2 merged)
    set_cell_text(t1.cell(0, 1), "{{analisis_presupuesto}}", size=10)

    # Row 1: VALOR | content
    set_cell_text(t1.cell(1, 1), "${{valor_total}} COP - {{forma_pago}}", size=10)

    # Row 2: RUBRO PRESUPUESTAL | content
    set_cell_text(t1.cell(2, 1), "{{rubro_presupuestal}}", size=10)

    # Row 3: TIPO DE IMPUTACION - keep structure
    set_cell_text(t1.cell(3, 1), "FUNCIONAMIENTO", size=10)
    set_cell_text(t1.cell(3, 2), "INVERSION\n{{tipo_imputacion}}", size=10)

    # Row 4: ALCANCE AL PLAN DE DESARROLLO - header, keep as-is

    # Rows 5-10: Plan details
    set_cell_text(t1.cell(5, 1), "{{linea_estrategica}}", size=10)
    set_cell_text(t1.cell(6, 1), "{{programa}}", size=10)
    set_cell_text(t1.cell(7, 1), "{{meta_plan_desarrollo}}", size=10)
    set_cell_text(t1.cell(8, 1), "{{seppi}}", size=10)
    set_cell_text(t1.cell(9, 1), "{{codificacion_unspsc}}", size=10)
    set_cell_text(t1.cell(10, 1), "{{codigo_plan_compras}}", size=10)

    # Row 11: RESPONSABLES - header, keep as-is

    # Row 12: Signature
    set_cell_text(t1.cell(12, 1),
                  "{{responsable_tecnico}}\n{{responsable_tecnico_cargo}}", size=10)

    # === BODY PARAGRAPHS: Clear ===
    clear_body_paragraphs(doc)

    output = os.path.join(FLORIDA, "requerimiento_tecnico.docx")
    doc.save(output)
    os.remove(tmp)
    print(f"  Saved: {output}")
    return output


def build_solicitud_cdp():
    """Build solicitud_cdp.docx from source copy."""
    print("\n[5/7] Building solicitud_cdp.docx...")
    tmp = copy_source("Solicitud de CDP.docx")
    doc = Document(tmp)

    # Header table preserved in header section.

    # === TABLE[0]: CDP form (6x2) ===
    t0 = doc.tables[0]
    set_cell_text(t0.cell(0, 0), "CONCEPTO", bold=True, size=10)
    set_cell_text(t0.cell(0, 1), "{{concepto_gasto}}", size=10)
    set_cell_text(t0.cell(1, 0), "VALOR", bold=True, size=10)
    set_cell_text(t0.cell(1, 1), "${{valor_total}} COP", size=10)
    set_cell_text(t0.cell(2, 0), "CODIGO PRESUPUESTAL", bold=True, size=10)
    set_cell_text(t0.cell(2, 1), "{{rubro_presupuestal}}", size=10)
    set_cell_text(t0.cell(3, 0), "DETALLE CODIGO PRESUPUESTAL", bold=True, size=10)
    set_cell_text(t0.cell(3, 1), "{{detalle_rubro}}", size=10)
    set_cell_text(t0.cell(4, 0), "FUENTE DE FINANCIACION", bold=True, size=10)
    set_cell_text(t0.cell(4, 1), "{{fuente_financiacion}}", size=10)
    set_cell_text(t0.cell(5, 0), "SOPORTE JURIDICO", bold=True, size=10)
    set_cell_text(t0.cell(5, 1), "{{soporte_juridico}}", size=10)

    # === BODY PARAGRAPHS: Clear and replace ===
    clear_body_paragraphs(doc)

    add_body_paragraph(doc, "SOLICITUD DE CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL",
                       bold=True, size=12, alignment=WD_ALIGN_PARAGRAPH.CENTER,
                       space_after=12, space_before=12)

    add_body_paragraph(doc, "Senor(a)", space_after=0, space_before=6)
    add_body_paragraph(doc, "SECRETARIO(A) DE HACIENDA", bold=True,
                       space_after=0, space_before=0)
    add_body_paragraph(doc, "{{entidad_nombre}}", space_after=0, space_before=0)
    add_body_paragraph(doc, "Ciudad", space_after=6, space_before=0)

    add_body_paragraph(doc,
        "Asunto: Solicitud de Certificado de Disponibilidad Presupuestal",
        bold=True, space_after=12, space_before=6)

    add_body_paragraph(doc, "Respetado(a) Secretario(a):",
                       space_after=6, space_before=6)

    add_body_paragraph(doc,
        "De manera atenta me permito solicitar la expedicion de un Certificado de "
        "Disponibilidad Presupuestal (CDP) para atender el siguiente gasto:",
        space_after=12, space_before=6)

    # Table stays in body between old and new paragraphs.
    # New paragraphs go after all body elements (tables included).

    add_section_header(doc, "OBJETO:")
    add_template_var(doc, "{{objeto}}")

    add_section_header(doc, "JUSTIFICACION:")
    add_template_var(doc, "{{justificacion_gasto}}")

    add_body_paragraph(doc, "Atentamente,", space_after=12, space_before=12)

    add_body_paragraph(doc, "{{supervisor_nombre}}", bold=True,
                       space_after=0, space_before=0)
    add_body_paragraph(doc, "{{supervisor_cargo}}",
                       space_after=0, space_before=0)
    add_body_paragraph(doc, "{{dependencia}}", space_after=6, space_before=0)

    output = os.path.join(FLORIDA, "solicitud_cdp.docx")
    doc.save(output)
    os.remove(tmp)
    print(f"  Saved: {output}")
    return output


def build_estudios_previos():
    """Build estudios_previos.docx from scratch with institutional header."""
    print("\n[6/7] Building estudios_previos.docx (from scratch)...")
    doc = Document()

    # Set default font
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Arial"
    font.size = Pt(10)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.line_spacing = Pt(12)

    # Set narrow margins
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.0)

    # Create institutional header table
    create_institutional_header_table(
        doc,
        title_text="ESTUDIOS Y DOCUMENTOS PREVIOS\nCONTRATO PRESTACION DE SERVICIOS",
        office_text="OFICINA DE CONTRATACION",
        codigo="GC-F-XX",
        version="01",
        fecha_elab="01/01/2024",
        fecha_aprob="01/01/2024",
        trd="103-14",
        proceso_text="PROCESO: GESTION DE LA CONTRATACION"
    )

    add_body_paragraph(doc, "", space_after=6, space_before=6)

    add_body_paragraph(doc, "ESTUDIOS Y DOCUMENTOS PREVIOS",
                       bold=True, size=12,
                       alignment=WD_ALIGN_PARAGRAPH.CENTER,
                       space_after=3, space_before=6)
    add_body_paragraph(doc, "CONTRATO DE PRESTACION DE SERVICIOS PROFESIONALES",
                       bold=True, size=11,
                       alignment=WD_ALIGN_PARAGRAPH.CENTER,
                       space_after=3, space_before=0)
    add_body_paragraph(doc, "CONTRATACION DIRECTA",
                       bold=True, size=11,
                       alignment=WD_ALIGN_PARAGRAPH.CENTER,
                       space_after=12, space_before=0)

    add_section_header(doc, "1. DESCRIPCION DE LA NECESIDAD")
    add_template_var(doc, "{{descripcion_necesidad}}")

    add_section_header(doc, "2. OBJETO A CONTRATAR")
    add_template_var(doc, "{{objeto_contratar}}")

    add_section_header(doc, "3. OBLIGACIONES DEL CONTRATISTA")
    add_template_var(doc, "{{obligaciones_contratista}}")

    add_section_header(doc, "4. OBLIGACIONES DEL SUPERVISOR")
    add_template_var(doc, "{{obligaciones_supervisor}}")

    add_section_header(doc, "5. FUNDAMENTOS JURIDICOS")
    add_template_var(doc, "{{fundamentos_juridicos}}")

    add_section_header(doc, "6. ANALISIS DEL SECTOR")
    add_template_var(doc, "{{analisis_sector}}")

    add_section_header(doc, "7. VALOR ESTIMADO DEL CONTRATO")
    add_template_var(doc, "Valor total: ${{valor_total}} COP")
    add_template_var(doc, "Valor mensual: ${{valor_mensual}} COP")
    add_template_var(doc, "{{justificacion_valor}}")

    add_section_header(doc, "8. PLAZO DE EJECUCION")
    add_template_var(doc,
        "El plazo de ejecucion del contrato sera de {{plazo_meses}} meses, "
        "contados a partir del cumplimiento de los requisitos de "
        "perfeccionamiento y ejecucion.")

    add_section_header(doc, "9. FORMA DE PAGO")
    add_template_var(doc, "{{forma_pago}}")

    add_section_header(doc, "10. SUPERVISION")
    add_template_var(doc,
        "La supervision del contrato estara a cargo de "
        "{{supervisor_nombre}}, {{supervisor_cargo}}.")

    add_section_header(doc, "11. ANALISIS DE RIESGOS")
    add_template_var(doc, "{{analisis_riesgos}}")

    add_section_header(doc, "12. GARANTIAS")
    add_template_var(doc, "{{garantias}}")

    add_body_paragraph(doc, "", space_after=12, space_before=12)
    add_body_paragraph(doc, "{{supervisor_nombre}}", bold=True,
                       space_after=0, space_before=0)
    add_body_paragraph(doc, "{{supervisor_cargo}}",
                       space_after=0, space_before=0)
    add_body_paragraph(doc, "{{dependencia}}",
                       space_after=6, space_before=0)

    output = os.path.join(FLORIDA, "estudios_previos.docx")
    doc.save(output)
    print(f"  Saved: {output}")
    return output


def build_minuta():
    """Build minuta.docx from scratch with institutional header + signature table."""
    print("\n[7/7] Building minuta.docx (from scratch)...")
    doc = Document()

    # Set default font
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Arial"
    font.size = Pt(10)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.line_spacing = Pt(12)

    # Set narrow margins
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.0)

    # Create institutional header table
    create_institutional_header_table(
        doc,
        title_text="MINUTA DE CONTRATO\nPRESTACION DE SERVICIOS PROFESIONALES",
        office_text="OFICINA DE CONTRATACION",
        codigo="GC-F-XX",
        version="01",
        fecha_elab="01/01/2024",
        fecha_aprob="01/01/2024",
        trd="103-14",
        proceso_text="PROCESO: GESTION DE LA CONTRATACION"
    )

    add_body_paragraph(doc, "", space_after=6, space_before=6)

    add_body_paragraph(doc, "CONTRATO DE PRESTACION DE SERVICIOS PROFESIONALES",
                       bold=True, size=12,
                       alignment=WD_ALIGN_PARAGRAPH.CENTER,
                       space_after=3, space_before=6)
    add_body_paragraph(doc, "No. {{contract_number}} DE {{year}}",
                       bold=True, size=11,
                       alignment=WD_ALIGN_PARAGRAPH.CENTER,
                       space_after=12, space_before=0)

    # Introductory paragraph
    add_body_paragraph(doc,
        "Entre los suscritos, {{supervisor_nombre}}, identificado(a) con cedula "
        "de ciudadania, en su calidad de {{supervisor_cargo}} de "
        "{{entidad_nombre}}, NIT {{entidad_nit}}, quien para efectos del "
        "presente contrato se denominara EL CONTRATANTE, y "
        "{{contractor_nombre}}, identificado(a) con cedula de ciudadania "
        "No. {{contractor_cedula}}, quien para efectos del presente contrato "
        "se denominara EL CONTRATISTA, hemos convenido celebrar el presente "
        "contrato de prestacion de servicios profesionales, previas las "
        "siguientes:",
        space_after=12, space_before=6)

    add_section_header(doc, "CONSIDERANDO")
    add_template_var(doc, "{{considerandos}}")

    # Clauses
    clauses = [
        ("CLAUSULA PRIMERA - OBJETO", "{{clausula_objeto}}"),
        ("CLAUSULA SEGUNDA - ALCANCE", "{{clausula_alcance}}"),
        ("CLAUSULA TERCERA - OBLIGACIONES DEL CONTRATISTA",
         "{{clausula_obligaciones_contratista}}"),
        ("CLAUSULA CUARTA - OBLIGACIONES DE LA ENTIDAD",
         "{{clausula_obligaciones_entidad}}"),
        ("CLAUSULA QUINTA - VALOR Y FORMA DE PAGO", "{{clausula_valor_pago}}"),
        ("CLAUSULA SEXTA - PLAZO DE EJECUCION", "{{clausula_plazo}}"),
        ("CLAUSULA SEPTIMA - SUPERVISION", "{{clausula_supervision}}"),
        ("CLAUSULA OCTAVA - GARANTIAS Y POLIZAS", "{{clausula_garantias}}"),
        ("CLAUSULA NOVENA - INHABILIDADES E INCOMPATIBILIDADES",
         "{{clausula_inhabilidades}}"),
        ("CLAUSULA DECIMA - CLAUSULA PENAL", "{{clausula_penal}}"),
        ("CLAUSULA DECIMA PRIMERA - INDEMNIDAD", "{{clausula_indemnidad}}"),
        ("CLAUSULA DECIMA SEGUNDA - CESION Y SUBCONTRATACION",
         "{{clausula_cesion}}"),
        ("CLAUSULA DECIMA TERCERA - SUSPENSION", "{{clausula_suspension}}"),
        ("CLAUSULA DECIMA CUARTA - TERMINACION ANTICIPADA",
         "{{clausula_terminacion}}"),
        ("CLAUSULA DECIMA QUINTA - LIQUIDACION", "{{clausula_liquidacion}}"),
        ("CLAUSULA DECIMA SEXTA - DOMICILIO Y PERFECCIONAMIENTO",
         "{{clausula_domicilio}}"),
    ]

    for header, var in clauses:
        add_section_header(doc, header)
        add_template_var(doc, var)

    # Closing text
    add_body_paragraph(doc,
        "Para constancia se firma en dos (2) ejemplares del mismo tenor y "
        "valor, en la ciudad de {{ciudad}}.",
        space_after=12, space_before=12)

    # === Signature table (4x2) ===
    sig_table = doc.add_table(rows=4, cols=2)
    sig_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for row in sig_table.rows:
        row.cells[0].width = Cm(8.0)
        row.cells[1].width = Cm(8.0)

    # Add borders
    for row in sig_table.rows:
        for cell in row.cells:
            tc = cell._tc
            tcPr = tc.get_or_add_tcPr()
            borders = parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                '  <w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                '  <w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                '  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                '  <w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
                '</w:tcBorders>'
            )
            tcPr.append(borders)

    # Row 0: Headers
    set_cell_text(sig_table.cell(0, 0), "EL CONTRATANTE", bold=True, size=10,
                  alignment=WD_ALIGN_PARAGRAPH.CENTER)
    set_cell_text(sig_table.cell(0, 1), "EL CONTRATISTA", bold=True, size=10,
                  alignment=WD_ALIGN_PARAGRAPH.CENTER)

    # Row 1: Empty (signature space)
    set_cell_text(sig_table.cell(1, 0), "", size=10)
    set_cell_text(sig_table.cell(1, 1), "", size=10)
    # Set minimum height for signature space
    trPr = sig_table.rows[1]._tr.get_or_add_trPr()
    trHeight = parse_xml(
        f'<w:trHeight {nsdecls("w")} w:val="720" w:hRule="atLeast"/>'
    )
    trPr.append(trHeight)

    # Row 2: Names
    set_cell_text(sig_table.cell(2, 0), "{{supervisor_nombre}}", bold=True,
                  size=10, alignment=WD_ALIGN_PARAGRAPH.CENTER)
    set_cell_text(sig_table.cell(2, 1), "{{contractor_nombre}}", bold=True,
                  size=10, alignment=WD_ALIGN_PARAGRAPH.CENTER)

    # Row 3: Cargo/ID
    set_cell_text(sig_table.cell(3, 0), "{{supervisor_cargo}}", size=10,
                  alignment=WD_ALIGN_PARAGRAPH.CENTER)
    set_cell_text(sig_table.cell(3, 1), "C.C. {{contractor_cedula}}", size=10,
                  alignment=WD_ALIGN_PARAGRAPH.CENTER)

    output = os.path.join(FLORIDA, "minuta.docx")
    doc.save(output)
    print(f"  Saved: {output}")
    return output


# --- Main -------------------------------------------------------------------

def main():
    print("=" * 70)
    print("FLORIDABLANCA TEMPLATE REBUILD SCRIPT")
    print("=" * 70)

    # Step 1: Backup
    print("\n--- Backing up existing files ---")
    backup_existing()

    # Step 2: Ensure output directory
    os.makedirs(FLORIDA, exist_ok=True)

    # Step 3: Build all 7 files
    outputs = []
    outputs.append(build_certificado_idoneidad())
    outputs.append(build_certificado_inexistencia())
    outputs.append(build_invitacion())
    outputs.append(build_requerimiento_tecnico())
    outputs.append(build_solicitud_cdp())
    outputs.append(build_estudios_previos())
    outputs.append(build_minuta())

    # Step 4: Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"{'File':<40} {'Size':>8} {'Tables':>7} {'Images':>7}")
    print("-" * 70)
    for path in outputs:
        fname = os.path.basename(path)
        size, tables, images = get_file_info(path)
        size_kb = size / 1024
        print(f"{fname:<40} {size_kb:>7.1f}K {tables:>7} {images:>7}")

    print("-" * 70)
    print(f"\nBackup location: {BACKUP}")
    print(f"Output location: {FLORIDA}")
    print("\nAll 7 files rebuilt successfully!")


if __name__ == "__main__":
    main()
