from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index,
    Integer, Numeric, String, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.modules.customer.models import RplCustomerList
    from app.modules.material.models import RplMaterialList
    from app.modules.users.models import RdlUserList

class RdlDeliveryCollection(Base, TimestampMixin):
    __tablename__ = "rdl_delivery_collection"
    __table_args__ = (
        Index("ix_delivery_da_date", "da_code", "billing_date"),
        Index("ix_delivery_customer_date", "customer_id", "billing_date"),
    )
    
    billing_doc_no: Mapped[str] = mapped_column(String(10), primary_key=True)
    gate_pass_no: Mapped[str] = mapped_column(String(10))
    billing_date: Mapped[date] = mapped_column(Date)
    customer_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("rpl_customer_list.customer_id", ondelete="RESTRICT")
    )
    da_code: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("rdl_user_list.da_code", ondelete="RESTRICT")
    )
    billing_type: Mapped[str] = mapped_column(String(4))
    plant: Mapped[str] = mapped_column(String(4))
    sales_type: Mapped[str] = mapped_column(String(2))
    sales_org: Mapped[str] = mapped_column(String(4))
    delv_no: Mapped[str] = mapped_column(String(10))
    vehicle_no: Mapped[str] = mapped_column(String(25))
    billing_method: Mapped[str | None] = mapped_column(String(10), nullable=True)
    company_code: Mapped[str] = mapped_column(String(10))
    assignment: Mapped[str] = mapped_column(String(10))
    reference: Mapped[str] = mapped_column(String(20))
    item_category: Mapped[str] = mapped_column(String(10))
    delivery_status:Mapped[bool] = mapped_column(Boolean, default=False)
    delivery_datetime: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cash_collection_status:Mapped[bool] = mapped_column(Boolean, default=False)
    cash_collection_datetime: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivery_latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    delivery_longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    cash_collection_latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    cash_collection_longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    invoice_value: Mapped[Decimal] = mapped_column(Numeric(18,2))
    # Sum of line dis_amount
    total_discount_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), server_default="0")
    cash_collection_value: Mapped[Decimal | None] = mapped_column(Numeric(18,2), nullable=True)
    round_down: Mapped[Decimal | None] = mapped_column(Numeric(6,2), nullable=True)
    return_status:Mapped[bool] = mapped_column(Boolean, default=False)
    return_value: Mapped[Decimal | None] = mapped_column(Numeric(18,2), nullable=True)
    due_status:Mapped[bool] = mapped_column(Boolean, default=False)
    due_value: Mapped[Decimal | None] = mapped_column(Numeric(18,2), nullable=True)
    return_type: Mapped[str | None] = mapped_column(String(10), nullable=True)
    return_reason_code: Mapped[str | None] = mapped_column(
        String(10),
        ForeignKey("rdl_return_reason.reason_code", ondelete="RESTRICT"),
        nullable=True,
    )
    customer: Mapped["RplCustomerList"] = relationship(back_populates="invoices")
    user: Mapped["RdlUserList"] = relationship(back_populates="invoices")
    items: Mapped[list["RdlDeliveryReturnItem"]] = relationship(back_populates="invoice")
    overdue: Mapped["RdlOverdue"] = relationship(back_populates="invoice")
    cash_collection: Mapped[list["RdlPaymentHistory"]] = relationship(back_populates="invoice")
    return_reason: Mapped["RdlReturnReason | None"] = relationship(back_populates="invoices")
  
  
class RdlReturnReason(Base, TimestampMixin):
    __tablename__ = "rdl_return_reason"

    reason_code: Mapped[str] = mapped_column(String(10), primary_key=True)
    reason_name: Mapped[str] = mapped_column(String(100))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    invoices: Mapped[list["RdlDeliveryCollection"]] = relationship(back_populates="return_reason")

class RdlDeliveryReturnItem(Base, TimestampMixin):
    __tablename__ = "rdl_delivery_return_item"
    __table_args__ = (
        UniqueConstraint("billing_doc_no", "material_id", "batch", name="uq_delivery_collection_billing_doc_material_batch"),
        CheckConstraint("dis_rate BETWEEN 0 AND 100", name="ck_delivery_return_item_dis_rate"),
        CheckConstraint("dis_amount >= 0", name="ck_delivery_return_item_dis_amount"),
    )
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    billing_doc_no: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("rdl_delivery_collection.billing_doc_no", ondelete="RESTRICT"),
        index=True
    )
    material_id: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("rpl_material_list.material_id", ondelete="RESTRICT")
    )
    batch: Mapped[str] = mapped_column(String(10))
    # Snapshot of the material name, producer company, team, quantity, tp, vat
    # denormalized for better performance in simple reports.
    material_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    producer_company: Mapped[str | None] = mapped_column(String(10), nullable=True)
    team: Mapped[str | None] = mapped_column(String(4), nullable=True)
    tp: Mapped[Decimal] = mapped_column(Numeric(18,2))
    vat: Mapped[Decimal] = mapped_column(Numeric(18,2))
    quantity: Mapped[int] = mapped_column(Integer)
    net_val: Mapped[Decimal] = mapped_column(Numeric(18,2))
    dis_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), server_default="0")  # percent
    # Whether this is per line or per unit is not confirmed yet
    dis_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), server_default="0")
    delivery_quantity: Mapped[int] = mapped_column(Integer)
    return_quantity: Mapped[int] = mapped_column(Integer)
    delivery_net_val: Mapped[Decimal] = mapped_column(Numeric(18,2))
    return_net_val: Mapped[Decimal] = mapped_column(Numeric(18,2))
    invoice: Mapped["RdlDeliveryCollection"] = relationship(back_populates="items")
    material: Mapped["RplMaterialList"] = relationship(back_populates="invoice_material")
    

class RdlPaymentHistory(Base, TimestampMixin):
    __tablename__ = "rdl_payment_history"
    __table_args__ = (
        Index("ix_payment_da_date", "da_code", "payment_date"),
        Index("ix_payment_customer_date", "customer_id", "payment_date"),
    )
    
    id:Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    billing_doc_no:Mapped[str] = mapped_column(
        String(10),
        ForeignKey("rdl_delivery_collection.billing_doc_no", ondelete="RESTRICT")
    )
    da_code:Mapped[str] = mapped_column(
        String(10),
        ForeignKey("rdl_user_list.da_code", ondelete="RESTRICT")
    )
    customer_id:Mapped[str] = mapped_column(
        String(10),
        ForeignKey("rpl_customer_list.customer_id", ondelete="RESTRICT")
    )
    amount:Mapped[Decimal] = mapped_column(Numeric(18,2))
    payment_type:Mapped[str] = mapped_column(String(10)) # regular, overdue
    payment_date:Mapped[date] = mapped_column(Date)
    
    invoice: Mapped["RdlDeliveryCollection"] = relationship(back_populates="cash_collection")
    user: Mapped["RdlUserList"] = relationship(back_populates="cash_collections")
    customer: Mapped["RplCustomerList"] = relationship(back_populates="payments")
    

class RdlOverdue(Base, TimestampMixin):
    __tablename__ = "rdl_overdue"
    __table_args__ = (
        Index("ix_overdue_customer_date", "customer_id", "billing_date"),
    )
    
    id:Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    billing_doc_no:Mapped[str] = mapped_column(
        String(10),
        ForeignKey("rdl_delivery_collection.billing_doc_no", ondelete="RESTRICT")
    )
    billing_date:Mapped[date] = mapped_column(Date)
    customer_id:Mapped[str] = mapped_column(
        String(10),
        ForeignKey("rpl_customer_list.customer_id", ondelete="RESTRICT")
    )
    due_amount:Mapped[Decimal] = mapped_column(Numeric(18,2))
    
    invoice: Mapped["RdlDeliveryCollection"] = relationship(back_populates="overdue")
    customer: Mapped["RplCustomerList"] = relationship(back_populates="overdue")
    