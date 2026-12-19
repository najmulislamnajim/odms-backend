"""DB queries for DA credentials and refresh tokens. Never commits: services own the transaction."""
from datetime import datetime, timezone

from sqlalchemy import select, update 
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import RdlRefreshToken, RdlUserCredential, RdlPanelCredential, RdlPanelRefreshToken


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
    
    
async def add_da_refresh_token(
    db: AsyncSession, da_code: str, token_hash: str, expires_at: datetime
) -> RdlRefreshToken:
    """Add a refresh token row and flush, so its id (the session id) exists before commit."""
    row = RdlRefreshToken(da_code=da_code, token=token_hash, expires_at=expires_at)
    db.add(row)
    await db.flush()
    return row

async def is_da_session_active(db: AsyncSession, session_id: int, da_code: str) -> bool:
    """True if this session belongs to the DA and is not revoked or expired."""
    result = await db.execute(
        select(RdlRefreshToken.id).where(
            RdlRefreshToken.id == session_id,
            RdlRefreshToken.da_code == da_code,
            RdlRefreshToken.revoked.is_(False),
            RdlRefreshToken.expires_at > datetime.now(timezone.utc),
        )
    )
    return result.first() is not None

# ------------------------------------------------
# Panel Users
# ------------------------------------------------

async def get_panel_credential(
    db: AsyncSession, user_id: int
) -> RdlPanelCredential | None:
    result = await db.execute(
        select(RdlPanelCredential).where(RdlPanelCredential.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def get_panel_refresh_token(
    db: AsyncSession, token_hash: str
) -> RdlPanelRefreshToken | None:
    result = await db.execute(
        select(RdlPanelRefreshToken).where(RdlPanelRefreshToken.token == token_hash)
    )
    return result.scalar_one_or_none()


async def has_active_panel_session(
    db: AsyncSession, user_id: int
) -> bool:
    """True if the panel user has a refresh token that is not revoked or expired."""
    result = await db.execute(
        select(RdlPanelRefreshToken.id).where(
            RdlPanelRefreshToken.user_id == user_id,
            RdlPanelRefreshToken.revoked.is_(False),
            RdlPanelRefreshToken.expires_at > datetime.now(timezone.utc),
        )
    )
    return result.first() is not None 


async def revoke_panel_all_sessions(db: AsyncSession, user_id: int) -> None:
    await db.execute(
        update(RdlPanelRefreshToken)
        .where(
            RdlPanelRefreshToken.user_id == user_id,
            RdlPanelRefreshToken.revoked.is_(False)
        )
        .values(revoked=True)
    )
    
    
async def add_panel_refresh_token(
    db: AsyncSession, user_id: int, token_hash: str, expires_at: datetime
) -> RdlPanelRefreshToken:
    """Add a refresh token row and flush, so its id (the session id) exists before commit."""
    row = RdlPanelRefreshToken(user_id=user_id, token=token_hash, expires_at=expires_at)
    db.add(row)
    await db.flush()
    return row 


async def is_panel_session_active(
    db: AsyncSession, session_id: int, user_id: int
) -> bool:
    """True if this session belongs to the panel user and is not revoked or expired."""
    result = await db.execute(
        select(RdlPanelRefreshToken.id).where(
            RdlPanelRefreshToken.id == session_id,
            RdlPanelRefreshToken.user_id == user_id,
            RdlPanelRefreshToken.revoked.is_(False),
            RdlPanelRefreshToken.expires_at > datetime.now(timezone.utc),
        )
    )
    return result.first() is not None 