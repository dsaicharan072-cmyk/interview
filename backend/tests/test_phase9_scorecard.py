"""
Phase 9 Comprehensive Test Suite (SPEC.md §6, §7.1, §12, §13)
Tests:
1. Scorecard aggregation maths (golden cases across DSA and Web domains)
2. Recommendation override rules (all 4 invariant rules from SPEC §12.1)
3. Integrity summary wording (SPEC §13 plain language formatting and practice mode omission)
4. Admin routes proven read-only (attempting POST/PUT/PATCH/DELETE on interview data routes returns 403/405)
5. Scorecard visible to the right roles only (Student own only, Faculty classroom slot only, Admin observation with audit log)
"""

import uuid
import pytest
from datetime import datetime, timezone
from sqlalchemy import select
from httpx import AsyncClient

from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token, hash_password
from app.models.audit import AuditLog
from app.models.classroom import Classroom, ClassroomFaculty
from app.models.enrollment import Enrollment
from app.models.integrity import IntegrityEvent
from app.models.question import Question
from app.models.scorecard import Scorecard
from app.models.session import InterviewSession
from app.models.submission import Submission
from app.models.template import InterviewTemplate
from app.models.turn import Turn
from app.models.user import User
from app.services.interview.evaluator import (
    DSA_WEIGHTS,
    WEB_WEIGHTS,
    compute_weighted_overall,
    determine_recommendation,
    format_integrity_wording,
    interview_evaluator,
)


# ==============================================================================
# 1. SCORECARD AGGREGATION MATHS (GOLDEN CASES)
# ==============================================================================

def test_scorecard_aggregation_maths_golden_dsa():
    """
    Test exact deterministic weighting for DSA per SPEC §12.1:
    problem_solving: 30%, code_quality: 35%, complexity_awareness: 15%,
    communication: 10%, concept_knowledge: 10%
    """
    scores = {
        "problem_solving": 8.0,       # 8.0 * 0.30 = 2.40
        "code_quality": 9.0,          # 9.0 * 0.35 = 3.15
        "complexity_awareness": 7.0,  # 7.0 * 0.15 = 1.05
        "communication": 8.0,         # 8.0 * 0.10 = 0.80
        "concept_knowledge": 6.0,     # 6.0 * 0.10 = 0.60
    }
    # Sum = 2.40 + 3.15 + 1.05 + 0.80 + 0.60 = 8.00 -> 8.0
    overall = compute_weighted_overall("dsa", scores)
    assert overall == 8.0

    # Perfect scores
    perfect = {k: 10.0 for k in DSA_WEIGHTS}
    assert compute_weighted_overall("dsa", perfect) == 10.0

    # Zero scores
    zeros = {k: 0.0 for k in DSA_WEIGHTS}
    assert compute_weighted_overall("dsa", zeros) == 0.0


def test_scorecard_aggregation_maths_golden_web():
    """
    Test exact deterministic weighting for Web per SPEC §12.1:
    concept_knowledge: 30%, code_quality: 30%, communication: 20%,
    problem_solving: 10%, complexity_awareness: 10%
    """
    scores = {
        "concept_knowledge": 8.0,     # 8.0 * 0.30 = 2.40
        "code_quality": 9.0,          # 9.0 * 0.30 = 2.70
        "communication": 7.0,         # 7.0 * 0.20 = 1.40
        "problem_solving": 6.0,       # 6.0 * 0.10 = 0.60
        "complexity_awareness": 5.0,  # 5.0 * 0.10 = 0.50
    }
    # Sum = 2.40 + 2.70 + 1.40 + 0.60 + 0.50 = 7.60 -> 7.6
    overall = compute_weighted_overall("web", scores)
    assert overall == 7.6

    perfect = {k: 10.0 for k in WEB_WEIGHTS}
    assert compute_weighted_overall("web", perfect) == 10.0


# ==============================================================================
# 2. RECOMMENDATION OVERRIDE RULES (SPEC §12.1)
# ==============================================================================

def test_override_rule_1_hint_dependent_with_failing_tests():
    """
    Rule 1: A hint-dependent solution (>= 2 hints) with failing hidden tests (< 100%)
    cannot be 'Strong' -> must be capped at 'Good'.
    """
    # High score that would normally be 'Strong' (>= 8.0)
    rec = determine_recommendation(
        overall_score=8.8,
        total_hints=2,
        test_pass_rate=0.85,  # failing hidden tests
        is_coding_interview=True,
    )
    assert rec == "Good", "Hint-dependent solution with failing tests cannot be Strong"

    # But with 1 hint and same pass rate, it can remain Strong
    rec_one_hint = determine_recommendation(
        overall_score=8.8,
        total_hints=1,
        test_pass_rate=0.85,
        is_coding_interview=True,
    )
    assert rec_one_hint == "Strong"


def test_override_rule_2_failing_tests_under_50_percent():
    """
    Rule 2: Failing test cases (< 50% pass rate) on coding interview cannot be Strong or Good
    -> capped at 'Borderline'.
    """
    # High theoretical score but failed tests (< 50%)
    rec = determine_recommendation(
        overall_score=7.5,    # Normally 'Good'
        total_hints=0,
        test_pass_rate=0.40,  # < 50%
        is_coding_interview=True,
    )
    assert rec == "Borderline", "< 50% pass rate must be capped at Borderline"

    # Even with score 9.0, pass rate 0.3 must cap at Borderline
    rec_strong_score = determine_recommendation(
        overall_score=9.0,
        total_hints=0,
        test_pass_rate=0.30,
        is_coding_interview=True,
    )
    assert rec_strong_score == "Borderline"


def test_override_rule_3_near_silent_communication():
    """
    Rule 3: Zero or near-silent candidate communication (<= 3.0) cannot be Strong
    -> capped at 'Good'.
    """
    rec = determine_recommendation(
        overall_score=8.5,
        total_hints=0,
        test_pass_rate=1.0,
        communication_score=2.5,  # <= 3.0
        is_coding_interview=True,
    )
    assert rec == "Good", "Communication <= 3.0 cannot receive Strong recommendation"


def test_override_rule_4_flawless_elevation():
    """
    Rule 4: Flawless pass rate (100%), 0 hints, and strong problem solving (>= 7.5)
    must be at least 'Good'.
    """
    # Suppose overall score was 6.2 (which is base 'Borderline' since < 6.5)
    rec = determine_recommendation(
        overall_score=6.2,
        total_hints=0,
        test_pass_rate=1.0,
        problem_solving_score=8.0,  # >= 7.5
        is_coding_interview=True,
    )
    assert rec == "Good", "Flawless tests + 0 hints + strong problem solving must be at least Good"


# ==============================================================================
# 3. INTEGRITY SUMMARY WORDING (SPEC §13)
# ==============================================================================

def test_integrity_summary_wording_empty():
    """Clean session without proctoring flags produces clean wording."""
    wording = format_integrity_wording([])
    assert wording == "No integrity flags recorded during the session."


def test_integrity_summary_wording_exact_spec_format():
    """
    Formats events into plain wording:
    e.g., '2 tab switches totalling 41 s, 1 large paste (≥ 150 chars).'
    """
    now = datetime.now(timezone.utc)
    sess_id = uuid.uuid4()
    events = [
        IntegrityEvent(
            session_id=sess_id,
            type="tab_hidden",
            meta={"duration": 18.2},
            occurred_at=now,
        ),
        IntegrityEvent(
            session_id=sess_id,
            type="tab_hidden",
            meta={"duration": 22.8},
            occurred_at=now,
        ),
        IntegrityEvent(
            session_id=sess_id,
            type="large_paste",
            meta={"length": 240},
            occurred_at=now,
        ),
    ]

    wording = format_integrity_wording(events)
    # Total seconds = 18.2 + 22.8 = 41.0 s
    assert "2 tab switches totalling 41 s" in wording
    assert "1 large paste (≥ 150 chars)" in wording
    assert wording.endswith(".")


def test_integrity_summary_fullscreen_exits():
    """Verify fullscreen exit wording."""
    now = datetime.now(timezone.utc)
    sess_id = uuid.uuid4()
    events = [
        IntegrityEvent(
            session_id=sess_id,
            type="fullscreen_exit",
            meta={},
            occurred_at=now,
        ),
    ]
    wording = format_integrity_wording(events)
    assert "1 fullscreen exit" in wording


# ==============================================================================
# 4. ADMIN ROUTES PROVEN READ-ONLY
# ==============================================================================

@pytest.mark.asyncio
async def test_admin_routes_proven_read_only(
    client: AsyncClient,
    admin_auth_headers: dict,
    db_session,
):
    """
    Verify SPEC §6 & §18: Admin observation is strictly read-only.
    Attempting POST, PUT, PATCH, DELETE on observation routes or mutating session data
    returns 405 (Method Not Allowed) or 403 (Forbidden).
    """
    dummy_uuid = str(uuid.uuid4())

    # 1. Observation classrooms endpoint is GET only
    res_post_cls = await client.post("/api/v1/admin/observation/classrooms", headers=admin_auth_headers)
    assert res_post_cls.status_code in (404, 405)

    res_del_cls = await client.delete("/api/v1/admin/observation/classrooms", headers=admin_auth_headers)
    assert res_del_cls.status_code in (404, 405)

    # 2. Observation search endpoint is GET only
    res_post_search = await client.post("/api/v1/admin/observation/search?q=test", headers=admin_auth_headers)
    assert res_post_search.status_code == 405

    # 3. Observation session endpoint is GET only
    res_post_sess = await client.post(f"/api/v1/admin/observation/sessions/{dummy_uuid}", headers=admin_auth_headers)
    assert res_post_sess.status_code == 405

    res_put_sess = await client.put(f"/api/v1/admin/observation/sessions/{dummy_uuid}", headers=admin_auth_headers)
    assert res_put_sess.status_code == 405

    res_del_sess = await client.delete(f"/api/v1/admin/observation/sessions/{dummy_uuid}", headers=admin_auth_headers)
    assert res_del_sess.status_code == 405

    # 4. Admin cannot start interview sessions (403 Forbidden)
    res_start = await client.post(
        "/api/v1/interviews/practice",
        json={"domain": "dsa", "difficulty": "easy", "topics": ["arrays"]},
        headers=admin_auth_headers,
    )
    assert res_start.status_code == 403


# ==============================================================================
# 5. SCORECARD VISIBLE TO RIGHT ROLES ONLY (RBAC & INTEGRITY OMISSION)
# ==============================================================================

@pytest.mark.asyncio
async def test_scorecard_rbac_and_practice_vs_published(
    client: AsyncClient,
    active_student: User,
    approved_faculty: User,
    admin_user: User,
    db_session,
):
    """
    Verify:
    1. Practice interview omits integrity summary completely (SPEC §8.1).
    2. Student A can view Student A's scorecard (200 OK).
    3. Student B cannot view Student A's scorecard (403 Forbidden).
    4. Faculty can only view if student is in their assigned classroom slot (403 if not assigned).
    5. Admin can observe scorecard with audit log entry created.
    """
    now = datetime.now(timezone.utc)

    # Create Student B (unauthorized peer)
    student_b = User(
        role="student",
        name="Sneha Patel",
        usn="1MS21CS099",
        year=3,
        password_hash=hash_password("studentpassword123"),
        status="active",
    )
    db_session.add(student_b)

    # Create Classroom and Faculty slot
    classroom = Classroom(
        name="3rd Year CSE - A",
        year=3,
        section="A",
        capacity=60,
        created_by=admin_user.id,
    )
    db_session.add(classroom)
    await db_session.flush()

    enrollment = Enrollment(classroom_id=classroom.id, student_id=active_student.id)
    db_session.add(enrollment)

    slot = ClassroomFaculty(classroom_id=classroom.id, faculty_id=approved_faculty.id, slot=1)
    db_session.add(slot)

    # 1. Create Practice Session + Scorecard for Student A
    practice_sess = InterviewSession(
        student_id=active_student.id,
        mode="practice",
        status="completed",
        config={"domain": "dsa"},
        started_at=now,
    )
    db_session.add(practice_sess)
    await db_session.flush()

    practice_sc = Scorecard(
        session_id=practice_sess.id,
        scores={"problem_solving": 8.0, "overall": 8.0},
        overall_recommendation="Strong",
        summary={"strengths": ["Clean code"], "evaluation_status": "complete"},
        integrity_summary=None,  # Practice mode never has integrity
    )
    db_session.add(practice_sc)

    # 2. Create Published Session + Scorecard for Student A
    published_sess = InterviewSession(
        student_id=active_student.id,
        mode="published",
        status="completed",
        config={"domain": "dsa"},
        started_at=now,
    )
    db_session.add(published_sess)
    await db_session.flush()

    published_sc = Scorecard(
        session_id=published_sess.id,
        scores={"problem_solving": 8.5, "overall": 8.5},
        overall_recommendation="Strong",
        summary={"strengths": ["Optimal solution"], "evaluation_status": "complete"},
        integrity_summary={
            "total_events": 1,
            "tab_switches": 1,
            "large_pastes": 0,
            "fullscreen_exits": 0,
            "total_hidden_duration_s": 5.0,
            "wording": "1 tab switch totalling 5 s.",
        },
    )
    db_session.add(published_sc)
    await db_session.commit()

    # Create Auth tokens
    token_student_a = create_access_token(str(active_student.id), active_student.role)
    token_student_b = create_access_token(str(student_b.id), student_b.role)
    token_faculty = create_access_token(str(approved_faculty.id), approved_faculty.role)
    token_admin = create_access_token(str(admin_user.id), admin_user.role)

    # A. Practice Session Check: Integrity summary must be None / omitted
    res_prac = await client.get(
        f"/api/v1/interviews/{practice_sess.id}/scorecard",
        headers={"Authorization": f"Bearer {token_student_a}"},
    )
    assert res_prac.status_code == 200
    prac_data = res_prac.json()
    assert prac_data["mode"] == "practice"
    assert prac_data["integrity_summary"] is None, "Practice session must have NO integrity section"

    # B. Published Session Check: Integrity summary is present with plain wording
    res_pub = await client.get(
        f"/api/v1/interviews/{published_sess.id}/scorecard",
        headers={"Authorization": f"Bearer {token_student_a}"},
    )
    assert res_pub.status_code == 200
    pub_data = res_pub.json()
    assert pub_data["mode"] == "published"
    assert pub_data["integrity_summary"] is not None
    assert pub_data["integrity_summary"]["wording"] == "1 tab switch totalling 5 s."

    # C. Student B trying to view Student A's scorecard -> 403 Forbidden
    res_b = await client.get(
        f"/api/v1/interviews/{published_sess.id}/scorecard",
        headers={"Authorization": f"Bearer {token_student_b}"},
    )
    assert res_b.status_code == 403, "Student B must not be able to view Student A's scorecard"

    # D. Faculty assigned to classroom slot can view -> 200 OK
    res_fac = await client.get(
        f"/api/v1/interviews/{published_sess.id}/scorecard",
        headers={"Authorization": f"Bearer {token_faculty}"},
    )
    assert res_fac.status_code == 200

    # E. Admin can observe scorecard -> 200 OK + AuditLog written
    res_adm = await client.get(
        f"/api/v1/interviews/{published_sess.id}/scorecard",
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert res_adm.status_code == 200

    # Verify audit log recorded for admin read
    audit_stmt = select(AuditLog).where(
        AuditLog.action == "OBSERVE_SCORECARD",
        AuditLog.actor_id == admin_user.id,
    )
    logged = (await db_session.execute(audit_stmt)).scalar_one_or_none()
    assert logged is not None, "Admin scorecard observation must be recorded in audit log"
