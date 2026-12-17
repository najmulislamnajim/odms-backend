from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, Index, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base
from app.db.mixins import TimestampMixin

class RplSalesInfoSap(Base, TimestampMixin):
    __tablename__ = "rpl_sales_info_sap"
    __table_args__ = (
        UniqueConstraint("billing_doc_no", "billing_date", "material_id", "batch", name="uq_sales_info_billing_doc_date_material_batch"),
    )
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    gate_pass_no: Mapped[str] = mapped_column(String(10))
    billing_doc_no: Mapped[str] = mapped_column(String(10))
    billing_date: Mapped[date] = mapped_column(Date)
    customer_id: Mapped[str] = mapped_column(String(10))
    material_id: Mapped[str] = mapped_column(String(10))
    batch: Mapped[str] = mapped_column(String(10))
    quantity: Mapped[int] = mapped_column(Integer)
    tp: Mapped[Decimal] = mapped_column(Numeric(18,2))
    vat: Mapped[Decimal] = mapped_column(Numeric(18,2))
    net_val: Mapped[Decimal] = mapped_column(Numeric(18,2))
    # As received from SAP; validated and defaulted at transform, not here
    dis_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)  # percent
    dis_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    billing_type: Mapped[str] = mapped_column(String(4))
    plant: Mapped[str] = mapped_column(String(4))
    sales_org: Mapped[str] = mapped_column(String(4))
    sales_type: Mapped[str] = mapped_column(String(2))
    team: Mapped[str] = mapped_column(String(4))
    company_code: Mapped[str] = mapped_column(String(4))
    assignment: Mapped[str] = mapped_column(String(10))
    territory_code: Mapped[str] = mapped_column(String(5))
    reference: Mapped[str] = mapped_column(String(16))
    order_type: Mapped[str] = mapped_column(String(5), nullable=True)
    item_category: Mapped[str] = mapped_column(String(4))
    cancel: Mapped[str] = mapped_column(String(1), nullable=True)
    mio_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    mio_mobile_no: Mapped[str | None] = mapped_column(String(15), nullable=True)
    
    
class RdlDeliveryInfoSap(Base, TimestampMixin):
    __tablename__ = "rdl_delivery_info_sap"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    billing_doc_no: Mapped[str] = mapped_column(String(10), unique=True)
    billing_date: Mapped[date] = mapped_column(Date, index=True)
    delv_no: Mapped[str] = mapped_column(String(10))
    vehicle_no: Mapped[str] = mapped_column(String(25))
    da_code: Mapped[str] = mapped_column(String(10))
    da_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    route: Mapped[str] = mapped_column(String(6))
    
class RdlSyncLog(Base, TimestampMixin):
    __tablename__ = "rdl_sync_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sync_type: Mapped[str] = mapped_column(String(30))       # 'sales' / 'customer' / ...
    status: Mapped[str] = mapped_column(String(10))          # 'failed'
    sync_date: Mapped[str | None] = mapped_column(String(10), index=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True) # future
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    
class RdlCustomerSyncReject(Base, TimestampMixin):
    __tablename__ = "rdl_customer_sync_reject"
    __table_args__ = (
        Index("ix_customer_reject_resolved", "resolved"),
        UniqueConstraint("customer_id", "sync_date", name="uq_customer_sync_reject_customer_id_sync_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[str] = mapped_column(String(10))
    route_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    shop_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reason: Mapped[str] = mapped_column(String(50))          # 'route_missing'
    sync_date: Mapped[str | None] = mapped_column(String(10), index=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)  # True once an admin adds the missing route
    
    
class RdlTransformSkip(Base, TimestampMixin):
    __tablename__ = "rdl_transform_skip"
    __table_args__ = (
        Index("ix_transform_skip_resolved", "resolved"),
        Index("ix_transform_skip_sync_date", "sync_date"),
        UniqueConstraint("billing_doc_no", "sync_date", name="uq_transform_skip_invoice_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    billing_doc_no: Mapped[str] = mapped_column(String(10))
    customer_id: Mapped[str | None] = mapped_column(String(10), nullable=True)
    da_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    reason: Mapped[str] = mapped_column(String(30)) 
    sync_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)