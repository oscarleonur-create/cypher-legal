from __future__ import annotations

PROMPT = """Extrae la siguiente información de esta hoja de vida (formato SIGEP / función pública):

DATOS PERSONALES:
- full_name: Nombre completo
- cedula_number: Número de cédula
- email: Correo electrónico
- phone: Número de teléfono o celular
- city: Ciudad de residencia
- department: Departamento
- address: Dirección de residencia
- profession: Profesión principal o título académico más relevante
- professional_card_number: Número de tarjeta profesional (si aplica)
- specializations: Lista de especializaciones, maestrías, doctorados
- languages: Lista de idiomas

FORMACIÓN ACADÉMICA:
- education: Lista de estudios, cada uno con:
  - institution: Institución educativa
  - degree: Título obtenido
  - field_of_study: Área de estudio
  - start_year: Año de inicio
  - end_year: Año de finalización

EXPERIENCIA LABORAL:
- work_experiences: Lista de TODAS las experiencias laborales, cada una con:
  - entity_name: Nombre completo de la entidad o empresa
  - entity_nit: NIT de la entidad (si aparece)
  - entity_type: "public" si es entidad pública/estatal, "private" si es empresa privada
  - position_title: Cargo o función desempeñada
  - contract_object: Objeto del contrato o descripción de funciones
  - contract_number: Número de contrato (si aparece)
  - contract_value: Valor del contrato en pesos colombianos, solo el número sin signos ni puntos de miles (ej: "4400000.00")
  - start_date: Fecha de inicio (YYYY-MM-DD)
  - end_date: Fecha de terminación (YYYY-MM-DD)
  - duration_months: Duración en meses (calcular si no aparece explícitamente)
  - keywords: Lista de palabras clave que describen las actividades realizadas

NOTAS:
- Incluye TODAS las experiencias laborales, no solo las más recientes.
- Para entity_type, clasifica como "public" entidades como alcaldías, gobernaciones, ministerios, áreas metropolitanas, etc.
- Si un campo no aparece en el documento, usa null.
- Para contract_value, extrae solo el número sin formato (sin "$", sin puntos de miles).

Texto del documento:
{text}"""
