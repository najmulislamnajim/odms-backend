from fastapi import APIRouter, Depends

from app.modules.auth.dependencies import get_current_da
from app.modules.auth.router import router as auth_router
from app.modules.delivery.routers.assignment import router as assignment_router
from app.modules.delivery.routers.collection import router as collection_router
from app.modules.delivery.routers.delivery import router as delivery_router
from app.modules.customer.router import router as customer_router 

# Everything outside /auth needs a logged-in DA.
# A router added to `protected` is guarded automatically, even if an endpoint forgets to ask for current_da.
protected = APIRouter(dependencies=[Depends(get_current_da)])
protected.include_router(assignment_router)
protected.include_router(delivery_router)
protected.include_router(collection_router)
protected.include_router(customer_router)

# Every endpoint used by the DA mobile app lives under /app
router = APIRouter(prefix="/app")
router.include_router(auth_router)
router.include_router(protected)