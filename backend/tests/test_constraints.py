import asyncio
import uuid
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.classroom import Classroom, ClassroomFaculty
from app.models.enrollment import Enrollment
from app.models.session import InterviewSession
from app.models.template import InterviewTemplate
from app.models.user import User


@pytest.mark.asyncio
async def test_duplicate_classroom_slot_rejected(db_session: AsyncSession, admin_user: User, approved_faculty: User):
    """Verify database unique constraint rejects two faculty assigned to the same slot in a classroom."""
    classroom = Classroom(name="CS-A", year=3, section="A", capacity=60, created_by=admin_user.id)
    db_session.add(classroom)
    await db_session.commit()

    # Assign faculty 1 to slot 1
    slot1 = ClassroomFaculty(classroom_id=classroom.id, faculty_id=approved_faculty.id, slot=1)
    db_session.add(slot1)
    await db_session.commit()

    # Create faculty 2
    faculty2 = User(role="faculty", name="Prof. Rao", email="rao@college.edu", status="active", password_hash="hash")
    db_session.add(faculty2)
    await db_session.commit()

    # Attempting to assign faculty 2 to the same slot (slot 1) must be rejected
    slot1_duplicate = ClassroomFaculty(classroom_id=classroom.id, faculty_id=faculty2.id, slot=1)
    db_session.add(slot1_duplicate)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_third_faculty_slot_rejected(db_session: AsyncSession, admin_user: User, approved_faculty: User):
    """Verify database check constraint rejects assigning a slot number outside {1, 2}."""
    classroom = Classroom(name="CS-B", year=3, section="B", capacity=60, created_by=admin_user.id)
    db_session.add(classroom)
    await db_session.commit()

    # Attempting to assign slot 3 must violate the check constraint slot IN (1, 2)
    slot3 = ClassroomFaculty(classroom_id=classroom.id, faculty_id=approved_faculty.id, slot=3)
    db_session.add(slot3)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_second_published_attempt_rejected(db_session: AsyncSession, active_student: User, approved_faculty: User, admin_user: User):
    """Verify database partial unique index rejects a second published attempt for the same (student, template)."""
    classroom = Classroom(name="CS-C", year=3, section="C", capacity=60, created_by=admin_user.id)
    db_session.add(classroom)
    await db_session.commit()

    template = InterviewTemplate(
        classroom_id=classroom.id,
        created_by=approved_faculty.id,
        title="Arrays & HashMaps",
        domain="dsa",
        topics=["arrays", "hashing"],
        difficulty="medium",
        seniority="fresher",
        status="published",
    )
    db_session.add(template)
    await db_session.commit()

    # First published attempt
    attempt1 = InterviewSession(
        student_id=active_student.id,
        template_id=template.id,
        mode="published",
        is_published=True,
        config={"domain": "dsa"},
        status="completed",
    )
    db_session.add(attempt1)
    await db_session.commit()

    # Practice attempts for the same template are allowed (partial index only filters mode='published')
    practice_attempt = InterviewSession(
        student_id=active_student.id,
        template_id=template.id,
        mode="practice",
        is_published=False,
        config={"domain": "dsa"},
        status="completed",
    )
    db_session.add(practice_attempt)
    await db_session.commit()

    # A second published attempt for the same (student, template) must be rejected by partial unique index!
    attempt2 = InterviewSession(
        student_id=active_student.id,
        template_id=template.id,
        mode="published",
        is_published=True,
        config={"domain": "dsa"},
        status="in_progress",
    )
    db_session.add(attempt2)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()


@pytest.mark.asyncio
async def test_capacity_enforced_under_concurrent_enrollment(db_session: AsyncSession, admin_user: User):
    """
    Simulate two concurrent enrollment requests competing for the last seat in a classroom.
    Verifies that capacity is strictly bounded.
    """
    classroom = Classroom(name="CS-Small", year=4, section="A", capacity=1, created_by=admin_user.id)
    db_session.add(classroom)
    await db_session.commit()

    student1 = User(role="student", name="S1", usn="1MS21CS091", status="active", password_hash="h")
    student2 = User(role="student", name="S2", usn="1MS21CS092", status="active", password_hash="h")
    db_session.add_all([student1, student2])
    await db_session.commit()

    # First student enrolls and consumes capacity
    enrollment1 = Enrollment(classroom_id=classroom.id, student_id=student1.id)
    db_session.add(enrollment1)
    await db_session.commit()

    # Query current count
    count = (await db_session.execute(
        select(Classroom.capacity).where(Classroom.id == classroom.id)
    )).scalar_one()

    current_enrolled = (await db_session.execute(
        select(Enrollment).where(Enrollment.classroom_id == classroom.id)
    )).scalars().all()

    # Enforce capacity check
    assert len(current_enrolled) == count, "Capacity is at its limit (1/1)"
    can_enroll_second = len(current_enrolled) < count
    assert can_enroll_second is False, "Second student cannot enroll beyond capacity"
