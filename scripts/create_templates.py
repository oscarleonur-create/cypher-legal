"""Create DOCX templates for contract generation.

Run once: python scripts/create_templates.py
"""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

TEMPLATES_DIR = Path(__file__).parent.parent / "app" / "generation" / "templates"
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)


def _set_style(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Arial"
    style.font.size = Pt(11)


def create_requerimiento_tecnico():
    doc = Document()
    _set_style(doc)

    h = doc.add_heading("REQUERIMIENTO TÉCNICO", level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p = doc.add_paragraph("{{ entidad_nombre }}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading("1. DEPENDENCIA SOLICITANTE", level=1)
    doc.add_paragraph("{{ dependencia }}")

    doc.add_heading("2. OBJETO", level=1)
    doc.add_paragraph("{{ objeto }}")

    doc.add_heading("3. DESCRIPCIÓN DE LA NECESIDAD", level=1)
    doc.add_paragraph("{{ descripcion_necesidad }}")

    doc.add_heading("4. OBLIGACIONES DEL CONTRATISTA", level=1)
    doc.add_paragraph("{% for ob in obligaciones %}{{ ob }}\n{% endfor %}")

    doc.add_heading("5. PERFIL REQUERIDO", level=1)
    doc.add_paragraph("{{ perfil_requerido }}")

    doc.add_heading("6. VALOR ESTIMADO", level=1)
    doc.add_paragraph("Valor total: ${{ valor_total }} COP")
    doc.add_paragraph("Valor mensual: ${{ valor_mensual }} COP")

    doc.add_heading("7. PLAZO DE EJECUCIÓN", level=1)
    doc.add_paragraph("{{ plazo_meses }} meses")

    doc.add_heading("8. ORDENADOR DEL GASTO", level=1)
    doc.add_paragraph("{{ ordenador_nombre }} - {{ ordenador_cargo }}")

    path = TEMPLATES_DIR / "requerimiento_tecnico.docx"
    doc.save(str(path))
    print(f"Created: {path}")


def create_solicitud_cdp():
    doc = Document()
    _set_style(doc)

    h = doc.add_heading("SOLICITUD DE CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL", level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p = doc.add_paragraph("{{ entidad_nombre }}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading("DATOS DE LA SOLICITUD", level=1)

    doc.add_paragraph("Dependencia solicitante: {{ dependencia }}")
    doc.add_paragraph("Objeto del gasto: {{ objeto }}")
    doc.add_paragraph("Valor solicitado: ${{ valor_total }} COP")
    doc.add_paragraph("Rubro presupuestal: {{ rubro_presupuestal }}")
    doc.add_paragraph("Fuente de financiación: {{ fuente_financiacion }}")

    doc.add_heading("JUSTIFICACIÓN", level=1)
    doc.add_paragraph("{{ descripcion_necesidad }}")

    doc.add_heading("DATOS DEL CONTRATISTA", level=1)
    doc.add_paragraph("Nombre: {{ contractor.first_name }} {{ contractor.last_name }}")
    doc.add_paragraph("Cédula: {{ contractor.cedula_number }}")

    doc.add_paragraph("")
    doc.add_paragraph("_________________________")
    doc.add_paragraph("{{ ordenador_nombre }}")
    doc.add_paragraph("{{ ordenador_cargo }}")

    path = TEMPLATES_DIR / "solicitud_cdp.docx"
    doc.save(str(path))
    print(f"Created: {path}")


def create_invitacion():
    doc = Document()
    _set_style(doc)

    h = doc.add_heading("INVITACIÓN A CONTRATAR", level=0)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p = doc.add_paragraph("{{ entidad_nombre }}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph("NIT: {{ entidad_nit }}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph("")
    doc.add_paragraph(
        "{{ entidad_nombre }}, en uso de sus facultades legales y en especial "
        "las conferidas por la Ley 80 de 1993, Ley 1150 de 2007 y el Decreto "
        "1082 de 2015, se permite invitar a:"
    )

    doc.add_heading("DATOS DEL INVITADO", level=1)
    doc.add_paragraph("Nombre: {{ contractor.first_name }} {{ contractor.last_name }}")
    doc.add_paragraph("Cédula: {{ contractor.cedula_number }}")
    doc.add_paragraph("Profesión: {{ contractor.profession }}")

    doc.add_heading("OBJETO", level=1)
    doc.add_paragraph("{{ objeto }}")

    doc.add_heading("CONDICIONES DEL CONTRATO", level=1)
    doc.add_paragraph("Valor: ${{ valor_total }} COP")
    doc.add_paragraph("Plazo: {{ plazo_meses }} meses")
    doc.add_paragraph("Ordenador del Gasto: {{ ordenador_nombre }} - {{ ordenador_cargo }}")

    doc.add_heading("OBLIGACIONES", level=1)
    doc.add_paragraph("{% for ob in obligaciones %}{{ ob }}\n{% endfor %}")

    doc.add_heading("REQUISITOS", level=1)
    doc.add_paragraph(
        "{% if requisitos %}{% for req in requisitos %}{{ req }}\n{% endfor %}"
        "{% else %}Los requisitos serán los establecidos en los estudios previos.{% endif %}"
    )

    doc.add_heading("DOCUMENTOS REQUERIDOS", level=1)
    doc.add_paragraph(
        "Para la celebración del contrato, el invitado deberá allegar los "
        "siguientes documentos:\n"
        "1. Fotocopia de la cédula de ciudadanía\n"
        "2. Fotocopia del RUT actualizado\n"
        "3. Certificación bancaria\n"
        "4. Certificado de antecedentes disciplinarios\n"
        "5. Certificado de antecedentes fiscales\n"
        "6. Certificado de antecedentes judiciales\n"
        "7. Certificaciones de experiencia\n"
        "8. Hoja de vida actualizada\n"
        "9. Examen médico pre-ocupacional\n"
        "10. Afiliación a seguridad social"
    )

    doc.add_paragraph("")
    doc.add_paragraph("_________________________")
    doc.add_paragraph("{{ ordenador_nombre }}")
    doc.add_paragraph("{{ ordenador_cargo }}")
    doc.add_paragraph("{{ dependencia }}")

    path = TEMPLATES_DIR / "invitacion.docx"
    doc.save(str(path))
    print(f"Created: {path}")


if __name__ == "__main__":
    create_requerimiento_tecnico()
    create_solicitud_cdp()
    create_invitacion()
    print("All templates created successfully.")
