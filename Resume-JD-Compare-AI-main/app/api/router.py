from fastapi import APIRouter

from app.api.analyze import router as analyze_router
from app.api.applications import router as applications_router
from app.api.data import router as data_router
from app.api.email import router as email_router
from app.api.health import router as health_router
from app.api.profile import router as profile_router
from app.api.scam import router as scam_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
api_router.include_router(analyze_router)
api_router.include_router(email_router)
api_router.include_router(scam_router)
api_router.include_router(profile_router)
api_router.include_router(applications_router)
api_router.include_router(data_router)
