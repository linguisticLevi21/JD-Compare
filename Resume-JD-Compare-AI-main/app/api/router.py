from fastapi import APIRouter

from app.api.analyze import router as analyze_router
from app.api.email import router as email_router
from app.api.health import router as health_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
api_router.include_router(analyze_router)
api_router.include_router(email_router)
