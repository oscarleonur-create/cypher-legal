from __future__ import annotations

SYSTEM_PROMPT = """Eres un asistente experto en documentos legales colombianos para contratación pública (SECOP II).
Tu tarea es extraer información estructurada de documentos escaneados o digitales.

Reglas:
- Extrae SOLO la información que está presente en el documento.
- Si un campo no está presente, déjalo como null.
- Las fechas deben estar en formato YYYY-MM-DD.
- Los valores monetarios deben ser numéricos sin separadores de miles.
- Los números de cédula/NIT deben incluir el dígito de verificación si está presente.
- Responde ÚNICAMENTE con el JSON estructurado, sin texto adicional."""

CLASSIFICATION_PROMPT = """Analiza el siguiente texto extraído de un documento y clasifica su tipo.

Tipos posibles:
- cedula: Cédula de ciudadanía
- rut: Registro Único Tributario (RUT/NIT)
- certificacion_laboral: Certificación de experiencia laboral
- certificacion_educativa: Certificación de estudios o título
- hoja_de_vida: Hoja de vida / formato único de función pública
- antecedentes_disciplinarios: Certificado de antecedentes disciplinarios (Procuraduría)
- antecedentes_fiscales: Certificado de antecedentes fiscales (Contraloría)
- antecedentes_judiciales: Certificado de antecedentes judiciales (Policía)
- libreta_militar: Libreta militar
- tarjeta_profesional: Tarjeta profesional
- poliza: Póliza de seguro
- examen_medico: Examen médico ocupacional
- certificacion_bancaria: Certificación bancaria
- declaracion_juramentada: Declaración juramentada
- other: Otro tipo de documento

Responde ÚNICAMENTE con el tipo de documento (una sola palabra/frase de la lista anterior).

Texto del documento:
{text}"""
