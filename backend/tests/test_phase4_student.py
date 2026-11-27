import io
import uuid
import pytest
import pytest_asyncio
from PIL import Image
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password
from app.models.classroom import Classroom, ClassroomFaculty
from app.models.enrollment import Enrollment
from app.models.scorecard import Scorecard
from app.models.session import InterviewSession
from app.models.template import InterviewTemplate
from app.models.user import User


@pytest_asyncio.fixture(scope="function")
async def student_test_env(db_session: AsyncSession, admin_user: User):
    """
    Setup 2 students (A and B), a classroom, an assigned faculty, and an unenrolled faculty.
    """
    faculty = User(
        role="faculty",
        name="Prof. Assigned",
        email="assigned.faculty@college.edu",
        department="Computer Science",
        password_hash=hash_password("Password123!"),
        status="active",
    )
    unassigned_faculty = User(
        role="faculty",
        name="Prof. Unassigned",
        email="unassigned.faculty@college.edu",
        department="Civil",
        password_hash=hash_password("Password123!"),
        status="active",
    )
    student_a = User(
        role="student",
        name="Student Alpha",
        usn="1MS21CS010",
        email="alpha@student.college.edu",
        password_hash=hash_password("Password123!"),
        status="active",
    )
    student_b = User(
        role="student",
        name="Student Beta",
        usn="1MS21CS020",
        email="beta@student.college.edu",
        password_hash=hash_password("Password123!"),
        status="active",
    )
    db_session.add_all([faculty, unassigned_faculty, student_a, student_b])
    await db_session.flush()

    # Classroom
    classroom = Classroom(
        name="CSE-4A-2026",
        year=4,
        section="A",
        capacity=40,
        created_by=admin_user.id,
    )
    db_session.add(classroom)
    await db_session.flush()

    # Assign faculty to slot 1
    db_session.add(ClassroomFaculty(classroom_id=classroom.id, faculty_id=faculty.id, slot=1))

    # Enroll student A and B in classroom
    db_session.add(Enrollment(classroom_id=classroom.id, student_id=student_a.id))
    db_session.add(Enrollment(classroom_id=classroom.id, student_id=student_b.id))

    # Published Template
    template = InterviewTemplate(
        classroom_id=classroom.id,
        created_by=faculty.id,
        title="Graduation DSA Assessment",
        domain="dsa",
        topics=["Arrays & Two Pointers", "Dynamic Programming"],
        difficulty="medium",
        seniority="fresher",
        question_budget=4,
        status="published",
    )
    db_session.add(template)
    await db_session.commit()

    return {
        "classroom": classroom,
        "faculty": faculty,
        "unassigned_faculty": unassigned_faculty,
        "student_a": student_a,
        "student_b": student_b,
        "template": template,
    }


def make_auth_header(user: User) -> dict:
    token = create_access_token(str(user.id), user.role)
    return {"Authorization": f"Bearer {token}"}


# -----------------------------------------------------------------------------
# 1. EXPLICIT ISOLATION TESTS
# -----------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_student_cannot_read_another_student_profile(client: AsyncClient, student_test_env: dict):
    """A student cannot view another student's profile (403 Forbidden)."""
    env = student_test_env
    headers_b = make_auth_header(env["student_b"])

    # Student B attempts to read Student A's profile
    res = await client.get(f"/api/v1/students/{env['student_a'].id}/profile", headers=headers_b)
    assert res.status_code == 403
    assert "Access denied" in res.json().get("message", res.json().get("detail", ""))

    # Student B reads own profile
    res_own = await client.get(f"/api/v1/students/{env['student_b'].id}/profile", headers=headers_b)
    assert res_own.status_code == 200
    assert res_own.json()["name"] == "Student Beta"


@pytest.mark.asyncio
async def test_student_cannot_read_another_student_photo(client: AsyncClient, student_test_env: dict):
    """A student cannot view another student's photo (403 Forbidden)."""
    env = student_test_env
    headers_a = make_auth_header(env["student_a"])
    headers_b = make_auth_header(env["student_b"])

    # 1. Student A uploads photo
    img = Image.new("RGB", (200, 200), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)

    upload_res = await client.post(
        "/api/v1/students/me/photo",
        headers=headers_a,
        files={"file": ("profile.jpg", buf.getvalue(), "image/jpeg")},
    )
    assert upload_res.status_code == 200

    # 2. Student B attempts to fetch Student A's photo -> 403 Forbidden
    res_b = await client.get(f"/api/v1/students/{env['student_a'].id}/photo", headers=headers_b)
    assert res_b.status_code == 403
    assert "Access denied" in res_b.json().get("message", res_b.json().get("detail", ""))

    # 3. Student A can view own photo -> 200 OK
    res_a = await client.get(f"/api/v1/students/{env['student_a'].id}/photo", headers=headers_a)
    assert res_a.status_code == 200
    assert res_a.headers["content-type"] == "image/jpeg"


@pytest.mark.asyncio
async def test_student_cannot_read_another_student_session(
    client: AsyncClient,
    student_test_env: dict,
    db_session: AsyncSession,
):
    """A student cannot view or resume another student's session (403 Forbidden)."""
    env = student_test_env
    headers_b = make_auth_header(env["student_b"])

    # Create session owned by Student A
    session_a = InterviewSession(
        student_id=env["student_a"].id,
        template_id=None,
        mode="practice",
        config={"domain": "dsa", "topics": ["Arrays & Two Pointers"], "difficulty": "easy", "question_budget": 3},
        status="in_progress",
    )
    db_session.add(session_a)
    await db_session.commit()

    # Student B attempts to read Student A's session -> 403 Forbidden
    res_read = await client.get(f"/api/v1/sessions/{session_a.id}", headers=headers_b)
    assert res_read.status_code == 403

    # Student B attempts to resume Student A's session -> 403 Forbidden
    res_resume = await client.post(f"/api/v1/sessions/{session_a.id}/resume", headers=headers_b)
    assert res_resume.status_code == 403


@pytest.mark.asyncio
async def test_student_cannot_read_another_student_scorecard(
    client: AsyncClient,
    student_test_env: dict,
    db_session: AsyncSession,
):
    """A student cannot view another student's scorecard (403 Forbidden)."""
    env = student_test_env
    headers_b = make_auth_header(env["student_b"])

    # Create session and scorecard for Student A
    session_a = InterviewSession(
        student_id=env["student_a"].id,
        template_id=env["template"].id,
        mode="published",
        status="completed",
    )
    db_session.add(session_a)
    await db_session.flush()

    scorecard_a = Scorecard(
        session_id=session_a.id,
        overall_recommendation="Strong",
        scores={"overall": 8.5, "dsa": 8.5, "communication": 9.0},
        summary={"strengths": ["Clear explanation"]},
    )
    db_session.add(scorecard_a)
    await db_session.commit()

    # Student B attempts to read Student A's scorecard -> 403 Forbidden
    res = await client.get(f"/api/v1/students/scorecards/{scorecard_a.id}", headers=headers_b)
    assert res.status_code == 403
    msg = res.json().get("message", res.json().get("detail", ""))
    assert "Access denied" in msg


# -----------------------------------------------------------------------------
# 2. UPLOAD SAFETY & EXIF STRIPPING TESTS
# -----------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_photo_upload_rejects_non_images_and_oversized(client: AsyncClient, student_test_env: dict):
    """Rejects non-images (text/bin) and files over 2 MB."""
    env = student_test_env
    headers = make_auth_header(env["student_a"])

    # 1. Non-image text file spoofed as JPEG
    res_fake = await client.post(
        "/api/v1/students/me/photo",
        headers=headers,
        files={"file": ("malicious.jpg", b"NOT_AN_IMAGE_CONTENT_HERE", "image/jpeg")},
    )
    assert res_fake.status_code == 400
    msg_fake = res_fake.json().get("message", res_fake.json().get("detail", ""))
    assert "Invalid image" in msg_fake

    # 2. Oversized file (> 2 MB)
    oversized_data = b"\xff\xd8\xff" + b"0" * (2 * 1024 * 1024 + 100)
    res_oversized = await client.post(
        "/api/v1/students/me/photo",
        headers=headers,
        files={"file": ("huge.jpg", oversized_data, "image/jpeg")},
    )
    assert res_oversized.status_code == 400
    msg_over = res_oversized.json().get("message", res_oversized.json().get("detail", ""))
    assert "2 MB" in msg_over


@pytest.mark.asyncio
async def test_photo_upload_strips_exif_and_resizes(client: AsyncClient, student_test_env: dict):
    """Sanitizes image, strips EXIF, and resizes large dimensions to <= 512x512."""
    env = student_test_env
    headers = make_auth_header(env["student_a"])

    # Create a 1000x800 image with an EXIF dict
    large_img = Image.new("RGB", (1000, 800), color="green")
    exif = large_img.getexif()
    exif[0x0112] = 1  # Orientation tag
    exif[0x010E] = "Sensitive User Camera Metadata"

    buf = io.BytesIO()
    large_img.save(buf, format="JPEG", exif=exif)
    buf.seek(0)

    res = await client.post(
        "/api/v1/students/me/photo",
        headers=headers,
        files={"file": ("photo_with_exif.jpg", buf.getvalue(), "image/jpeg")},
    )
    assert res.status_code == 200

    # Retrieve processed photo
    photo_res = await client.get(f"/api/v1/students/{env['student_a'].id}/photo", headers=headers)
    assert photo_res.status_code == 200

    processed_img = Image.open(io.BytesIO(photo_res.content))
    # Assert dimensions resized
    assert processed_img.width <= 512
    assert processed_img.height <= 512

    # Assert EXIF stripped
    clean_exif = processed_img.getexif()
    assert 0x010E not in clean_exif


# -----------------------------------------------------------------------------
# 3. SINGLE PUBLISHED ATTEMPT & DOUBLE-CLICK TEST
# -----------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_single_published_attempt_enforced_and_second_attempt_blocked(
    client: AsyncClient,
    student_test_env: dict,
    db_session: AsyncSession,
):
    """
    Enforces exactly one attempt per (student, template).
    Second attempt after completion is blocked with 409 Conflict.
    Double-click while in progress resumes the active attempt.
    """
    env = student_test_env
    headers_a = make_auth_header(env["student_a"])
    t_id = env["template"].id

    # 1. First attempt starts session
    res1 = await client.post(f"/api/v1/sessions/published/{t_id}", headers=headers_a)
    assert res1.status_code == 200
    session_id = res1.json()["id"]

    # 2. Rapid double-click while in progress resumes the same session
    res_double = await client.post(f"/api/v1/sessions/published/{t_id}", headers=headers_a)
    assert res_double.status_code == 200
    assert res_double.json()["id"] == session_id

    # 3. Mark the session as completed
    session = await db_session.get(InterviewSession, uuid.UUID(session_id))
    session.status = "completed"
    await db_session.commit()

    # 4. Attempt to take the published interview again -> 409 Conflict
    res_second = await client.post(f"/api/v1/sessions/published/{t_id}", headers=headers_a)
    assert res_second.status_code == 409
    msg_second = res_second.json().get("message", res_second.json().get("detail", "")).lower()
    assert "already completed" in msg_second


# -----------------------------------------------------------------------------
# 4. CLASSROOM PAGE DATA (NO ROSTER VERIFICATION)
# -----------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_student_classroom_page_has_no_roster(client: AsyncClient, student_test_env: dict):
    """
    Student classroom page returns published templates and their status,
    with ZERO roster or other student details per SPEC §7.3.
    """
    env = student_test_env
    headers_a = make_auth_header(env["student_a"])

    res = await client.get("/api/v1/students/me/classroom", headers=headers_a)
    assert res.status_code == 200
    data = res.json()

    assert data["enrolled"] is True
    assert data["classroom"]["name"] == "CSE-4A-2026"
    assert len(data["templates"]) == 1
    assert data["templates"][0]["title"] == "Graduation DSA Assessment"
    assert data["templates"][0]["status"] == "not_started"

    # Strictly assert NO student roster is present in response
    assert "students" not in data
    assert "roster" not in data
    assert "classmates" not in data
