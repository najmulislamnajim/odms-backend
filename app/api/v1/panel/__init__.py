from fastapi import APIRouter, Depends

from app.modules.auth.dependencies import get_current_panel_user
from app.modules.auth.panel_router import router as panel_auth_router

# Everything outside /auth needs a logged-in panel user. 
# Panel routers go into `protected`; endpoints still add require_permission(...) for their action.
protected = APIRouter(dependencies=[Depends(get_current_panel_user)])

# Every endpoint used by the web panel (admins, hubs, depots) lives under /panel
router = APIRouter(prefix="/panel")
router.include_router(panel_auth_router)
router.include_router(protected)