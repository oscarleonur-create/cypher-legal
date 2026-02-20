from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.v1 import contractors, contracts, documents, extractions, health, tags
from app.dependencies import require_api_key

api_router = APIRouter(prefix="/api/v1")

# Public
api_router.include_router(health.router)

# Protected — require API key
_auth = [Depends(require_api_key)]
api_router.include_router(contractors.router, dependencies=_auth)
api_router.include_router(documents.router, dependencies=_auth)
api_router.include_router(extractions.router, dependencies=_auth)
api_router.include_router(tags.router, dependencies=_auth)
api_router.include_router(contracts.router, dependencies=_auth)
