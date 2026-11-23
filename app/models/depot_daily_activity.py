from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base
from app.db.mixins import TimestampMixin
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.depot import RdlDepotList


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