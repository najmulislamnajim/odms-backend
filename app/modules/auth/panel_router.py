from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.response import APIResponse
from app.db.session import get_db
from app.modules.auth import panel_service
from app.modules.auth.dependencies import get_current_panel_user_allow_reset
from app.modules.auth.schemas import (
    ChangePasswordRequest,
    LoginResponse,
    PanelLoginRequest,
    PanelMeResponse,
    RefreshRequest,
    RefreshResponse,
)
from app.modules.panel.models import RdlPanelUser
from app.modules.panel.access import get_permissions

router = APIRouter(prefix="/auth", tags=["panel-auth"])

@router.post("/login", response_model=APIResponse[LoginResponse])
async def login(payload: PanelLoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate a panel user and issue an access/refresh token pair."""
    tokens = await panel_service.login(db, payload.username, payload.password, payload.force)
    return APIResponse(message="Login successful", data=tokens)


@router.post("/refresh", response_model=APIResponse[RefreshResponse])
async def refresh_token(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Issue a new access token from a valid refresh token."""
    access_token = await panel_service.refresh(db, payload.refresh_token)
    return APIResponse(message="Token refreshed", data=RefreshResponse(access_token=access_token))


@router.post("/logout", response_model=APIResponse)
async def logout(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Revoke the given refresh token. Always reports success."""
    await panel_service.logout(db, payload.refresh_token)
    return APIResponse(message="Logged out successfully")


@router.post("/change-password", response_model=APIResponse)
async def change_password(
    payload: ChangePasswordRequest,
    current_user: RdlPanelUser = Depends(get_current_panel_user_allow_reset),
    db: AsyncSession = Depends(get_db),
):
    """Change the panel user's password and end all sessions."""
    await panel_service.change_password(
        db, current_user.id, payload.old_password, payload.new_password
    )
    return APIResponse(message="Password changed successfully")


@router.get("/me", response_model=APIResponse[PanelMeResponse])
async def get_me(current_user: RdlPanelUser = Depends(get_current_panel_user_allow_reset)):
    """Return the panel user's profile and access level."""
    return APIResponse(
        message="Current user data",
        data=PanelMeResponse(
            id=current_user.id, 
            username=current_user.username,
            name=current_user.name,
            role_code=current_user.role_code,
            role_name=current_user.role.role_name,
            all_depot_access=current_user.role.all_depot_access,
            permissions=sorted(get_permissions(current_user)),
        ),
    )