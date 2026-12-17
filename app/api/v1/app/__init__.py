from fastapi import APIRouter

from app.modules.auth.router import router as auth_router
from app.modules.delivery.routers.assignment import router as assignment_router
from app.modules.delivery.routers.collection import router as collection_router
from app.modules.delivery.routers.delivery import router as delivery_router

# Every endpoint used by the DA mobile app lives under /app
router = APIRouter(prefix="/app")
router.include_router(auth_router)
router.include_router(assignment_router)
router.include_router(delivery_router)
router.include_router(collection_router)