"""Entity-specific format template resolver.

Maps entity names to slug directories and looks up DOCX format templates
in formats/{slug}/{doc_type}.docx.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from app.config import settings

logger = logging.getLogger(__name__)

# Known entity → slug mappings
ENTITY_SLUG_MAP: dict[str, str] = {
    "municipio de floridablanca": "floridablanca",
    "alcaldía municipal de floridablanca": "floridablanca",
    "alcaldia municipal de floridablanca": "floridablanca",
    "area metropolitana de bucaramanga": "floridablanca",
    "área metropolitana de bucaramanga": "floridablanca",
}


def _normalize(name: str) -> str:
    """Lowercase, strip accents (simple), collapse whitespace."""
    s = name.lower().strip()
    s = s.replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o").replace("ú", "u")
    s = re.sub(r"\s+", " ", s)
    return s


def resolve_entity_slug(entidad_nombre: str | None) -> str | None:
    """Map an entity name to its format slug, or None if unknown."""
    if not entidad_nombre:
        return None
    normalized = _normalize(entidad_nombre)
    return ENTITY_SLUG_MAP.get(normalized)


def get_format_template_path(entity_slug: str, doc_type: str) -> Path | None:
    """Return the path to the entity's format template for a doc type, or None."""
    path = settings.FORMATS_DIR / entity_slug / f"{doc_type}.docx"
    if path.exists():
        return path
    return None
