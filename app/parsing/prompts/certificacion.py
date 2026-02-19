from __future__ import annotations

PROMPT = """Extrae la siguiente información de esta certificación laboral:

- entity_name: Nombre de la entidad que expide la certificación
- entity_nit: NIT de la entidad
- entity_type: Tipo de entidad (pública, privada, mixta)
- position_title: Cargo o rol desempeñado
- contract_object: Objeto del contrato
- contract_number: Número del contrato
- contract_value: Valor del contrato (número sin separadores)
- currency: Moneda (COP por defecto)
- start_date: Fecha de inicio (formato YYYY-MM-DD)
- end_date: Fecha de terminación (formato YYYY-MM-DD)
- duration_months: Duración en meses
- keywords: Palabras clave del objeto contractual (lista)
- issuer_name: Nombre de quien firma/expide la certificación
- issue_date: Fecha de expedición de la certificación (formato YYYY-MM-DD)

Si el contrato es de prestación de servicios, el cargo puede ser el objeto del contrato.
Calcula duration_months si se tienen las fechas de inicio y fin pero no la duración explícita.

Texto del documento:
{text}"""
