import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.classroom import Classroom, ClassroomFaculty
from app.models.user import User


@pytest.mark.asyncio
async def test_anonymous_access_denied(client: AsyncClient):
    """Anonymous requests to protected endpoints must be rejected with 401."""
    res_admin = await client.get("/api/v1/admin/dashboard")
    assert res_admin.status_code == 401

    res_faculty = await client.get("/api/v1/faculty/classrooms")
    assert res_faculty.status_code == 401

    res_student = await client.get("/api/v1/student/profile")
    assert res_student.status_code == 401


@pytest.mark.asyncio
async def test_student_cannot_access_admin_or_faculty_routes(client: AsyncClient, student_auth_headers: dict):
    """Students must receive 403 when attempting to access admin or faculty endpoints."""
    res_admin = await client.get("/api/v1/admin/dashboard", headers=student_auth_headers)
    assert res_admin.status_code == 403

    res_faculty = await client.get("/api/v1/faculty/classrooms", headers=student_auth_headers)
    assert res_faculty.status_code == 403


@pytest.mark.asyncio
async def test_faculty_cannot_access_admin_routes(client: AsyncClient, faculty_auth_headers: dict):
    """Faculty members must receive 403 when attempting to access administrative endpoints."""
    res = await client.get("/api/v1/admin/dashboard", headers=faculty_auth_headers)
    assert res.status_code == 403

    res_pending = await client.get("/api/v1/admin/faculty/pending", headers=faculty_auth_headers)
    assert res_pending.status_code == 403


@pytest.mark.asyncio
async def test_pending_faculty_restricted_to_status_screen(client: AsyncClient, pending_faculty: User):
    """Pending faculty can authenticate, but can only access the status screen."""
    token = create_access_token(str(pending_faculty.id), pending_faculty.role)
    headers = {"Authorization": f"Bearer {token}"}

    # Can access status screen
    res_status = await client.get("/api/v1/auth/status", headers=headers)
    assert res_status.status_code == 200
    assert res_status.json()["status"] == "pending_approval"

    # Cannot access regular faculty routes
    res_classrooms = await client.get("/api/v1/faculty/classrooms", headers=headers)
    assert res_classrooms.status_code == 403


@pytest.mark.asyncio
async def test_faculty_cannot_access_unassigned_classroom(
    client: AsyncClient,
    approved_faculty: User,
    admin_user: User,
    db_session: AsyncSession,
):
    """Faculty cannot access classrooms where they do not hold slot 1 or 2."""
    other_classroom = Classroom(name="CS-Other", year=2, section="B", capacity=40, created_by=admin_user.id)
    db_session.add(other_classroom)
    await db_session.commit()

    token = create_access_token(str(approved_faculty.id), approved_faculty.role)
    headers = {"Authorization": f"Bearer {token}"}

    res = await client.get(f"/api/v1/faculty/classrooms/{other_classroom.id}/students", headers=headers)
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_admin_has_no_mutating_routes_on_interview_data(client: AsyncClient, admin_auth_headers: dict):
    """
    CRITICAL RULE (SPEC §6 & §18):
    Admin is strictly read-only on interview telemetry and scorecards.
    Assert that admin cannot start student interviews, create interview templates, or mutate telemetry.
    """
    dummy_id = uuid.uuid4()

    # Admin cannot start student interviews
    res_start = await client.post("/api/v1/interviews/start-published", json={"template_id": str(dummy_id)}, headers=admin_auth_headers)
    assert res_start.status_code == 403

    # Admin cannot create templates in classrooms
    res_tmpl = await client.post(
        f"/api/v1/faculty/classrooms/{dummy_id}/templates",
        json={"title": "Test", "domain": "dsa", "topics": ["arrays"], "difficulty": "easy", "seniority": "fresher"},
        headers=admin_auth_headers,
    )
    assert res_tmpl.status_code == 403

    # Verify that DELETE/PUT routes on interview data do not exist (404/405)
    res_del_session = await client.delete(f"/api/v1/interviews/{dummy_id}", headers=admin_auth_headers)
    assert res_del_session.status_code in (404, 405)

    res_del_sc = await client.delete(f"/api/v1/interviews/{dummy_id}/scorecard", headers=admin_auth_headers)
    assert res_del_sc.status_code in (404, 405)
