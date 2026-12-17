import enum
from datetime import datetime

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, Enum, ForeignKey, Index, Integer, String, text, true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base
from app.db.mixins import TimestampMixin
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.modules.depot.models import RdlDepotList


class NoticeSource(str, enum.Enum):
    MANUAL = "manual"
    AUTO = "auto"


class RdlDepotNotice(Base, TimestampMixin):
    """A banner shown in the depot panel between start_at and end_at."""

    __tablename__ = "rdl_depot_notice"
    __table_args__ = (
        CheckConstraint("end_at > start_at", name="ck_depot_notice_window"),
        # Auto notices always point at their rule; manual ones never do
        CheckConstraint(
            "(source = 'auto') = (rule_id IS NOT NULL)", name="ck_depot_notice_source_rule"
        ),
        # Only active notices are ever looked up by time, so index just those
        Index(
            "ix_depot_notice_active_window", "start_at", "end_at",
            postgresql_where=text("active"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    message: Mapped[str] = mapped_column(String(1000))
    # True: every depot. False: only depots in rdl_depot_notice_target
    target_all: Mapped[bool] = mapped_column(Boolean, server_default=true())
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    dismissible: Mapped[bool] = mapped_column(Boolean, server_default=true())
    active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    source: Mapped[NoticeSource] = mapped_column(
        Enum(
            NoticeSource,
            native_enum=False,
            create_constraint=True,
            length=10,
            values_callable=lambda e: [m.value for m in e],
            name="ck_depot_notice_source_values",
        ),
        server_default=NoticeSource.MANUAL.value,
    )
    # RESTRICT, not SET NULL: SET NULL would break ck_depot_notice_source_rule
    rule_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rdl_auto_notice_rule.id", ondelete="RESTRICT"), nullable=True
    )
    # Null for auto notices
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rdl_panel_user.id", ondelete="SET NULL"), nullable=True
    )

    depots: Mapped[list["RdlDepotList"]] = relationship(secondary="rdl_depot_notice_target")


class RdlDepotNoticeTarget(Base, TimestampMixin):
    """Depots a notice is shown to when target_all is False."""

    __tablename__ = "rdl_depot_notice_target"

    notice_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rdl_depot_notice.id", ondelete="CASCADE"), primary_key=True
    )
    depot_code: Mapped[str] = mapped_column(
        String(10), ForeignKey("rdl_depot_list.depot_code", ondelete="CASCADE"),
        primary_key=True, index=True,
    )