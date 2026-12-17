from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token, TokenType
from app.db.session import get_db
from app.modules.users.models import RdlUserList
from app.modules.auth import repository as auth_repo
from app.modules.users import repository as users_repo

# auto_error=False: a missing header reaches our code, so the 401 uses our response format
bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_da(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> RdlUserList:
    """Return the DA behind the request's access token, or raise 401/403."""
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

    return da
