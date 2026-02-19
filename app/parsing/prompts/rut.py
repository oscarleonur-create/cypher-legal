from __future__ import annotations

PROMPT = """Extrae la siguiente información de este Registro Único Tributario (RUT):

- full_name: Nombre o razón social completa
- nit: Número de NIT con dígito de verificación
- economic_activity_codes: Lista de códigos CIIU de actividad económica
- tax_regime: Régimen tributario (Simplificado, Común, etc.)
- address: Dirección
- city: Ciudad
- department: Departamento

Texto del documento:
{text}"""
