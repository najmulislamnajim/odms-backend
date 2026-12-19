"""DB queries for DAs (rdl_user_list). Never commits: services own the transaction."""
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import RdlUserList


async def get_da_by_code(db: AsyncSession, da_code: str) -> RdlUserList | None:
    # Primary key lookup: get() returns the cached object if this session already loaded it
    return await db.get(RdlUserList, da_code)