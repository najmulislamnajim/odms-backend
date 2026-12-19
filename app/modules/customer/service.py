"""Customer use cases. Services call repositories; the own any commit."""
from datetime import date 

from sqlalchemy.ext.asyncio import AsyncSession 

from app.core.exceptions import BadRequestError 
from app.modules.customer import repository as customer_repo
from app.modules.customer.schemas import DaCustomerSearchResult 

MIN_SEARCH_LENGTH = 2 

async def search_customers_for_da(
    db: AsyncSession,
    da_code: str, depot_code: str, term: str, limit: int,
    today: date | None = None,
) -> list[DaCustomerSearchResult]:
    """Search the DA's depot customers by shop name or id, with today's action flags."""
    term = term.strip()
    if len(term) < MIN_SEARCH_LENGTH:
        raise BadRequestError(
            f"Search term must be at least {MIN_SEARCH_LENGTH} characters."
        )

    rows = await customer_repo.search_customers_for_da(
        db, 
        da_code=da_code, depot_code=depot_code,term=term, 
        today=today or date.today(), limit=limit
    )
    return [DaCustomerSearchResult(**row) for row in rows]
