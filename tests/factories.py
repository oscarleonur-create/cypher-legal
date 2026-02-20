from __future__ import annotations

"""Test data factories for creating test objects."""


def make_contractor_data(**overrides) -> dict:
    data = {
        "cedula_number": "1234567890",
        "first_name": "Juan",
        "last_name": "Perez",
        "email": "juan.perez@example.com",
        "phone": "+573001234567",
        "city": "Bogota",
        "department": "Cundinamarca",
        "address": "Calle 100 #15-20",
        "profession": "Ingeniero Civil",
    }
    data.update(overrides)
    return data


def make_work_experience_data(**overrides) -> dict:
    data = {
        "entity_name": "Alcaldia de Bogota",
        "entity_nit": "899999061-9",
        "entity_type": "publica",
        "position_title": "Ingeniero Residente",
        "contract_object": "Supervision tecnica de obra civil",
        "contract_number": "CTO-2024-001",
        "contract_value": "50000000.00",
        "currency": "COP",
        "start_date": "2024-01-15",
        "end_date": "2024-06-15",
        "duration_months": 5,
    }
    data.update(overrides)
    return data


def make_declaration_data(**overrides) -> dict:
    data = {
        "declaration_type": "inhabilidades",
        "name": "Declaracion de inhabilidades e incompatibilidades",
        "description": "Declaracion juramentada de inexistencia de inhabilidades",
    }
    data.update(overrides)
    return data


def make_contract_data(contractor_id: str, **overrides) -> dict:
    data = {
        "contractor_id": contractor_id,
        "objeto": "Prestacion de servicios profesionales de ingenieria civil",
        "descripcion_necesidad": (
            "La entidad requiere contratar un ingeniero civil para la supervision "
            "tecnica de obras de infraestructura vial en el municipio."
        ),
        "valor_total": "50000000.00",
        "plazo_meses": 6,
        "year": 2026,
        "obligaciones": [
            "Supervisar obras civiles",
            "Elaborar informes tecnicos mensuales",
            "Verificar cumplimiento de especificaciones",
        ],
        "perfil_requerido": "Ingeniero civil con experiencia minima de 3 anos",
        "valor_mensual": "8333333.33",
        "entidad_nombre": "Alcaldia Municipal de Prueba",
        "entidad_nit": "800100200-1",
        "dependencia": "Secretaria de Infraestructura",
        "supervisor_nombre": "Carlos Rodriguez",
        "supervisor_cargo": "Secretario de Infraestructura",
    }
    data.update(overrides)
    return data
