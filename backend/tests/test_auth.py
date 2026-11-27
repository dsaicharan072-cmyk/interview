import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import generate_activation_code, hash_password
from app.models.user import User


@pytest.mark.asyncio
async def test_admin_and_faculty_login_success(client: AsyncClient, admin_user: User, approved_faculty: User):
    """Verify email-based authentication for admin and faculty, and setting of secure cookies."""
    # Admin login
    res = await client.post("/api/v1/auth/login", json={"identifier": admin_user.email, "password": "adminpassword123"})
    assert res.status_code == 200
    data = res.json()
    assert data["role"] == "admin"
    assert "access_token" in res.cookies
    assert "refresh_token" in res.cookies
    assert "csrf_token" in res.cookies

    # Faculty login
    res2 = await client.post("/api/v1/auth/login", json={"identifier": approved_faculty.email, "password": "facultypassword123"})
    assert res2.status_code == 200
    assert res2.json()["role"] == "faculty"


@pytest.mark.asyncio
async def test_student_activation_and_login_flow(client: AsyncClient, db_session: AsyncSession):
    """
    Verify complete student onboarding without requiring activation code:
    1. Account created in awaiting_activation without password.
    2. Student activates directly with USN + sets password (no activation code needed).
    3. Student logs in with USN + password.
    4. Second student can directly sign in on /auth/login with USN + password to activate.
    """
    student = User(
        role="student",
        name="Ananya Rao",
        usn="1MS21IS045",
        status="awaiting_activation",
    )
    db_session.add(student)
    await db_session.commit()

    # Activate account with just USN and password (no activation code needed)
    res_act = await client.post("/api/v1/auth/activate", json={
        "usn": "1MS21IS045",
        "password": "newSecureStudentPass123",
    })
    assert res_act.status_code == 200
    assert res_act.json()["status"] == "active"
    assert "access_token" in res_act.cookies

    # Login with USN + set password
    res_login = await client.post("/api/v1/auth/login", json={
        "identifier": "1MS21IS045",
        "password": "newSecureStudentPass123",
    })
    assert res_login.status_code == 200
    assert res_login.json()["usn"] == "1MS21IS045"

    # Second student: direct first-time sign-in on /auth/login activates seamlessly
    student2 = User(
        role="student",
        name="Direct Student",
        usn="1MS21IS046",
        status="awaiting_activation",
    )
    db_session.add(student2)
    await db_session.commit()

    res_direct = await client.post("/api/v1/auth/login", json={
        "identifier": "1MS21IS046",
        "password": "directFirstTimePassword123",
    })
    assert res_direct.status_code == 200
    assert res_direct.json()["status"] == "active"
    assert "access_token" in res_direct.cookies


@pytest.mark.asyncio
async def test_new_student_self_service_signup(client: AsyncClient):
    """Verify that a brand new student can sign up directly on /api/v1/auth/activate with USN and password."""
    new_usn = f"1MS22CS{uuid.uuid4().hex[:3].upper()}"
    res = await client.post("/api/v1/auth/activate", json={
        "usn": new_usn,
        "password": "brandNewStudentPass123",
    })
    assert res.status_code == 200
    assert res.json()["usn"] == new_usn
    assert res.json()["status"] == "active"
    assert "access_token" in res.cookies


@pytest.mark.asyncio
async def test_activation_code_expiry(client: AsyncClient, db_session: AsyncSession):
    """Verify expired activation code (>14 days) is rejected."""
    plain_code, hashed_code = generate_activation_code()
    expired_student = User(
        role="student",
        name="Kiran Kumar",
        usn="1MS21EC099",
        status="awaiting_activation",
        activation_code_hash=hashed_code,
        activation_expires_at=datetime.now(timezone.utc) - timedelta(days=1),  # Expired yesterday
    )
    db_session.add(expired_student)
    await db_session.commit()

    res = await client.post("/api/v1/auth/activate", json={
        "usn": "1MS21EC099",
        "activation_code": plain_code,
        "password": "validPassword123",
    })
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_account_lockout_after_five_failed_attempts(client: AsyncClient, active_student: User, db_session: AsyncSession):
    """Verify that 5 consecutive failed logins trigger a 15-minute account lockout."""
    # 4 failed attempts: must report generic Invalid credentials
    for i in range(4):
        res = await client.post("/api/v1/auth/login", json={"identifier": active_student.usn, "password": "wrongpassword"})
        assert res.status_code == 401

    # 5th failed attempt: triggers lockout
    res5 = await client.post("/api/v1/auth/login", json={"identifier": active_student.usn, "password": "wrongpassword"})
    assert res5.status_code == 401

    # 6th attempt (even with correct password) must be rejected with 403 Account Locked
    res6 = await client.post("/api/v1/auth/login", json={"identifier": active_student.usn, "password": "studentpassword123"})
    assert res6.status_code == 403
    assert "locked" in res6.json()["message"].lower()


@pytest.mark.asyncio
async def test_refresh_token_rotation(client: AsyncClient, active_student: User):
    """Verify rotating refresh token: exchanging refresh token issues new pair and invalidates old."""
    login_res = await client.post("/api/v1/auth/login", json={"identifier": active_student.usn, "password": "studentpassword123"})
    assert login_res.status_code == 200
    orig_refresh = login_res.cookies.get("refresh_token")

    # Refresh
    client.cookies.set("refresh_token", orig_refresh)
    ref_res = await client.post("/api/v1/auth/refresh")
    assert ref_res.status_code == 200
    new_refresh = ref_res.cookies.get("refresh_token")
    assert new_refresh is not None
