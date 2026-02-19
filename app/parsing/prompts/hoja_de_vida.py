from __future__ import annotations

PROMPT = """Extrae la siguiente información de esta hoja de vida (formato SIGEP / función pública):

- full_name: Nombre completo
- cedula_number: Número de cédula
- profession: Profesión principal
- specializations: Lista de especializaciones, maestrías, doctorados
- education: Lista de estudios, cada uno con:
  - institution: Institución educativa
  - degree: Título obtenido
  - field_of_study: Área de estudio
  - start_year: Año de inicio
  - end_year: Año de finalización
- work_experiences: Lista de experiencias laborales, cada una con:
  - entity_name: Nombre de la entidad
  - position_title: Cargo
  - start_date: Fecha de inicio (YYYY-MM-DD)
  - end_date: Fecha de terminación (YYYY-MM-DD)
- languages: Lista de idiomas

Texto del documento:
{text}"""
