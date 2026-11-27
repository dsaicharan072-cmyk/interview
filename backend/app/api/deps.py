import uuid
from typing import Callable, List, Optional
from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.errors import AppError, CSRFError, ForbiddenRoleError, InvalidCredentialsError
from app.core.security import decode_token
from app.models.classroom import ClassroomFaculty
from app.models.enrollment import Enrollment
from app.models.session import InterviewSession
from app.models.user import User


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
    access_token: Optional[str] = Cookie(None),
) -> User:
    """
    Extract and authenticate user from httpOnly cookie or Authorization header.
    """
    token = access_token
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]

    # Enforce double-submit CSRF protection on cookie-authenticated mutating requests (SPEC §16)
    if access_token and request.method in ("POST", "PUT", "DELETE", "PATCH"):
        csrf_cookie = request.cookies.get("csrf_token")
        csrf_header = request.headers.get("x-csrf-token") or request.headers.get("X-CSRF-Token")
        if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
            raise CSRFError()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "Not authenticated.", "code": "NOT_AUTHENTICATED"},
        )

    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "Invalid or expired token.", "code": "INVALID_TOKEN"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "Invalid token subject.", "code": "INVALID_TOKEN"},
        )

    stmt = select(User).where(User.id == uuid.UUID(user_id))
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "User not found.", "code": "USER_NOT_FOUND"},
        )

    if user.status == "disabled":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"message": "Account has been disabled.", "code": "ACCOUNT_DISABLED"},
        )

    return user


def require_role(*allowed_roles: str) -> Callable:
    """
    Enforces RBAC on routes.
    If a faculty account is pending_approval or rejected, they are disallowed from all routes
    except the status check endpoint.
    """
    async def role_checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise ForbiddenRoleError()

        # Faculty pending or rejected accounts cannot access any faculty features
        if user.role == "faculty" and user.status != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"message": f"Account is {user.status}. Awaiting administrative approval.", "code": "APPROVAL_REQUIRED"},
            )

        return user

    return role_checker


async def require_classroom_access(
    classroom_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Verify caller has permission to view/interact with classroom:
    - Admin: allowed
    - Faculty: allowed only if assigned to Slot 1 or Slot 2 of this classroom
    - Student: allowed only if enrolled in this classroom
    """
    if user.role == "admin":
        return user

    if user.role == "faculty":
        if user.status != "active":
            raise ForbiddenRoleError()
        slot_stmt = select(ClassroomFaculty).where(
            ClassroomFaculty.classroom_id == classroom_id,
            ClassroomFaculty.faculty_id == user.id,
        )
        has_slot = (await db.execute(slot_stmt)).scalar_one_or_none()
        if not has_slot:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"message": "You are not assigned to this classroom.", "code": "CLASSROOM_ACCESS_DENIED"},
            )
        return user

    if user.role == "student":
        enrollment_stmt = select(Enrollment).where(
            Enrollment.classroom_id == classroom_id,
            Enrollment.student_id == user.id,
        )
        is_enrolled = (await db.execute(enrollment_stmt)).scalar_one_or_none()
        if not is_enrolled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"message": "You are not enrolled in this classroom.", "code": "NOT_ENROLLED"},
            )
        return user

    raise ForbiddenRoleError()


async def require_session_owner(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> InterviewSession:
    """
    Ensures that a student can only access their own interview session.
    Faculty can view sessions of students enrolled in their assigned classrooms.
    Admin can observe (GET-only).
    """
    stmt = select(InterviewSession).where(InterviewSession.id == session_id)
    session = (await db.execute(stmt)).scalar_one_or_none()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "Interview session not found.", "code": "SESSION_NOT_FOUND"},
        )

    if user.role == "student":
        if session.student_id != user.id:
            raise ForbiddenRoleError()
        return session

    if user.role == "admin":
        return session

    if user.role == "faculty":
        # Check if student is in a classroom taught by this faculty
        enrollment_stmt = select(Enrollment).where(Enrollment.student_id == session.student_id)
        enrollment = (await db.execute(enrollment_stmt)).scalar_one_or_none()
        if enrollment:
            slot_stmt = select(ClassroomFaculty).where(
                ClassroomFaculty.classroom_id == enrollment.classroom_id,
                ClassroomFaculty.faculty_id == user.id,
            )
            has_slot = (await db.execute(slot_stmt)).scalar_one_or_none()
            if has_slot:
                return session

    raise ForbiddenRoleError()


def verify_csrf(
    request: Request,
    csrf_token: Optional[str] = Cookie(None),
    x_csrf_token: Optional[str] = Header(None),
):
    """
    Double-submit CSRF protection for mutating HTTP methods (POST, PUT, DELETE, PATCH).
    """
    if request.method in ("POST", "PUT", "DELETE", "PATCH"):
        # Check if caller provided valid CSRF cookie and matching header
        if not csrf_token or not x_csrf_token or csrf_token != x_csrf_token:
            raise CSRFError()
