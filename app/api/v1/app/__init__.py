from fastapi import APIRouter

from app.api.v1.app import assignments, collections, deliveries
from app.modules.auth.router import router as auth_router

# Every endpoint used by the DA mobile app lives under /app
router = APIRouter(prefix="/app")
router.include_router(auth_router)
router.include_router(assignments.router)
router.include_router(deliveries.router)
router.include_router(collections.router)