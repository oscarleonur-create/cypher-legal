from __future__ import annotations

PROMPT = """Extrae la siguiente información de esta cédula de ciudadanía colombiana:

- full_name: Nombre completo
- cedula_number: Número de cédula
- date_of_birth: Fecha de nacimiento (formato YYYY-MM-DD)
- place_of_birth: Lugar de nacimiento
- issue_date: Fecha de expedición (formato YYYY-MM-DD)
- blood_type: Grupo sanguíneo y RH

Texto del documento:
{text}"""
