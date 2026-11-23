import enum
from datetime import date

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, Text, false, true, BigInteger, Index, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.types import str_enum
from app.db.base_class import Base
from app.db.mixins import TimestampMixin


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