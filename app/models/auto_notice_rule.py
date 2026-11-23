from datetime import date, time
from decimal import Decimal

from sqlalchemy import (
    Boolean, CheckConstraint, Date, ForeignKey, Integer, Numeric, String, Text, Time,
    UniqueConstraint, true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base
from app.db.mixins import TimestampMixin
from app.models.enums import RuleBasedOn, RuleMetric, RunStatus, RULE_THRESHOLD_CHECK
from app.db.types import str_enum


class RdlAutoNoticeRule(Base, TimestampMixin):
    """Daily check that raises a depot notice when a metric crosses its threshold."""

    __tablename__ = "rdl_auto_notice_rule"
    __table_args__ = (
        CheckConstraint(RULE_THRESHOLD_CHECK, name="ck_auto_notice_rule_threshold"),
        CheckConstraint("duration_minutes > 0", name="ck_auto_notice_rule_duration"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    metric: Mapped[RuleMetric] = mapped_column(str_enum(RuleMetric, "ck_auto_notice_rule_metric"))
    # Percent for dcp/ccp, minutes for inactive
    threshold: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    check_time: Mapped[time] = mapped_column(Time)
    based_on: Mapped[RuleBasedOn] = mapped_column(
        str_enum(RuleBasedOn, "ck_auto_notice_rule_based_on"),
        server_default=RuleBasedOn.TODAY.value,
    )
    # How long the raised notice stays visible
    duration_minutes: Mapped[int] = mapped_column(Integer)
    message: Mapped[str] = mapped_column(String(500))
    dismissible: Mapped[bool] = mapped_column(Boolean, server_default=true())
    active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rdl_panel_user.id", ondelete="SET NULL"), nullable=True
    )

    runs: Mapped[list["RdlAutoNoticeRuleRun"]] = relationship(back_populates="rule")


class RdlAutoNoticeRuleRun(Base, TimestampMixin):
    """One row per rule per day; replaces the old last_run_* columns. created_at is the run time."""

    __tablename__ = "rdl_auto_notice_rule_run"
    __table_args__ = (
        UniqueConstraint("rule_id", "run_date", name="uq_auto_notice_rule_run_rule_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rdl_auto_notice_rule.id", ondelete="CASCADE")
    )
    run_date: Mapped[date] = mapped_column(Date)
    status: Mapped[RunStatus] = mapped_column(str_enum(RunStatus, "ck_auto_notice_rule_run_status"))
    notices_created: Mapped[int] = mapped_column(Integer, server_default="0")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    rule: Mapped["RdlAutoNoticeRule"] = relationship(back_populates="runs")