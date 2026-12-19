from fastapi import APIRouter

from app.api.v1.app import router as app_router
from app.api.v1.panel import router as panel_router

# Version 1 of the API: /app for the DA mobile app, /panel for the web panel.
router = APIRouter(prefix="/api/v1")
router.include_router(app_router)
router.include_router(panel_router)