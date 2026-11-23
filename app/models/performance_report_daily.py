from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, Numeric, String, UniqueConstraint, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base_class import Base
from app.db.mixins import TimestampMixin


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