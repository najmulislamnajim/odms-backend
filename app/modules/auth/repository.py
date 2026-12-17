"""DB queries for DA credentials and refresh tokens. Never commits: services own the transaction."""
from datetime import datetime, timezone

from sqlalchemy import select, update 
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import RdlRefreshToken, RdlUserCredential


async def get_da_credential(db: AsyncSession, da_code: str) -> RdlUserCredential | None:
    result = await db.execute(
        select(RdlUserCredential).where(RdlUserCredential.da_code == da_code)
    )
    return result.scalar_one_or_none()


async def get_da_refresh_token(db: AsyncSession, token_hash: str) -> RdlRefreshToken | None:
    result = await db.execute(
        select(RdlRefreshToken).where(RdlRefreshToken.token == token_hash)
    )
    return result.scalar_one_or_none()
    
async def has_active_da_session(db: AsyncSession, da_code: str) -> bool:
    """True if the DA has a refresh token that is not revoked or expired."""
    result = await db.execute(
        select(RdlRefreshToken.id).where(
            RdlRefreshToken.da_code == da_code,
            RdlRefreshToken.revoked.is_(False),
            RdlRefreshToken.expires_at > datetime.now(timezone.utc),
        )
    )
    return result.first() is not None 


async def revoke_da_all_sessions(db: AsyncSession, da_code: str) -> None:
    await db.execute(
        update(RdlRefreshToken)
        .where(RdlRefreshToken.da_code == da_code, RdlRefreshToken.revoked.is_(False))
        .values(revoked=True)
    )
    
    
def add_da_refresh_token(
    db: AsyncSession, da_code: str, token_hash: str, expires_at: datetime
) -> None:
    db.add(RdlRefreshToken(da_code=da_code, token=token_hash, expires_at=expires_at))