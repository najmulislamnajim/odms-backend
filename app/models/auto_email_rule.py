from datetime import date, time
from decimal import Decimal

from sqlalchemy import (
    Boolean, CheckConstraint, Date, ForeignKey, Integer, Numeric, String, Text, Time,
    UniqueConstraint, true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base
from app.db.mixins import TimestampMixin
from app.db.types import str_enum
from app.models.enums import RULE_THRESHOLD_CHECK, RuleBasedOn, RuleMetric, RunStatus

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.email import RdlEmailContact, RdlEmailTemplate


class RdlAutoEmailRule(Base, TimestampMixin):
    """Daily check that emails each depot whose metric crosses the threshold."""

    __tablename__ = "rdl_auto_email_rule"
    __table_args__ = (
        CheckConstraint(RULE_THRESHOLD_CHECK, name="ck_auto_email_rule_threshold"),
        CheckConstraint(
            "end_time IS NULL OR end_time > check_time", name="ck_auto_email_rule_time_window"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    metric: Mapped[RuleMetric] = mapped_column(str_enum(RuleMetric, "ck_auto_email_rule_metric"))
    # Percent for dcp/ccp, minutes for inactive
    threshold: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    check_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    based_on: Mapped[RuleBasedOn] = mapped_column(
        str_enum(RuleBasedOn, "ck_auto_email_rule_based_on"),
        server_default=RuleBasedOn.TODAY.value,
    )
    template_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rdl_email_template.id", ondelete="RESTRICT")
    )
    active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rdl_panel_user.id", ondelete="SET NULL"), nullable=True
    )

    template: Mapped["RdlEmailTemplate"] = relationship()
    # The recipient is the depot's own email; these are the CC contacts
    cc_contacts: Mapped[list["RdlEmailContact"]] = relationship(secondary="rdl_auto_email_rule_cc")
    runs: Mapped[list["RdlAutoEmailRuleRun"]] = relationship(back_populates="rule")


class RdlAutoEmailRuleCc(Base, TimestampMixin):
    __tablename__ = "rdl_auto_email_rule_cc"

    rule_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rdl_auto_email_rule.id", ondelete="CASCADE"), primary_key=True
    )
    contact_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rdl_email_contact.id", ondelete="CASCADE"),
        primary_key=True, index=True,
    )


class RdlAutoEmailRuleRun(Base, TimestampMixin):
    """One row per rule per day; replaces the old last_run_* columns. created_at is the run time."""

    __tablename__ = "rdl_auto_email_rule_run"
    __table_args__ = (
        UniqueConstraint("rule_id", "run_date", name="uq_auto_email_rule_run_rule_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rule_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rdl_auto_email_rule.id", ondelete="CASCADE")
    )
    run_date: Mapped[date] = mapped_column(Date)
    status: Mapped[RunStatus] = mapped_column(str_enum(RunStatus, "ck_auto_email_rule_run_status"))
    sent_count: Mapped[int] = mapped_column(Integer, server_default="0")
    failed_count: Mapped[int] = mapped_column(Integer, server_default="0")
    # Depots with no email address, or already over the threshold
    skipped_count: Mapped[int] = mapped_column(Integer, server_default="0")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    rule: Mapped["RdlAutoEmailRule"] = relationship(back_populates="runs")