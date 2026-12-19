# FastAPI Imports
from fastapi import APIRouter, Depends, Query

# SQLAlchemy Imports
from sqlalchemy.ext.asyncio import AsyncSession

# App Imports
from app.core.response import APIResponse
from app.db.session import get_db
from app.modules.auth.dependencies import get_current_da
from app.modules.customer import service as customer_service
from app.modules.customer.schemas import DaCustomerSearchResult
from app.modules.users.models import RdlUserList

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("/search", response_model=APIResponse[list[DaCustomerSearchResult]])
async def search_customers(
    q: str = Query(..., min_length=2, max_length=100, description="Shop name or customer ID"),
    limit: int = Query(20, ge=1, le=50),
    current_da: RdlUserList = Depends(get_current_da),
    db: AsyncSession = Depends(get_db),
):
    """Search customers of the DA's depot, with flags for the app's action buttons."""
    customers = await customer_service.search_customers_for_da(
        db, current_da.da_code, current_da.depot_code, q, limit
    )
    return APIResponse(message=f"{len(customers)} customer(s) found", data=customers)