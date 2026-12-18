from fastapi import APIRouter

from app.api.v1 import content, health, me, registry

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(me.router)
api_router.include_router(registry.router)
api_router.include_router(content.router)
