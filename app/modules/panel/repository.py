"""DB queries for panel users. Never commits: services own the transaction."""
from sqlalchemy import select 
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from app.modules.panel.models import RdlPanelUser, RdlRole, RdlPanelUserDepot

async def get_panel_user_by_username(
    db: AsyncSession, username: str
) -> RdlPanelUser | None:
    result = await db.execute(
        select(RdlPanelUser)
        .options(joinedload(RdlPanelUser.role))
        .where(RdlPanelUser.username == username)
    )
    return result.scalar_one_or_none()

async def get_panel_user_by_id(
    db: AsyncSession, user_id: int
) -> RdlPanelUser | None : 
    result = await db.execute(
        select(RdlPanelUser)
        .options(joinedload(RdlPanelUser.role))
        .where(RdlPanelUser.id == user_id)
        .options(joinedload(RdlPanelUser.role).selectinload(RdlRole.permissions))
    )
    return result.scalar_one_or_none()


async def get_user_depot_codes(db: AsyncSession, user_id: int) -> frozenset[str]:
    result = await db.execute(
        select(RdlPanelUserDepot.depot_code)
        .where(RdlPanelUserDepot.user_id == user_id)
    )
    return frozenset(result.scalars().all())