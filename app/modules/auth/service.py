# Python Imports
from datetime import datetime, timedelta, timezone

# SQLAlchemy Imports
from sqlalchemy.ext.asyncio import AsyncSession

# App Imports
from app.core.config import settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
    TokenType
)
from app.modules.auth.schemas import LoginResponse
from app.modules.auth import repository as auth_repo
from app.modules.users import repository as users_repo

# Checked against when the DA does not exist, so an unknown da_code takes as
# long as a wrong password and response time does not reveal valid codes.
_DUMMY_HASH = hash_password("timing-safe-dummy-password")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _issue_tokens(db: AsyncSession, da_code: str, must_reset: bool) -> tuple[str, str]:
    """Create a session row, then an access token that points to it."""
    refresh_token = generate_refresh_token()
    session = await auth_repo.add_da_refresh_token(
        db,
        da_code,
        hash_refresh_token(refresh_token),
        datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_EXPIRE_DAYS),
    )
    access_token = create_access_token(da_code, TokenType.DA, session.id, must_reset)
    return access_token, refresh_token


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------

async def login(db: AsyncSession, da_code: str, password: str, force: bool) -> LoginResponse:
    """Verify credentials and issue tokens, enforcing the single-device policy.

    Without allow_multi_device, a second login is refused with 409 unless
    force=True, which logs the other device out.
    """
    credential = await auth_repo.get_da_credential(db, da_code)

    # Always run one hash check, even for an unknown DA (see _DUMMY_HASH)
    password_ok = verify_password(
        password, credential.password_hash if credential else _DUMMY_HASH
    )
    if credential is None or not password_ok:
        raise UnauthorizedError("Invalid da_code or password")

    if credential.is_locked:
        raise ForbiddenError("Account is locked. Contact admin.")
    
    # An inactive DA must not get tokens at all
    da = await users_repo.get_da_by_code(db, da_code)
    if da is None or not da.active:
        raise ForbiddenError("Account is inactive. Contact admin.")

    if not credential.allow_multi_device:
        if not force and await auth_repo.has_active_da_session(db, da_code):
            raise ConflictError(
                "Already logged in on another device. Confirm to log out the other device."
            )
        await auth_repo.revoke_da_all_sessions(db, da_code)

    access_token, refresh_token = await _issue_tokens(db, da_code, credential.must_reset)
    await db.commit()
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        must_reset=credential.must_reset,
    )


async def refresh(db: AsyncSession, refresh_token: str) -> str:
    """Return a new access token for a valid refresh token."""
    stored = await auth_repo.get_da_refresh_token(db, hash_refresh_token(refresh_token))
    if stored is None:
        raise UnauthorizedError("Invalid refresh token")

    # Revoked means an explicit logout or a login from another device
    if stored.revoked:
        raise UnauthorizedError(
            "Session ended. Your account may have been used on another device."
        )
    if stored.expires_at < datetime.now(timezone.utc):
        raise UnauthorizedError("Refresh token expired. Please log in again.")

    # A lock must stop existing sessions too, not only new logins
    credential = await auth_repo.get_da_credential(db, stored.da_code)
    if credential is None or credential.is_locked:
        raise ForbiddenError("Account is locked. Contact admin.")

    return create_access_token(stored.da_code, TokenType.DA, stored.id, credential.must_reset)


async def logout(db: AsyncSession, refresh_token: str) -> None:
    """Revoke a refresh token. Silent when the token is unknown, so it can't be probed."""
    stored = await auth_repo.get_da_refresh_token(db, hash_refresh_token(refresh_token))
    if stored is not None and not stored.revoked:
        stored.revoked = True
        await db.commit()


async def change_password(
    db: AsyncSession, da_code: str, old_password: str, new_password: str
) -> None:
    """Change the password and end every session, including other devices."""
    credential = await auth_repo.get_da_credential(db, da_code)
    if credential is None or not verify_password(old_password, credential.password_hash):
        raise UnauthorizedError("Old password is incorrect")

    credential.password_hash = hash_password(new_password)
    credential.must_reset = False
    await auth_repo.revoke_da_all_sessions(db, da_code)
    await db.commit()