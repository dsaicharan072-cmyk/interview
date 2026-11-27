import uuid
import pytest
import pytest_asyncio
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
async def setup_classroom_with_two_faculty(db_session: AsyncSession, admin_user: User):
    """Setup a classroom with two faculty members (Slot 1 and Slot 2) and an unenrolled faculty."""
    # Faculty 1 (Slot 1)
    f1 = User(
        role="faculty",
        name="Prof. Sharma (Slot 1)",
        email="sharma.slot1@college.edu",
        department="Computer Science",
        password_hash=hash_password("password123"),
        status="active",
    )
    # Faculty 2 (Slot 2)
    f2 = User(
        role="faculty",
        name="Prof. Patel (Slot 2)",
        email="patel.slot2@college.edu",
        department="Information Science",
        password_hash=hash_password("password123"),
        status="active",
    )
    # Unenrolled Faculty 3 (No slot in this classroom)
    f3 = User(
        role="faculty",
        name="Prof. Rao (Unenrolled)",
        email="rao.noslot@college.edu",
        department="Electronics",
        password_hash=hash_password("password123"),
        status="active",
    )
    db_session.add_all([f1, f2, f3])
    await db_session.flush()

    # Classroom
    classroom = Classroom(
        name="CSE-Test-2026",
        year=3,
        section="A",
        capacity=30,
        created_by=admin_user.id,
    )
    db_session.add(classroom)
    await db_session.flush()

    # Assign Slot 1 and Slot 2
    db_session.add(ClassroomFaculty(classroom_id=classroom.id, faculty_id=f1.id, slot=1))
    db_session.add(ClassroomFaculty(classroom_id=classroom.id, faculty_id=f2.id, slot=2))

    # Student 1 enrolled in this classroom
    student = User(
        role="student",
        name="Aarav Kumar",
        usn="1MS21CS099",
        password_hash=hash_password("password123"),
        status="active",
    )
    db_session.add(student)
    await db_session.flush()
    db_session.add(Enrollment(classroom_id=classroom.id, student_id=student.id))

    await db_session.commit()

    return {
        "classroom": classroom,
        "faculty1": f1,
        "faculty2": f2,
        "faculty3": f3,
        "student": student,
    }


@pytest.mark.asyncio
async def test_topic_catalogue_endpoint(client: AsyncClient, faculty_auth_headers: dict):
    """Topic catalogue must return standardized DSA and Web topics per SPEC §10.1."""
    res = await client.get("/api/v1/faculty/topics", headers=faculty_auth_headers)
    assert res.status_code == 200
    data = res.json()
    assert "arrays" in data["dsa_topics"]
    assert "dynamic programming (basics)" in data["dsa_topics"]
    assert "React (components, props/state, hooks, effects, rendering)" in data["web_topics"]
    assert "c" in data["dsa_languages"]
    assert data["budget_range"] == {"min": 3, "max": 6, "default": 4}


@pytest.mark.asyncio
async def test_slot_based_access_and_isolation(client: AsyncClient, setup_classroom_with_two_faculty: dict):
    """
    Both Slot 1 and Slot 2 can access classroom data.
    Faculty with no slot gets 403 Forbidden.
    """
    data = setup_classroom_with_two_faculty
    c_id = data["classroom"].id

    h1 = {"Authorization": f"Bearer {create_access_token(str(data['faculty1'].id), 'faculty')}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(data['faculty2'].id), 'faculty')}"}
    h3 = {"Authorization": f"Bearer {create_access_token(str(data['faculty3'].id), 'faculty')}"}

    # Slot 1 can view students
    res1 = await client.get(f"/api/v1/faculty/classrooms/{c_id}/students", headers=h1)
    assert res1.status_code == 200
    assert len(res1.json()) == 1

    # Slot 2 can view students
    res2 = await client.get(f"/api/v1/faculty/classrooms/{c_id}/students", headers=h2)
    assert res2.status_code == 200
    assert len(res2.json()) == 1

    # Unassigned faculty receives 403 Forbidden
    res3 = await client.get(f"/api/v1/faculty/classrooms/{c_id}/students", headers=h3)
    assert res3.status_code == 403


@pytest.mark.asyncio
async def test_template_crud_and_budget_validation(client: AsyncClient, setup_classroom_with_two_faculty: dict):
    """
    Faculty creates draft template; both slots can manage it.
    Validates question budget is strictly between 3 and 6.
    """
    data = setup_classroom_with_two_faculty
    c_id = data["classroom"].id
    h1 = {"Authorization": f"Bearer {create_access_token(str(data['faculty1'].id), 'faculty')}"}
    h2 = {"Authorization": f"Bearer {create_access_token(str(data['faculty2'].id), 'faculty')}"}

    # Reject invalid budget < 3
    res_bad_low = await client.post(
        f"/api/v1/faculty/classrooms/{c_id}/templates",
        headers=h1,
        json={
            "title": "Invalid Low Budget",
            "domain": "dsa",
            "topics": ["arrays"],
            "difficulty": "easy",
            "seniority": "fresher",
            "question_budget": 2,
        },
    )
    assert res_bad_low.status_code == 422

    # Reject invalid budget > 6
    res_bad_high = await client.post(
        f"/api/v1/faculty/classrooms/{c_id}/templates",
        headers=h1,
        json={
            "title": "Invalid High Budget",
            "domain": "dsa",
            "topics": ["arrays"],
            "difficulty": "easy",
            "seniority": "fresher",
            "question_budget": 7,
        },
    )
    assert res_bad_high.status_code == 422

    # Create valid draft template by Slot 1
    res_create = await client.post(
        f"/api/v1/faculty/classrooms/{c_id}/templates",
        headers=h1,
        json={
            "title": "DSA Algorithms Sprint",
            "domain": "dsa",
            "topics": ["arrays", "hashing"],
            "difficulty": "medium",
            "seniority": "junior",
            "question_budget": 4,
            "focus_notes": "Pay attention to space complexity",
        },
    )
    assert res_create.status_code == 200
    tpl_data = res_create.json()
    assert tpl_data["status"] == "draft"
    tpl_id = tpl_data["id"]

    # Slot 2 faculty can update the draft template
    res_update = await client.put(
        f"/api/v1/faculty/templates/{tpl_id}",
        headers=h2,
        json={"title": "DSA Algorithms Sprint (Updated by Slot 2)"},
    )
    assert res_update.status_code == 200
    assert res_update.json()["title"] == "DSA Algorithms Sprint (Updated by Slot 2)"


@pytest.mark.asyncio
async def test_publish_immutability_and_versioning(client: AsyncClient, setup_classroom_with_two_faculty: dict):
    """
    Publishing a template makes it immutable.
    Edits and deletions must be rejected with 400 Bad Request.
    Creating a new version produces a new draft.
    """
    data = setup_classroom_with_two_faculty
    c_id = data["classroom"].id
    h1 = {"Authorization": f"Bearer {create_access_token(str(data['faculty1'].id), 'faculty')}"}

    # Create draft
    res_create = await client.post(
        f"/api/v1/faculty/classrooms/{c_id}/templates",
        headers=h1,
        json={
            "title": "Core Trees Assessment",
            "domain": "dsa",
            "topics": ["trees & BST"],
            "difficulty": "hard",
            "seniority": "mid",
            "question_budget": 5,
        },
    )
    tpl_id = res_create.json()["id"]

    # Publish template
    res_pub = await client.post(f"/api/v1/faculty/templates/{tpl_id}/publish", headers=h1)
    assert res_pub.status_code == 200
    assert res_pub.json()["status"] == "published"

    # Attempt to edit published template -> MUST BE REJECTED
    res_edit = await client.put(
        f"/api/v1/faculty/templates/{tpl_id}",
        headers=h1,
        json={"title": "Hacked Edit After Publish"},
    )
    assert res_edit.status_code == 400
    err_text = str(res_edit.json())
    assert "immutable" in err_text.lower()

    # Attempt to delete published template -> MUST BE REJECTED
    res_del = await client.delete(f"/api/v1/faculty/templates/{tpl_id}", headers=h1)
    assert res_del.status_code == 400

    # Create new version from published template -> Creates a new draft
    res_ver = await client.post(f"/api/v1/faculty/templates/{tpl_id}/version", headers=h1)
    assert res_ver.status_code == 200
    new_tpl = res_ver.json()
    assert new_tpl["status"] == "draft"
    assert new_tpl["version"] == 2
    assert new_tpl["id"] != tpl_id


@pytest.mark.asyncio
async def test_question_preview_endpoint(client: AsyncClient, faculty_auth_headers: dict):
    """Preview endpoint returns structured question mockup matching SPEC §10."""
    res = await client.post(
        "/api/v1/faculty/templates/preview",
        headers=faculty_auth_headers,
        json={
            "domain": "dsa",
            "topics": ["two pointers & sliding window"],
            "difficulty": "medium",
            "seniority": "junior",
            "focus_notes": "Look for O(1) space",
        },
    )
    assert res.status_code == 200
    preview = res.json()
    assert preview["domain"] == "dsa"
    assert "python" in preview["starter_code"]
    assert "cpp" in preview["starter_code"]
    assert "rubric_snippet" in preview


@pytest.mark.asyncio
async def test_analytics_and_student_profile(
    client: AsyncClient,
    db_session: AsyncSession,
    setup_classroom_with_two_faculty: dict,
):
    """Test template analytics and scoped student profile view."""
    data = setup_classroom_with_two_faculty
    c_id = data["classroom"].id
    student = data["student"]
    h1 = {"Authorization": f"Bearer {create_access_token(str(data['faculty1'].id), 'faculty')}"}
    h3 = {"Authorization": f"Bearer {create_access_token(str(data['faculty3'].id), 'faculty')}"}

    # 1. Create and publish template
    res_create = await client.post(
        f"/api/v1/faculty/classrooms/{c_id}/templates",
        headers=h1,
        json={
            "title": "DSA Final Test",
            "domain": "dsa",
            "topics": ["arrays", "dynamic programming (basics)"],
            "difficulty": "medium",
            "seniority": "junior",
            "question_budget": 4,
        },
    )
    tpl_id = res_create.json()["id"]
    await client.post(f"/api/v1/faculty/templates/{tpl_id}/publish", headers=h1)

    # 2. Seed a completed session with a scorecard for this student
    sess = InterviewSession(
        student_id=student.id,
        template_id=uuid.UUID(tpl_id),
        mode="published",
        status="completed",
        config={"domain": "dsa"},
    )
    db_session.add(sess)
    await db_session.flush()

    db_session.add(Scorecard(
        session_id=sess.id,
        overall_recommendation="Strong",
        scores={
            "problem_solving": 9.0,
            "code_quality": 8.5,
            "communication": 9.0,
            "concept_knowledge": 8.0,
            "complexity_awareness": 8.5,
        },
        summary={"strengths": ["Clear thinking"]},
    ))
    await db_session.commit()

    # 3. Query analytics as faculty 1
    res_analytics = await client.get(f"/api/v1/faculty/templates/{tpl_id}/analytics", headers=h1)
    assert res_analytics.status_code == 200
    analytics = res_analytics.json()
    assert analytics["total_enrolled"] == 1
    assert analytics["completed_count"] == 1
    assert analytics["completion_rate"] == 100.0
    assert analytics["average_score"] == 8.6
    assert len(analytics["results"]) == 1
    assert analytics["results"][0]["overall_score"] == 8.6

    # 4. Unassigned faculty 3 cannot view analytics -> 403 Forbidden
    res_unauth = await client.get(f"/api/v1/faculty/templates/{tpl_id}/analytics", headers=h3)
    assert res_unauth.status_code == 403

    # 5. Query student profile as faculty 1 -> Success with score trends
    res_prof = await client.get(f"/api/v1/faculty/students/{student.id}/profile", headers=h1)
    assert res_prof.status_code == 200
    prof = res_prof.json()
    assert prof["usn"] == "1MS21CS099"
    assert len(prof["score_trends"]) == 1
    assert len(prof["history"]) == 1

    # 6. Unassigned faculty 3 cannot view student profile -> 403 Forbidden
    res_prof_unauth = await client.get(f"/api/v1/faculty/students/{student.id}/profile", headers=h3)
    assert res_prof_unauth.status_code == 403
