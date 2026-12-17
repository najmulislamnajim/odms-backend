from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token, TokenType
from app.db.session import get_db
from app.modules.users.models import RdlUserList
from app.modules.auth import repository as auth_repo

security = HTTPBearer()


async def get_current_da(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> RdlUserList:
    """Extract and validate the JWT token, returning the current DA."""
    claims = decode_access_token(credentials.credentials, TokenType.DA)
    if claims is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    # Revoked by logout, password change or a login on another device
    if not await auth_repo.is_da_session_active(db, claims.session_id, claims.subject):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session ended. Please log in again.")

    da_code = claims.subject

    result = await db.execute(
        select(RdlUserList).where(RdlUserList.da_code == da_code)
    )
    da = result.scalar_one_or_none()

    if da is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="DA not found",
        )

    return da
