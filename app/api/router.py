from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import contractors, documents, extractions, health, tags

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(contractors.router)
api_router.include_router(documents.router)
api_router.include_router(extractions.router)
api_router.include_router(tags.router)
