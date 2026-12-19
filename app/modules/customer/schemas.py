from pydantic import BaseModel

class DaCustomerSearchResult(BaseModel):
    """A customer found by search, with flags the app uses to show action buttons."""
    customer_id: str 
    shop_name: str 
    customer_name: str | None 
    address: str | None
    mobile_no: str | None 
    route_code: str 
    # This DA has today's invoices not delivered yet
    is_delivery_pending: bool 
    # This DA has today's invoices delivered but not collected 
    is_collection_pending: bool 
    # Customer has older invoices still unpaid (any DA)
    has_due: bool 
    # Customer location is saved 
    has_location: bool