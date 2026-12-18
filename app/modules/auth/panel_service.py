"""Panel login, token refresh, logout and password change. Mirrors the DA service."""
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    TokenType,
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.modules.auth import repository as auth_repo
from app.modules.auth.schemas import LoginResponse
from app.modules.panel import repository as panel_repo


async def _issue_tokens(
    db: AsyncSession, user_id: int, must_reset: bool
) -> tuple[str, str]:
    """Create a session row, then an access token that points to it."""
    refresh_token = generate_refresh_token()
    session = await auth_repo.add_panel_refresh_token(
        db, 
        user_id,
        hash_refresh_token(refresh_token),
        datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_EXPIRE_DAYS), 
    )
    # sub is the id, not the username: a username can be renamed, the id never changes
    access_token = create_access_token(str(user_id), TokenType.PANEL, session.id, must_reset)
    return access_token, refresh_token 


async def login(
    db: AsyncSession, username: str, password: str, force: bool 
) -> LoginResponse:
    """Verify credentials and issue tokens, with the same single-device rule as the DA app."""
    user = await panel_repo.get_panel_user_by_username(db, username)
    credential = await auth_repo.get_panel_credential(db, user.id) if user else None
    
    # Always run one hash check, even for an unknown user (see DUMMY_PASSWORD_HASH)
    password_ok = verify_password(
        password, credential.password_hash if credential else DUMMY_PASSWORD_HASH
    ) 
    if user is None or credential is None or not password_ok:
        raise UnauthorizedError("Invalid username or password.")
    
    if credential.is_locked:
        raise ForbiddenError("Account is locked. Contact admin.")
    
    # A disabled role blocks every user who has it 
    if not user.active or not user.role.active:
        raise ForbiddenError("Account is inactive. Contact admin") 
    
    if not credential.allow_multi_device:
        if not force and await auth_repo.has_active_panel_session(db, user.id):
            raise ConflictError(
                "Already logged in on another device. Confirm to log out the other device."
            )
        await auth_repo.revoke_panel_all_sessions(db, user.id)
        
    access_token, refresh_token = await _issue_tokens(db, user.id, credential.must_reset)
    credential.last_login_at = datetime.now(timezone.utc)
    await db.commit()
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        must_reset=credential.must_reset,
    )
    

async def refresh(db: AsyncSession, refresh_token: str) -> str:
    """Return a new access token for a valid refresh token."""
    stored = await auth_repo.get_panel_refresh_token(db, hash_refresh_token(refresh_token))
    if stored is None:
        raise UnauthorizedError("Invalid refresh token.")
    
    if stored.revoked:
        raise UnauthorizedError(
            "Session ended. Your account may have been used on another device."
        )
        
    if stored.expires_at < datetime.now(timezone.utc):
        raise UnauthorizedError("Refresh token expired. Please log in again.")
    
    credential = await auth_repo.get_panel_credential(db, stored.user_id)
    if credential is None or credential.is_locked:
        raise ForbiddenError("Account is locked. Contact admin.")
    
    return create_access_token(
        str(stored.user_id), TokenType.PANEL, stored.id, credential.must_reset
    )
    
    
async def logout(db:AsyncSession, refresh_token: str) -> None:
    """Revoke a refresh token. Silent when the token is unknown, so it can't be probed."""
    stored = await auth_repo.get_panel_refresh_token(db, hash_refresh_token(refresh_token))
    if stored is not None and not stored.revoked:
        stored.revoked = True 
        await db.commit()
        
        
async def change_password(
    db: AsyncSession, user_id: int, old_password: str, new_password: str
) -> None:
    """Change the password and end every session, including other devices."""
    credential = await auth_repo.get_panel_credential(db, user_id)
    if credential is None or not verify_password(old_password, credential.password_hash):
        raise UnauthorizedError("Old password is incorrect.")
    
    credential.password_hash = hash_password(new_password)
    credential.must_reset = False
    await auth_repo.revoke_panel_all_sessions(db, user_id)
    await db.commit()