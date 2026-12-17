import enum
from datetime import date, time
from decimal import Decimal

from sqlalchemy import (
    BigInteger, Boolean, CheckConstraint, Date, ForeignKey, Index, Integer,
    Numeric, String, Text, Time, UniqueConstraint, false, true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import RULE_THRESHOLD_CHECK, RuleBasedOn, RuleMetric, RunStatus
from app.db.base_class import Base
from app.db.mixins import TimestampMixin
from app.db.types import str_enum


class RdlEmailContact(Base, TimestampMixin):
    """People who receive report emails; they don't need a panel login."""

    __tablename__ = "rdl_email_contact"
    __table_args__ = (
        # Stored lowercase, so the plain unique constraint is case-insensitive
        CheckConstraint("email = lower(email)", name="ck_email_contact_email_lower"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    designation: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Added to CC of every auto email unless the rule says otherwise
    default_cc: Mapped[bool] = mapped_column(Boolean, server_default=false())
    active: Mapped[bool] = mapped_column(Boolean, server_default=true())


class RdlEmailTemplate(Base, TimestampMixin):
    __tablename__ = "rdl_email_template"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    subject: Mapped[str] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rdl_panel_user.id", ondelete="SET NULL"), nullable=True
    )

    attachments: Mapped[list["RdlEmailTemplateAttachment"]] = relationship(
        back_populates="template", cascade="all, delete-orphan"
    )


class RdlEmailTemplateAttachment(Base, TimestampMixin):
    """A file sent with every email from the template. Deleting the row does not delete the file."""

    __tablename__ = "rdl_email_template_attachment"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    template_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rdl_email_template.id", ondelete="CASCADE"), index=True
    )
    # Relative to the media root, like the depot image
    file_path: Mapped[str] = mapped_column(String(255))
    # Name shown to the recipient; the stored file is renamed
    original_name: Mapped[str] = mapped_column(String(255))
    content_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(Integer)

    template: Mapped["RdlEmailTemplate"] = relationship(back_populates="attachments")
    
class EmailStatus(str, enum.Enum):
    SENT = "sent"
    FAILED = "failed"


class RdlEmailLog(Base, TimestampMixin):
    """Every email sent, manual or auto. Addresses are a snapshot of what was actually used."""

    __tablename__ = "rdl_email_log"
    __table_args__ = (
        Index("ix_email_log_date_depot", "report_date", "depot_code"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    depot_code: Mapped[str] = mapped_column(
        String(10), ForeignKey("rdl_depot_list.depot_code", ondelete="RESTRICT")
    )
    report_date: Mapped[date] = mapped_column(Date)
    to_emails: Mapped[str] = mapped_column(Text)
    cc_emails: Mapped[str | None] = mapped_column(Text, nullable=True)
    subject: Mapped[str] = mapped_column(String(255))
    status: Mapped[EmailStatus] = mapped_column(str_enum(EmailStatus, "ck_email_log_status"))
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Auto emails point at their run (and so their rule); manual ones at the sender
    run_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rdl_auto_email_rule_run.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    sent_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rdl_panel_user.id", ondelete="SET NULL"), nullable=True
    )
    
    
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