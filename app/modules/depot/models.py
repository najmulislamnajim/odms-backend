import enum
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, Enum, ForeignKey, Index,
    Integer, Numeric, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.modules.panel.models import RdlPanelUser
    from app.modules.customer.models import RplCustomerList, RplCustomerRouteHistory
    from app.modules.users.models import RdlUserHistory, RdlUserList
    
    
class RdlDepotList(Base, TimestampMixin):
    __tablename__ = "rdl_depot_list"

    depot_code: Mapped[str] = mapped_column(String(10), primary_key=True)
    depot_name: Mapped[str] = mapped_column(String(100))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    mobile_no: Mapped[str | None] = mapped_column(String(20), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    image_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    users: Mapped[list["RdlUserList"]] = relationship(back_populates="depot")
    user_depot_history: Mapped[list["RdlUserHistory"]] = relationship(back_populates="depot")
    routes: Mapped[list["RdlRouteList"]] = relationship(back_populates="depot")
    route_depot_history: Mapped[list["RdlRouteHistory"]] = relationship(back_populates="depot")
    

class RdlRouteList(Base, TimestampMixin):
    __tablename__ = "rdl_route_list"

    route_code: Mapped[str] = mapped_column(String(10), primary_key=True)
    route_name: Mapped[str] = mapped_column(String(100))
    depot_code: Mapped[str] = mapped_column(
        String(10), 
        ForeignKey("rdl_depot_list.depot_code", ondelete="RESTRICT")
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    depot: Mapped["RdlDepotList"] = relationship(back_populates="routes")
    depot_history: Mapped[list["RdlRouteHistory"]] = relationship(back_populates="route")
    customers: Mapped[list["RplCustomerList"]] = relationship(back_populates="route")
    customers_route_history: Mapped[list["RplCustomerRouteHistory"]] = relationship(back_populates="routes")

class RdlRouteHistory(Base, TimestampMixin):
    __tablename__ = "rdl_route_depot_history"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    route_code: Mapped[str] = mapped_column(String(10), ForeignKey("rdl_route_list.route_code", ondelete="RESTRICT"))
    depot_code: Mapped[str] = mapped_column(String(10), ForeignKey("rdl_depot_list.depot_code", ondelete="RESTRICT"))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    
    route: Mapped["RdlRouteList"] = relationship(back_populates="depot_history")
    depot: Mapped["RdlDepotList"] = relationship(back_populates="route_depot_history")
    
class DayCloseVerdict(str, enum.Enum):
    ONTIME = "ontime"
    LATE = "late"
    
class RdlDepotDayClose(Base, TimestampMixin):
    """A depot user's end-of-day close; created_at is the close time."""
    __tablename__ = "rdl_depot_day_close"
    __table_args__ = (
        UniqueConstraint("depot_code", "close_date", name="uq_depot_day_close_depot_date"),
    )
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    depot_code: Mapped[str] = mapped_column(
        String(10), ForeignKey("rdl_depot_list.depot_code", ondelete="RESTRICT")
    )
    close_date: Mapped[date] = mapped_column(Date)
    closed_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("rdl_panel_user.id", ondelete="RESTRICT")
    )
    # Set by the depot user or computed from a cutoff time (rule not decided yet).
    # Stored as VARCHAR + CHECK, not a native Postgres enum
    verdict: Mapped[DayCloseVerdict] = mapped_column(
        Enum(
            DayCloseVerdict,
            native_enum=False,
            create_constraint=True,
            length=10,
            values_callable=lambda e: [m.value for m in e],
            name="ck_depot_day_close_verdict",
        )
    )
    note: Mapped[str] = mapped_column(Text)
    notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    depot: Mapped["RdlDepotList"] = relationship()
    closer: Mapped["RdlPanelUser"] = relationship()
    
    
class RdlDepotDailyActivity(Base, TimestampMixin):
    """One row per depot per day of panel use; created_at is the first time it was seen."""

    __tablename__ = "rdl_depot_daily_activity"
    __table_args__ = (
        UniqueConstraint("depot_code", "activity_date", name="uq_depot_daily_activity_depot_date"),
        Index("ix_depot_daily_activity_date", "activity_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    depot_code: Mapped[str] = mapped_column(
        String(10), ForeignKey("rdl_depot_list.depot_code", ondelete="CASCADE")
    )
    activity_date: Mapped[date] = mapped_column(Date)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Incremented in SQL (active_seconds = active_seconds + n) to avoid lost updates
    active_seconds: Mapped[int] = mapped_column(Integer, server_default="0")
    page_views: Mapped[int] = mapped_column(Integer, server_default="0")

    depot: Mapped["RdlDepotList"] = relationship()
    
class RdlPerformanceReportDaily(Base, TimestampMixin):
    """Per-DA daily summary rebuilt by the report job. Report layer, so names are copied."""

    __tablename__ = "rdl_performance_report_daily"
    __table_args__ = (
        UniqueConstraint("report_date", "da_code", name="uq_performance_report_daily_date_da"),
        Index("ix_performance_report_daily_date_depot", "report_date", "depot_code"),
        CheckConstraint(
            "delivered_invoices <= total_invoices AND collected_invoices <= total_invoices",
            name="ck_performance_report_daily_counts",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_date: Mapped[date] = mapped_column(Date)
    da_code: Mapped[str] = mapped_column(
        String(10), ForeignKey("rdl_user_list.da_code", ondelete="RESTRICT")
    )
    da_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Snapshot of the DA's depot on report_date, so a later transfer doesn't rewrite history
    depot_code: Mapped[str] = mapped_column(String(10))
    depot_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Display only (e.g. Mirpur-4356, Mohakhali-4678); route reports don't read this table
    routes: Mapped[str | None] = mapped_column(Text, nullable=True)

    total_invoices: Mapped[int] = mapped_column(Integer, server_default="0")
    delivered_invoices: Mapped[int] = mapped_column(Integer, server_default="0")
    collected_invoices: Mapped[int] = mapped_column(Integer, server_default="0")

    total_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), server_default="0")
    delivered_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), server_default="0")
    collection_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), server_default="0")
    return_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), server_default="0")
    due_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), server_default="0")