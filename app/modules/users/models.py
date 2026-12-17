from datetime import date
from decimal import Decimal

from sqlalchemy import String, Boolean, Date, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base
from app.db.mixins import TimestampMixin
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.modules.auth.models import RdlUserCredential
    from app.models.depot import RdlDepotList
    from app.models.attendance import RdlAttendance
    from app.models.conveyance import RdlConveyance
    from app.models.customer_visit import RdlCustomerVisit
    from app.modules.delivery.models import RdlPaymentHistory, RdlDeliveryCollection

class RdlUserList(Base, TimestampMixin):
    __tablename__ = "rdl_user_list"

    da_code: Mapped[str] = mapped_column(String(10), primary_key=True)
    da_name: Mapped[str] = mapped_column(String(100))
    mobile_no: Mapped[str] = mapped_column(String(15))
    user_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    designation: Mapped[str | None] = mapped_column(String(50), nullable=True)
    depot_code: Mapped[str] = mapped_column(
        String(10), 
        ForeignKey("rdl_depot_list.depot_code", ondelete="RESTRICT"), 
        index=True
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    depot:Mapped["RdlDepotList | None"] = relationship(back_populates="users")
    credential: Mapped["RdlUserCredential | None"] = relationship(back_populates="user")
    depot_history: Mapped[list["RdlUserHistory"]] = relationship(back_populates="user")
    attendances: Mapped[list["RdlAttendance"]] = relationship(back_populates="user")
    conveyances: Mapped[list["RdlConveyance"]] = relationship(back_populates="user")
    customer_visits: Mapped[list["RdlCustomerVisit"]] = relationship(back_populates="user")
    invoices: Mapped[list["RdlDeliveryCollection"]] = relationship(back_populates="user")
    cash_collections: Mapped[list["RdlPaymentHistory"]] = relationship(back_populates="user")
    
    
class RdlUserHistory(Base, TimestampMixin):
    __tablename__ = "rdl_user_depot_history"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    da_code: Mapped[str] = mapped_column(
        String(10), 
        ForeignKey("rdl_user_list.da_code", ondelete="RESTRICT")
    )
    depot_code: Mapped[str] = mapped_column(
        String(10), 
        ForeignKey("rdl_depot_list.depot_code", ondelete="RESTRICT")
    )
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    
    user: Mapped["RdlUserList"] = relationship(back_populates="depot_history")
    depot: Mapped["RdlDepotList"] = relationship(back_populates="user_depot_history")
    
class RplUserList(Base, TimestampMixin):
    __tablename__ = "rpl_user_list"
    
    work_area_t: Mapped[str] = mapped_column(String(10), primary_key=True)
    rm_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    zm_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    sm_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    gm_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    rm_address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    zm_address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sm_address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    gm_address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sap_user_code: Mapped[str] = mapped_column(String(10))
    sap_next_user_code: Mapped[str | None] = mapped_column(String(10), nullable=True)
    name: Mapped[str] = mapped_column(String(55))
    address: Mapped[str] = mapped_column(String(255))
    mobile_no: Mapped[str] = mapped_column(String(15))
    designation_id: Mapped[int] = mapped_column(Integer)
    designation: Mapped[str] = mapped_column(String(55))
    group_name: Mapped[str] = mapped_column(String(55))
    active: Mapped[bool] = mapped_column(Boolean, default=True)