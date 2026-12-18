from fastapi import APIRouter 

from app.modules.auth.panel_router import router as panel_auth_router

# Every endpoint used by the web panel (admins, hubs, depots) lives under /panel
router = APIRouter(prefix="/panel")
router.include_router(panel_auth_router)