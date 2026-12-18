from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import AccessTokenClaims, TokenType, decode_access_token
from app.db.session import get_db
from app.modules.users.models import RdlUserList
from app.modules.auth import repository as auth_repo
from app.modules.users import repository as users_repo
from app.modules.panel import repository as panel_repo
from app.modules.panel.models import RdlPanelUser
from app.modules.panel.access import DepotScope, has_permission, get_depot_scope as load_depot_scope
from app.modules.panel.permissions import Permission

# auto_error=False: a missing header reaches our code, so the 401 uses our response format
bearer_scheme = HTTPBearer(auto_error=False)

async def _authenticate_da(
    credentials: HTTPAuthorizationCredentials | None, db: AsyncSession
) -> tuple[RdlUserList, AccessTokenClaims]:
    """Shared checks: token, session, DA exists and is active."""
    if credentials is None:
        raise UnauthorizedError("Not authenticated")
    
    claims = decode_access_token(credentials.credentials, TokenType.DA)
    if claims is None:
        raise UnauthorizedError("Invalid or expired token")


    # Revoked by logout, password change or a login on another device
    if not await auth_repo.is_da_session_active(db, claims.session_id, claims.subject):
        raise UnauthorizedError("Session ended. Please log in again.")

    da = await users_repo.get_da_by_code(db, claims.subject)

    if da is None:
        raise UnauthorizedError("DA not found")
    
    if not da.active:
        raise ForbiddenError("Account is inactive. Contact admin.")

    return da, claims

async def get_current_da(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> RdlUserList:
    """Current DA who may use the app. Blocks accounts that must change the password first."""
    da, claims = await _authenticate_da(credentials, db)
    if claims.must_reset:
        raise ForbiddenError("Password change required.")
    return da


async def get_current_da_allow_reset(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> RdlUserList:
    """Current DA even if a password change is due. Use only for change-password and /me."""
    da, _ = await _authenticate_da(credentials, db)
    return da


async def _authenticate_panel_user(
    credentials: HTTPAuthorizationCredentials | None, db: AsyncSession
) -> tuple[RdlPanelUser, AccessTokenClaims]:
    """Shared checks: token, session, user exists, user and role are active."""
    if credentials is None:
        raise UnauthorizedError("Not authenticated")
    
    claims = decode_access_token(credentials.credentials, TokenType.PANEL)
    if claims is None:
        raise UnauthorizedError("Invalid or expired token")
    
    # JWT "sub" is always a string; panel tokens carry the user id in it
    user_id = int(claims.subject)
    
    # Revoked by logout, password change or a login on another device 
    if not await auth_repo.is_panel_session_active(db, claims.session_id, user_id):
        raise UnauthorizedError("Session ended. Please log in again.")
    
    user = await panel_repo.get_panel_user_by_id(db, user_id)
    if user is None:
        raise UnauthorizedError("User not found")
    
    # A disabled role blocks every user who has it, even mid-session
    if not user.active or not user.role.active:
        raise ForbiddenError("Account is inactive. Contact admin.")
    
    return user, claims


async def get_current_panel_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> RdlPanelUser:
    """Current panel user who may use the panel. Blocks accounts that must change the password first."""
    user, claims = await _authenticate_panel_user(credentials, db)
    if claims.must_reset:
        raise ForbiddenError("Password change required.")
    return user 


async def get_current_panel_user_allow_reset(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> RdlPanelUser:
    """Current panel user even if a password change is due. Use only for change-password and /me."""
    user, _ = await _authenticate_panel_user(credentials, db)
    return user
   
    
def require_permission(permission: Permission):
    """Dependency factory: the current panel user must have this permission."""
    async def check(user: RdlPanelUser = Depends(get_current_panel_user)) -> RdlPanelUser:
        if not has_permission(user, permission):
            raise ForbiddenError("You do not have permission for this action.")
        return user 
    
    return check 

async def get_depot_scope(
    user: RdlPanelUser = Depends(get_current_panel_user),
    db: AsyncSession = Depends(get_db),
) -> DepotScope:
    """Depots the current panel user may see."""
    return await load_depot_scope(db, user)