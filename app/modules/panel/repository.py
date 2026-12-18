"""DB queries for panel users. Never commits: services own the transaction."""
from sqlalchemy import select 
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.modules.panel.models import RdlPanelUser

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
    )
    return result.scalar_one_or_none()