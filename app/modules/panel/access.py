"""Authorization rules for panel users: what they may do and which depots they may see."""
from dataclasses import dataclass 

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.panel import repository as panel_repo 
from app.modules.panel.models import RdlPanelUser 
from app.modules.panel.permissions import Permission


@dataclass(frozen=True)
class DepotScope:
    """Which depots a panel user may see."""
    all_depots: bool 
    depot_codes: frozenset[str]
    
    def allows(self, depot_code: str) -> bool:
        return self.all_depots or depot_code in self.depot_codes
    
def get_permissions(user: RdlPanelUser) -> set[str]:
    """Every permission the user has. A system role has all of them."""
    if user.role.is_system:
        return {p.value for p in Permission}
    return {p.permission_code for p in user.role.permissions}

def has_permission(user: RdlPanelUser, permission: Permission) -> bool:
    return permission in get_permissions(user)

async def get_depot_scope(db: AsyncSession, user:RdlPanelUser) -> DepotScope:
    """All depots for system or all-depot roles, otherwise only the assigned ones."""
    if user.role.is_system or user.role.all_depot_access:
        return DepotScope(all_depots=True, depot_codes=frozenset())
    depot_codes = await panel_repo.get_user_depot_codes(db, user.id)
    return DepotScope(all_depots=False, depot_codes=depot_codes)