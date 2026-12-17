from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import String, Boolean, false, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base 
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.modules.users.models import RdlUserList
    
class RdlUserCredential(Base, TimestampMixin):
    __tablename__ = "rdl_user_credential"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    da_code: Mapped[str] = mapped_column(
        String(10), ForeignKey("rdl_user_list.da_code", ondelete="CASCADE"), unique=True
    )
    password_hash: Mapped[str] = mapped_column(String(255))
    must_reset: Mapped[bool] = mapped_column(Boolean, server_default=false())
    is_locked: Mapped[bool] = mapped_column(Boolean, server_default=false())
    user: Mapped["RdlUserList"] = relationship(back_populates="credential")
    allow_multi_device: Mapped[bool] = mapped_column(Boolean, server_default=false())

class RdlRefreshToken(Base, TimestampMixin):
    __tablename__ = "rdl_refresh_token"
    __table_args__ = (
        Index("ix_refresh_token_da_code", "da_code"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    da_code: Mapped[str] = mapped_column(
        String(10), ForeignKey("rdl_user_list.da_code", ondelete="CASCADE")
    )
    token: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(default=False)