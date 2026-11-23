import enum 
from datetime import date, datetime 

from sqlalchemy import Date, DateTime, Enum, ForeignKey, Integer,String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship 

from app.db.base_class import Base 
from app.db.mixins import TimestampMixin
from typing import TYPE_CHECKING 

if TYPE_CHECKING:
    from app.models.depot import RdlDepotList 
    from app.models.panel_user import RdlPanelUser
    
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