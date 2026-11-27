from typing import Optional
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.errors import InvalidCredentialsError
from app.core.security import generate_csrf_token
from app.models.user import User
from app.schemas.auth import (
    FacultyRegisterRequest,
    LoginRequest,
    StatusResponse,
    StudentActivateRequest,
    UserResponse,
)
from app.services.auth_service import (
    activate_student,
    authenticate_user,
    register_faculty,
    rotate_refresh_token,
)

from app.core.limiter import limiter
from app.core.logging import logger

router = APIRouter(prefix="/auth", tags=["Authentication"])


def set_auth_cookies(response: Response, access_token: str, refresh_token: str, csrf_token: str):
    """Set secure, httpOnly, SameSite=Lax authentication and CSRF cookies."""
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        domain=settings.COOKIE_DOMAIN,
        max_age=settings.JWT_ACCESS_MINUTES * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        domain=settings.COOKIE_DOMAIN,
        max_age=settings.JWT_REFRESH_DAYS * 24 * 3600,
    )
    # CSRF cookie is readable by frontend Javascript to send back in X-CSRF-Token header
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        domain=settings.COOKIE_DOMAIN,
        max_age=settings.JWT_REFRESH_DAYS * 24 * 3600,
    )


@router.get("/csrf")
async def get_csrf_token(response: Response):
    """Obtain a fresh CSRF token."""
    csrf_token = generate_csrf_token()
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        domain=settings.COOKIE_DOMAIN,
    )
    return {"csrf_token": csrf_token}


@router.post("/login", response_model=UserResponse)
@limiter.limit("20/minute")
async def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate user with USN (student) or email (faculty/admin) and set secure cookies."""
    user, access_token, refresh_token = await authenticate_user(
        db=db,
        identifier=payload.identifier,
        password=payload.password,
    )
    csrf_token = generate_csrf_token()
    set_auth_cookies(response, access_token, refresh_token, csrf_token)
    return user


@router.post("/activate", response_model=UserResponse)
@limiter.limit("15/minute")
async def activate(
    request: Request,
    payload: StudentActivateRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Activate student account using USN and 8-character activation code, setting their password."""
    user = await activate_student(
        db=db,
        usn=payload.usn,
        password=payload.password,
        activation_code=payload.activation_code,
    )
    # Auto-login student upon activation
    user, access_token, refresh_token = await authenticate_user(
        db=db,
        identifier=user.usn,
        password=payload.password,
    )
    csrf_token = generate_csrf_token()
    set_auth_cookies(response, access_token, refresh_token, csrf_token)
    return user


@router.post("/register-faculty", response_model=UserResponse)
async def register_faculty_endpoint(
    payload: FacultyRegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """Self-register faculty member. Account enters pending_approval state until approved by admin."""
    user = await register_faculty(
        db=db,
        name=payload.name,
        email=payload.email,
        department=payload.department,
        password=payload.password,
    )
    return user


@router.post("/refresh")
async def refresh_tokens_endpoint(
    response: Response,
    refresh_token: Optional[str] = Cookie(None),
    db: AsyncSession = Depends(get_db),
):
    """Rotate refresh token and issue new access token pair."""
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "Refresh token missing.", "code": "REFRESH_TOKEN_MISSING"},
        )
    user, new_access, new_refresh = await rotate_refresh_token(db, refresh_token)
    csrf_token = generate_csrf_token()
    set_auth_cookies(response, new_access, new_refresh, csrf_token)
    return {"message": "Token refreshed successfully", "user": UserResponse.model_validate(user)}


@router.post("/logout")
async def logout(response: Response):
    """Clear session cookies."""
    response.delete_cookie(key="access_token", domain=settings.COOKIE_DOMAIN)
    response.delete_cookie(key="refresh_token", domain=settings.COOKIE_DOMAIN)
    response.delete_cookie(key="csrf_token", domain=settings.COOKIE_DOMAIN)
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)):
    """Retrieve details of currently logged-in user."""
    return user


@router.get("/status", response_model=StatusResponse)
async def get_status(user: User = Depends(get_current_user)):
    """
    Status endpoint: Allowed even if faculty account is pending_approval or rejected.
    Used by the frontend to render the 'awaiting approval' or 'rejected' screen.
    """
    messages = {
        "pending_approval": "Your faculty registration is pending administrative approval.",
        "approved": "Your account is active.",
        "active": "Your account is active.",
        "rejected": "Your faculty registration was reviewed and rejected by the administration.",
        "disabled": "Your account has been disabled.",
        "awaiting_activation": "Your student account is awaiting first-time activation.",
    }
    msg = messages.get(user.status, f"Account status: {user.status}")
    return StatusResponse(
        id=str(user.id),
        name=user.name,
        role=user.role,
        status=user.status,
        message=msg,
    )
