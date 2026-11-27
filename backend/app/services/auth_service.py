import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import (
    AccountInactiveError,
    AccountLockedError,
    InvalidCredentialsError,
)
from app.core.logging import logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_activation_code,
    verify_password,
)
from app.models.classroom import Classroom
from app.models.enrollment import Enrollment
from app.models.user import User
from app.services.audit_service import record_audit_log


async def authenticate_user(
    db: AsyncSession,
    identifier: str,
    password: str,
) -> Tuple[User, str, str]:
    """
    Authenticate candidate by USN or email.
    Enforces 5-failure lockout (15 minutes), Argon2id verification, and generic error reporting.
    Returns (user, access_token, refresh_token).
    """
    normalized_id = identifier.strip()
    
    # Check if student USN or email
    if "@" in normalized_id:
        stmt = select(User).where(User.email == normalized_id.lower())
    else:
        stmt = select(User).where(User.usn == normalized_id.upper())

    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    now = datetime.now(timezone.utc)

    # Generic error if user not found (no enumeration)
    if not user:
        raise InvalidCredentialsError()

    # Check account lockout
    if user.locked_until and user.locked_until > now:
        remaining_seconds = int((user.locked_until - now).total_seconds())
        remaining_minutes = max(1, remaining_seconds // 60)
        raise AccountLockedError(minutes_remaining=remaining_minutes)

    # Check if first-time student needs activation
    if user.role == "student" and (user.status == "awaiting_activation" or not user.password_hash):
        # First-time student signing in directly: set password and activate account automatically
        user.password_hash = hash_password(password)
        user.status = "active"
        user.activation_code_hash = None
        user.activation_expires_at = None
        user.failed_logins = 0
        user.locked_until = None
        await db.commit()
    elif user.status == "awaiting_activation" or not user.password_hash:
        raise InvalidCredentialsError()

    # Verify password with Argon2id
    if not verify_password(password, user.password_hash):
        user.failed_logins += 1
        if user.failed_logins >= 5:
            user.locked_until = now + timedelta(minutes=15)
            logger.warning("Account locked after 5 failed attempts: user_id=%s", user.id)
        await db.commit()
        raise InvalidCredentialsError()

    # Reset failed login count on success
    user.failed_logins = 0
    user.locked_until = None
    user.last_login_at = now
    await db.commit()

    # Check if account is disabled
    if user.status == "disabled":
        raise AccountInactiveError("disabled")

    # Generate access and rotating refresh tokens
    access_token = create_access_token(str(user.id), user.role)
    refresh_token, _ = create_refresh_token(str(user.id), user.role)

    # Record login audit
    await record_audit_log(
        db,
        action="LOGIN",
        target=f"user:{user.id}",
        actor_id=user.id,
        meta={"role": user.role, "status": user.status},
    )
    await db.commit()

    return user, access_token, refresh_token


async def activate_student(
    db: AsyncSession,
    usn: str,
    password: str,
    activation_code: Optional[str] = None,
) -> User:
    """
    First-time student activation & self-service sign up using USN and password.
    - If user exists in awaiting_activation or has no password: sets password and activates.
    - If user exists and is active: updates password to entered password and logs in.
    - If user does not exist: creates student user, auto-enrolls in default classroom, and sets active.
    """
    normalized_usn = usn.strip().upper()
    stmt = select(User).where(User.usn == normalized_usn)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    now = datetime.now(timezone.utc)

    if not user:
        # Self-service student sign up: create account and enroll in active classroom
        user = User(
            role="student",
            name=f"Student {normalized_usn}",
            usn=normalized_usn,
            password_hash=hash_password(password),
            status="active",
            year=3,
        )
        db.add(user)
        await db.flush()

        # Enroll into default classroom if available
        cl_stmt = select(Classroom).order_by(Classroom.created_at.desc()).limit(1)
        cl_res = await db.execute(cl_stmt)
        classroom = cl_res.scalar_one_or_none()
        if classroom:
            count_stmt = select(func.count(Enrollment.student_id)).where(Enrollment.classroom_id == classroom.id)
            curr_count = (await db.execute(count_stmt)).scalar() or 0
            if curr_count < classroom.capacity:
                enrollment = Enrollment(classroom_id=classroom.id, student_id=user.id)
                db.add(enrollment)
                await db.flush()

        await record_audit_log(
            db,
            action="SIGNUP_STUDENT",
            target=f"student:{user.id}",
            actor_id=user.id,
            meta={"usn": user.usn},
        )
        await db.commit()
        return user

    if user.status == "active" and user.password_hash:
        # Existing active student: update password and sign in directly
        user.password_hash = hash_password(password)
        user.failed_logins = 0
        user.locked_until = None
        user.last_login_at = now
        await record_audit_log(
            db,
            action="ACTIVATE_STUDENT",
            target=f"student:{user.id}",
            actor_id=user.id,
            meta={"usn": user.usn, "mode": "reactivate"},
        )
        await db.commit()
        return user

    # If activation code is provided, verify it if user has one configured
    if activation_code and user.activation_code_hash:
        if user.activation_expires_at and user.activation_expires_at < now:
            raise InvalidCredentialsError()
        if not verify_activation_code(activation_code, user.activation_code_hash):
            raise InvalidCredentialsError()

    # Activate user and set password
    user.password_hash = hash_password(password)
    user.status = "active"
    user.activation_code_hash = None
    user.activation_expires_at = None
    user.failed_logins = 0
    user.locked_until = None
    user.last_login_at = now

    await record_audit_log(
        db,
        action="ACTIVATE_STUDENT",
        target=f"student:{user.id}",
        actor_id=user.id,
        meta={"usn": user.usn},
    )
    await db.commit()
    return user


async def register_faculty(
    db: AsyncSession,
    name: str,
    email: str,
    department: str,
    password: str,
) -> User:
    """
    Self-registration for faculty. Account starts in pending_approval.
    """
    normalized_email = email.strip().lower()
    stmt = select(User).where(User.email == normalized_email)
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing:
        raise InvalidCredentialsError()

    user = User(
        role="faculty",
        name=name.strip(),
        email=normalized_email,
        department=department.strip(),
        password_hash=hash_password(password),
        status="pending_approval",
    )
    db.add(user)
    await db.commit()

    await record_audit_log(
        db,
        action="REGISTER_FACULTY",
        target=f"faculty:{user.id}",
        actor_id=user.id,
        meta={"email": user.email, "department": user.department},
    )
    await db.commit()
    return user


async def rotate_refresh_token(
    db: AsyncSession,
    refresh_token_str: str,
) -> Tuple[User, str, str]:
    """Validate refresh token and issue rotated pair."""
    payload = decode_token(refresh_token_str)
    if not payload or payload.get("type") != "refresh":
        raise InvalidCredentialsError()

    user_id = payload.get("sub")
    if not user_id:
        raise InvalidCredentialsError()

    stmt = select(User).where(User.id == uuid.UUID(user_id))
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user or user.status == "disabled":
        raise InvalidCredentialsError()

    new_access = create_access_token(str(user.id), user.role)
    new_refresh, _ = create_refresh_token(str(user.id), user.role)

    return user, new_access, new_refresh
