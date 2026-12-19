"""DB queries for customers. Never commits: services own the transaction."""
from collections.abc import Sequence 
from datetime import date 

from sqlalchemy import ColumnElement, RowMapping, exists, or_, select 
from sqlalchemy.ext.asyncio import AsyncSession 

from app.modules.customer.models import RdlCustomerLocation, RplCustomerList 
from app.modules.delivery.models import RdlDeliveryCollection
from app.modules.depot.models import RdlRouteList


def _search_condition(term: str) -> ColumnElement[bool]:
    """Match by shop name (contains, any case) or exact customer id.

    Shared by every customer search (DA app now, panel later).
    """
    return or_(
        RplCustomerList.shop_name.icontains(term, autoescape=True),
        RplCustomerList.customer_id == term,
    )

async def search_customers_for_da(
    db: AsyncSession,
    da_code: str, 
    depot_code: str,
    term: str, 
    today: date, 
    limit: int,
) -> Sequence[RowMapping]:
    """Active customers of the DA's depot matching the term, with action flags."""
    invoice = RdlDeliveryCollection
    customer = RplCustomerList

    # Each flag is a correlated EXISTS: checked per customer row, 
    # and the database stops at the first matching invoice.
    is_delivery_pending = exists().where(
        invoice.customer_id == customer.customer_id,
        invoice.da_code == da_code,
        invoice.billing_date == today,
        invoice.delivery_status.is_(False),
    ).label("is_delivery_pending")
    is_collection_pending = exists().where(
        invoice.customer_id == customer.customer_id,
        invoice.da_code == da_code,
        invoice.billing_date == today,
        invoice.delivery_status.is_(True),
        invoice.cash_collection_status.is_(False),
        invoice.due_value > 0,
    ).label("is_collection_pending")
    # Older unpaid invoices of this customer, whichever DA delivered them 
    has_due = exists().where(
        invoice.customer_id == customer.customer_id,
        invoice.billing_date < today,
        invoice.delivery_status.is_(True),
        invoice.cash_collection_status.is_(False),
        invoice.due_value > 0, 
    ).label("has_due")
    has_location = exists().where(
        RdlCustomerLocation.customer_id == customer.customer_id
    ).label("has_location")

    stmt = (
        select(
            customer.customer_id,
            customer.shop_name,
            customer.customer_name,
            customer.street.label("address"),
            customer.mobile_no, 
            customer.route_code,
            is_delivery_pending,
            is_collection_pending,
            has_due.label("has_due"),
            has_location.label("has_location"),
        )
        .join(RdlRouteList, RdlRouteList.route_code == customer.route_code)
        .where(
            RdlRouteList.depot_code == depot_code,
            customer.active.is_(True),
            _search_condition(term),
        )
        .order_by(
            is_delivery_pending.desc(),
            is_collection_pending.desc(),
            has_due.desc(),
            customer.shop_name
        )
        .limit(limit)
    )
    return (await db.execute(stmt)).mappings().all()
