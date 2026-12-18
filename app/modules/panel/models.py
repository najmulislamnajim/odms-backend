from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String, false, true, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base
from app.db.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.modules.auth.models import RdlPanelCredential
    from app.modules.depot.models import RdlDepotList


    
class RdlRole(Base, TimestampMixin):
    """Panel role. Names are corporate ranks; access comes from the flags, never the name."""

    __tablename__ = "rdl_role"
    __table_args__ = (
        # At most one system role and one depot role, so code can find each by its flag
        Index("uq_rdl_role_is_system", "is_system", unique=True, postgresql_where=text("is_system")),
        Index("uq_rdl_role_is_depot", "is_depot", unique=True, postgresql_where=text("is_depot")),
    )

    role_code: Mapped[str] = mapped_column(String(30), primary_key=True)
    role_name: Mapped[str] = mapped_column(String(50))
    # True: sees every depot. False: only depots assigned in rdl_panel_user_depot
    all_depot_access: Mapped[bool] = mapped_column(Boolean, server_default=false())
    # Developer role with every privilege (system-admin)
    is_system: Mapped[bool] = mapped_column(Boolean, server_default=false())
    # Role given to auto-generated depot panel users (username = depot_code)
    is_depot: Mapped[bool] = mapped_column(Boolean, server_default=false())
    active: Mapped[bool] = mapped_column(Boolean, server_default=true())

    users: Mapped[list["RdlPanelUser"]] = relationship(back_populates="role")
    permissions: Mapped[list["RdlRolePermission"]] = relationship(cascade="all, delete-orphan")

class RdlPanelUser(Base, TimestampMixin):
    """Admin and depot panel account. Depot accounts use the depot_code as username."""

    __tablename__ = "rdl_panel_user"

    # Surrogate key: username may be renamed, the id never changes
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    mobile_no: Mapped[str | None] = mapped_column(String(20), nullable=True)
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    role_code: Mapped[str] = mapped_column(
        String(30), ForeignKey("rdl_role.role_code", ondelete="RESTRICT"), index=True
    )
    active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    # Null only for the first system admin, who is seeded rather than created
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("rdl_panel_user.id", ondelete="SET NULL"), nullable=True
    )

    role: Mapped["RdlRole"] = relationship(back_populates="users")
    creator: Mapped["RdlPanelUser | None"] = relationship(remote_side=[id])
    # Used only when the role has all_depot_access = False
    depots: Mapped[list["RdlDepotList"]] = relationship(secondary="rdl_panel_user_depot")
    credential: Mapped["RdlPanelCredential | None"] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class RdlPanelUserDepot(Base, TimestampMixin):
    """Depots a panel user may see, flattened (no warehouse/hub tree)."""

    __tablename__ = "rdl_panel_user_depot"

    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("rdl_panel_user.id", ondelete="CASCADE"), primary_key=True
    )
    depot_code: Mapped[str] = mapped_column(
        String(10), ForeignKey("rdl_depot_list.depot_code", ondelete="RESTRICT"),
        primary_key=True, index=True,
    )
    
    
class RdlRolePermission(Base, TimestampMixin):
    """One permission granted to a role. Code come from app.modules.panel.permissions.Permission."""
    __tablename__ = "rdl_role_permission"
    role_code: Mapped[str] = mapped_column(
        String(30), ForeignKey("rdl_role.role_code", ondelete="CASCADE"),
        primary_key=True
    )
    # Plain string, not a DB enum or CHECK: adding a permission then needs no migration
    permission_code: Mapped[str] = mapped_column(String(50), primary_key=True)
