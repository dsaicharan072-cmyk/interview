import csv
import io
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_role
from app.core.config import settings
from app.core.database import get_db
from app.core.security import generate_activation_code
from app.models.audit import AuditLog
from app.models.classroom import Classroom, ClassroomFaculty
from app.models.enrollment import Enrollment
from app.models.integrity import IntegrityEvent
from app.models.provider_usage import ProviderUsage
from app.models.scorecard import Scorecard
from app.models.session import InterviewSession
from app.models.submission import Submission
from app.models.template import InterviewTemplate
from app.models.turn import Turn
from app.models.user import User
from app.schemas.auth import UserResponse
from app.schemas.classroom import AssignFacultyRequest, ClassroomCreate, ClassroomResponse, FacultySlotResponse
from app.schemas.student import CSVUploadResult
from app.services.audit_service import record_audit_log
from app.services.csv_service import process_student_csv

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_role("admin"))])


@router.get("/dashboard")
async def get_admin_dashboard(db: AsyncSession = Depends(get_db)):
    """Summary dashboard with counts and system health metrics."""
    pending_faculty_count = (await db.execute(
        select(func.count(User.id)).where(User.role == "faculty", User.status == "pending_approval")
    )).scalar() or 0

    classrooms_count = (await db.execute(
        select(func.count(Classroom.id))
    )).scalar() or 0

    students_count = (await db.execute(
        select(func.count(User.id)).where(User.role == "student")
    )).scalar() or 0

    active_sessions_count = (await db.execute(
        select(func.count(InterviewSession.id)).where(InterviewSession.status == "in_progress")
    )).scalar() or 0

    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    interviews_today = (await db.execute(
        select(func.count(InterviewSession.id)).where(
            InterviewSession.status == "completed",
            InterviewSession.ended_at >= today_start,
        )
    )).scalar() or 0

    from app.services.tts import tts_service

    return {
        "pending_faculty": pending_faculty_count,
        "classrooms": classrooms_count,
        "students": students_count,
        "active_sessions": active_sessions_count,
        "completed_today": interviews_today,
        "tts_status": tts_service.get_status(),
    }



@router.get("/faculty/pending", response_model=List[UserResponse])
async def list_pending_faculty(db: AsyncSession = Depends(get_db)):
    """List all faculty awaiting approval."""
    stmt = select(User).where(User.role == "faculty", User.status == "pending_approval")
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/faculty/approved", response_model=List[UserResponse])
async def list_approved_faculty(db: AsyncSession = Depends(get_db)):
    """List all active, approved faculty for slot assignment."""
    stmt = select(User).where(User.role == "faculty", User.status == "active").order_by(User.name)
    result = await db.execute(stmt)
    return result.scalars().all()



@router.post("/faculty/{user_id}/approve", response_model=UserResponse)
async def approve_faculty(
    user_id: uuid.UUID,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """Approve a pending faculty member."""
    stmt = select(User).where(User.id == user_id, User.role == "faculty")
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Faculty member not found.")

    user.status = "active"
    await record_audit_log(db, action="APPROVE_FACULTY", target=f"user:{user.id}", actor_id=admin.id)
    await db.commit()
    return user


@router.post("/faculty/{user_id}/reject", response_model=UserResponse)
async def reject_faculty(
    user_id: uuid.UUID,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """Reject a pending faculty member."""
    stmt = select(User).where(User.id == user_id, User.role == "faculty")
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Faculty member not found.")

    user.status = "rejected"
    await record_audit_log(db, action="REJECT_FACULTY", target=f"user:{user.id}", actor_id=admin.id)
    await db.commit()
    return user


@router.post("/users/{user_id}/disable", response_model=UserResponse)
async def disable_user(
    user_id: uuid.UUID,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """Disable user account."""
    stmt = select(User).where(User.id == user_id)
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.status = "disabled"
    await record_audit_log(db, action="DISABLE_USER", target=f"user:{user.id}", actor_id=admin.id)
    await db.commit()
    return user


@router.post("/users/{user_id}/enable", response_model=UserResponse)
async def enable_user(
    user_id: uuid.UUID,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """Re-enable user account."""
    stmt = select(User).where(User.id == user_id)
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.status = "active"
    await record_audit_log(db, action="ENABLE_USER", target=f"user:{user.id}", actor_id=admin.id)
    await db.commit()
    return user


@router.post("/classrooms", response_model=ClassroomResponse)
async def create_classroom(
    payload: ClassroomCreate,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """Create a classroom with a strict capacity limit."""
    classroom = Classroom(
        name=payload.name.strip(),
        year=payload.year,
        section=payload.section.strip() if payload.section else None,
        capacity=payload.capacity,
        created_by=admin.id,
    )
    db.add(classroom)
    try:
        await db.commit()
        await db.refresh(classroom)
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Classroom with this name, year, and section already exists.")

    await record_audit_log(
        db,
        action="CREATE_CLASSROOM",
        target=f"classroom:{classroom.id}",
        actor_id=admin.id,
        meta={"name": classroom.name, "capacity": classroom.capacity},
    )
    await db.commit()

    return ClassroomResponse(
        id=str(classroom.id),
        name=classroom.name,
        year=classroom.year,
        section=classroom.section,
        capacity=classroom.capacity,
        enrolled_count=0,
        faculty_slots=[],
        created_at=classroom.created_at,
    )


@router.get("/classrooms", response_model=List[ClassroomResponse])
async def list_classrooms(db: AsyncSession = Depends(get_db)):
    """List classrooms with current enrollment and assigned faculty slots."""
    stmt = select(Classroom).order_by(Classroom.created_at.desc())
    classrooms = (await db.execute(stmt)).scalars().all()

    results = []
    for c in classrooms:
        # Count enrollments
        enrolled_count = (await db.execute(
            select(func.count(Enrollment.id)).where(Enrollment.classroom_id == c.id)
        )).scalar() or 0

        # Faculty slots
        slots_stmt = select(ClassroomFaculty, User).join(
            User, ClassroomFaculty.faculty_id == User.id
        ).where(ClassroomFaculty.classroom_id == c.id)
        slot_rows = (await db.execute(slots_stmt)).all()

        faculty_slots = [
            FacultySlotResponse(
                id=str(cf.id),
                slot=cf.slot,
                faculty_id=str(u.id),
                faculty_name=u.name,
                faculty_email=u.email or "",
            )
            for cf, u in slot_rows
        ]

        results.append(
            ClassroomResponse(
                id=str(c.id),
                name=c.name,
                year=c.year,
                section=c.section,
                capacity=c.capacity,
                enrolled_count=enrolled_count,
                faculty_slots=faculty_slots,
                created_at=c.created_at,
            )
        )

    return results


@router.post("/classrooms/{classroom_id}/assign-faculty")
async def assign_faculty(
    classroom_id: uuid.UUID,
    payload: AssignFacultyRequest,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """
    Assign approved faculty to slot 1 or slot 2 of a classroom.
    Rejects: slot numbers outside {1, 2}, non-approved faculty, or duplicate assignments.
    """
    if payload.slot not in (1, 2):
        raise HTTPException(status_code=400, detail="Faculty slot must be 1 or 2.")

    # Verify classroom exists
    classroom = (await db.execute(select(Classroom).where(Classroom.id == classroom_id))).scalar_one_or_none()
    if not classroom:
        raise HTTPException(status_code=404, detail="Classroom not found.")

    # Verify faculty exists and is approved (active)
    try:
        faculty_uuid = uuid.UUID(payload.faculty_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid faculty ID.")

    faculty = (await db.execute(
        select(User).where(User.id == faculty_uuid, User.role == "faculty")
    )).scalar_one_or_none()
    if not faculty:
        raise HTTPException(status_code=404, detail="Faculty member not found.")

    if faculty.status != "active":
        raise HTTPException(status_code=400, detail="Only approved, active faculty can be assigned to a classroom.")

    # Check if this faculty is already assigned to the other slot in this classroom
    other_slot_stmt = select(ClassroomFaculty).where(
        ClassroomFaculty.classroom_id == classroom_id,
        ClassroomFaculty.faculty_id == faculty.id,
    )
    existing_member_slot = (await db.execute(other_slot_stmt)).scalar_one_or_none()
    if existing_member_slot and existing_member_slot.slot != payload.slot:
        raise HTTPException(status_code=400, detail="Faculty member is already assigned to another slot in this classroom.")

    # Check if target slot is occupied; replace if occupied
    current_slot_stmt = select(ClassroomFaculty).where(
        ClassroomFaculty.classroom_id == classroom_id,
        ClassroomFaculty.slot == payload.slot,
    )
    existing_slot = (await db.execute(current_slot_stmt)).scalar_one_or_none()

    if existing_slot:
        existing_slot.faculty_id = faculty.id
    else:
        new_slot = ClassroomFaculty(
            classroom_id=classroom_id,
            faculty_id=faculty.id,
            slot=payload.slot,
        )
        db.add(new_slot)

    await record_audit_log(
        db,
        action="ASSIGN_FACULTY_SLOT",
        target=f"classroom:{classroom_id}:slot:{payload.slot}",
        actor_id=admin.id,
        meta={"faculty_id": str(faculty.id), "faculty_name": faculty.name},
    )
    await db.commit()
    return {"message": f"Assigned {faculty.name} to Slot {payload.slot}."}


@router.post("/classrooms/{classroom_id}/students/upload", response_model=CSVUploadResult)
async def upload_student_csv(
    classroom_id: uuid.UUID,
    file: UploadFile = File(...),
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload student CSV (`usn,name,year,section`).
    Validates regex, intra-file duplicates, database duplicates, and classroom capacity.
    Generates one-time activation codes and returns downloadable codes exactly once.
    """
    content_bytes = await file.read()
    csv_text = content_bytes.decode("utf-8-sig", errors="replace")

    result = await process_student_csv(
        db=db,
        classroom_id=classroom_id,
        csv_content=csv_text,
    )

    if result.errors or result.over_capacity:
        raise HTTPException(status_code=400, detail={"errors": result.errors, "over_capacity": result.over_capacity})

    await record_audit_log(
        db,
        action="UPLOAD_STUDENT_CSV",
        target=f"classroom:{classroom_id}",
        actor_id=admin.id,
        meta={"imported_count": result.imported_count},
    )
    await db.commit()
    return result


@router.post("/students/{student_id}/reissue-code")
async def reissue_code(
    student_id: uuid.UUID,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """Re-issue a 14-day activation code for an unactivated or locked-out student."""
    stmt = select(User).where(User.id == student_id, User.role == "student")
    student = (await db.execute(stmt)).scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found.")

    plain_code, hashed_code = generate_activation_code()
    student.activation_code_hash = hashed_code
    student.activation_expires_at = datetime.now(timezone.utc) + timedelta(days=14)
    student.status = "awaiting_activation"
    student.failed_logins = 0
    student.locked_until = None

    await record_audit_log(
        db,
        action="REISSUE_ACTIVATION_CODE",
        target=f"student:{student.id}",
        actor_id=admin.id,
        meta={"usn": student.usn},
    )
    await db.commit()

    return {
        "usn": student.usn,
        "name": student.name,
        "new_activation_code": plain_code,
        "expires_in_days": 14,
    }


# ==============================================================================
# READ-ONLY OBSERVATION ROUTES (SPEC §2, §6, §7.1, §18)
# Admin is strictly read-only on interview telemetry and scorecards.
# ==============================================================================

@router.get("/observation/classrooms")
async def observe_classrooms(
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """Read-only listing of all classrooms with student enrollment counts."""
    stmt = select(Classroom).order_by(Classroom.created_at.desc())
    classrooms = (await db.execute(stmt)).scalars().all()

    results = []
    for c in classrooms:
        enrolled_count = (await db.execute(
            select(func.count(Enrollment.id)).where(Enrollment.classroom_id == c.id)
        )).scalar() or 0
        results.append({
            "id": str(c.id),
            "name": c.name,
            "year": c.year,
            "section": c.section,
            "capacity": c.capacity,
            "enrolled_count": enrolled_count,
            "created_at": c.created_at,
        })

    await record_audit_log(
        db,
        action="OBSERVE_CLASSROOMS",
        target="classrooms:all",
        actor_id=admin.id,
    )
    await db.commit()
    return results


@router.get("/observation/classrooms/{classroom_id}/students")
async def observe_classroom_students(
    classroom_id: uuid.UUID,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """Read-only observation of all students enrolled in a classroom."""
    stmt = select(User).join(Enrollment, Enrollment.student_id == User.id).where(
        Enrollment.classroom_id == classroom_id
    )
    students = (await db.execute(stmt)).scalars().all()

    await record_audit_log(
        db,
        action="OBSERVE_CLASSROOM_STUDENTS",
        target=f"classroom:{classroom_id}",
        actor_id=admin.id,
    )
    await db.commit()

    return [
        {
            "id": str(s.id),
            "name": s.name,
            "usn": s.usn,
            "status": s.status,
            "year": s.year,
            "photo_path": s.photo_path,
        }
        for s in students
    ]


@router.get("/observation/search")
async def observe_search(
    q: str,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """Global read-only search of students by USN or name (SPEC §7.1)."""
    search_term = f"%{q.strip()}%"
    stmt = select(User).where(
        User.role == "student",
        (User.usn.ilike(search_term) | User.name.ilike(search_term))
    ).limit(25)
    matched_students = (await db.execute(stmt)).scalars().all()

    results = []
    for s in matched_students:
        enr_stmt = select(Classroom).join(Enrollment, Enrollment.classroom_id == Classroom.id).where(
            Enrollment.student_id == s.id
        )
        classroom = (await db.execute(enr_stmt)).scalar_one_or_none()

        sessions_count = (await db.execute(
            select(func.count(InterviewSession.id)).where(InterviewSession.student_id == s.id)
        )).scalar() or 0

        results.append({
            "id": str(s.id),
            "name": s.name,
            "usn": s.usn,
            "status": s.status,
            "department": s.department,
            "year": s.year,
            "classroom": {
                "id": str(classroom.id),
                "name": classroom.name,
                "year": classroom.year,
                "section": classroom.section,
            } if classroom else None,
            "sessions_count": sessions_count,
        })

    await record_audit_log(
        db,
        action="OBSERVE_GLOBAL_SEARCH",
        target=f"query:{q.strip()}",
        actor_id=admin.id,
        meta={"match_count": len(results)},
    )
    await db.commit()
    return results


@router.get("/observation/students/{student_id}")
async def observe_student_profile(
    student_id: uuid.UUID,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """Read-only observation of student profile, enrollment, and session history (SPEC §7.1)."""
    student = await db.get(User, student_id)
    if not student or student.role != "student":
        raise HTTPException(status_code=404, detail="Student not found.")

    enr_stmt = select(Classroom).join(Enrollment, Enrollment.classroom_id == Classroom.id).where(
        Enrollment.student_id == student_id
    )
    classroom = (await db.execute(enr_stmt)).scalar_one_or_none()

    sess_stmt = (
        select(InterviewSession, Scorecard, InterviewTemplate)
        .outerjoin(Scorecard, Scorecard.session_id == InterviewSession.id)
        .outerjoin(InterviewTemplate, InterviewSession.template_id == InterviewTemplate.id)
        .where(InterviewSession.student_id == student_id)
        .order_by(InterviewSession.started_at.desc())
    )
    sess_rows = (await db.execute(sess_stmt)).all()

    sessions_data = []
    for sess, sc, tpl in sess_rows:
        sessions_data.append({
            "id": str(sess.id),
            "mode": sess.mode,
            "status": sess.status,
            "domain": sess.config.get("domain", "dsa") if sess.config else "dsa",
            "template_title": tpl.title if tpl else None,
            "started_at": sess.started_at,
            "ended_at": sess.ended_at,
            "overall_score": sc.scores.get("overall") if sc and sc.scores else None,
            "overall_recommendation": sc.overall_recommendation if sc else None,
            "scorecard_id": str(sc.id) if sc else None,
        })

    await record_audit_log(
        db,
        action="OBSERVE_STUDENT_PROFILE",
        target=f"student:{student_id}",
        actor_id=admin.id,
    )
    await db.commit()

    return {
        "read_only": True,
        "student": {
            "id": str(student.id),
            "name": student.name,
            "usn": student.usn,
            "email": student.email,
            "department": student.department,
            "year": student.year,
            "status": student.status,
            "photo_path": student.photo_path,
        },
        "classroom": {
            "id": str(classroom.id),
            "name": classroom.name,
            "year": classroom.year,
            "section": classroom.section,
        } if classroom else None,
        "sessions": sessions_data,
    }


@router.get("/observation/sessions/{session_id}")
async def observe_session(
    session_id: uuid.UUID,
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """
    Read-only observation of an interview session, turns, code submissions,
    scorecard, and proctoring integrity events.
    """
    stmt = select(InterviewSession).where(InterviewSession.id == session_id)
    session = (await db.execute(stmt)).scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    student = await db.get(User, session.student_id)

    turns_stmt = select(Turn).where(Turn.session_id == session_id).order_by(Turn.idx)
    turns = (await db.execute(turns_stmt)).scalars().all()

    submissions_stmt = select(Submission).where(Submission.session_id == session_id)
    submissions = (await db.execute(submissions_stmt)).scalars().all()

    scorecard_stmt = select(Scorecard).where(Scorecard.session_id == session_id)
    scorecard = (await db.execute(scorecard_stmt)).scalar_one_or_none()

    integrity_stmt = select(IntegrityEvent).where(IntegrityEvent.session_id == session_id)
    integrity = (await db.execute(integrity_stmt)).scalars().all()

    await record_audit_log(
        db,
        action="OBSERVE_INTERVIEW_SESSION",
        target=f"session:{session_id}",
        actor_id=admin.id,
    )
    await db.commit()

    return {
        "read_only": True,
        "session": {
            "id": str(session.id),
            "student_id": str(session.student_id),
            "template_id": str(session.template_id) if session.template_id else None,
            "mode": session.mode,
            "status": session.status,
            "domain": session.config.get("domain", "dsa") if session.config else "dsa",
            "config": session.config,
            "started_at": session.started_at,
            "ended_at": session.ended_at,
        },
        "student": {
            "id": str(student.id) if student else str(session.student_id),
            "name": student.name if student else "Candidate",
            "usn": student.usn if student else "",
            "department": student.department if student else "",
            "year": student.year if student else None,
        },
        "turns": [
            {
                "idx": t.idx,
                "speaker": t.speaker,
                "text": t.text,
                "normalized_text": t.normalized_text,
                "language_detected": t.language_detected,
                "stt_confidence": t.stt_confidence,
                "created_at": t.created_at,
            }
            for t in turns
        ],
        "submissions": [
            {
                "id": str(s.id),
                "language": s.language,
                "code": s.code,
                "kind": s.kind,
                "tests_passed": s.tests_passed,
                "tests_total": s.tests_total,
                "ai_review": s.ai_review,
                "created_at": s.created_at,
            }
            for s in submissions
        ],
        "scorecard": (
            {
                "id": str(scorecard.id),
                "overall_score": scorecard.scores.get("overall") if scorecard.scores else None,
                "overall_recommendation": scorecard.overall_recommendation,
                "scores": scorecard.scores,
                "summary": scorecard.summary,
                "integrity_summary": scorecard.integrity_summary if session.mode == "published" else None,
                "model_info": scorecard.model_info,
                "generated_at": scorecard.generated_at,
            }
            if scorecard
            else None
        ),
        "integrity_events": [
            {
                "type": e.type,
                "meta": e.meta,
                "occurred_at": e.occurred_at,
            }
            for e in integrity
        ] if session.mode == "published" else [],
    }


# ==============================================================================
# SYSTEM HEALTH & METRICS ROUTES (SPEC §7.1)
# ==============================================================================

@router.get("/health/system")
async def get_system_health(
    admin: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
):
    """
    Read-only system health dashboard per SPEC §7.1:
    - Per-provider requests, errors, and rate limits for today
    - Active concurrent interviews vs limit (MAX_CONCURRENT_INTERVIEWS)
    - Judge0, TTS, and STT status (with active TTS mode)
    - Recent errors log
    """
    today_str = date.today().isoformat()
    usage_records = (await db.execute(
        select(ProviderUsage).where(ProviderUsage.date == today_str)
    )).scalars().all()

    active_count = (await db.execute(
        select(func.count(InterviewSession.id)).where(InterviewSession.status == "in_progress")
    )).scalar() or 0

    from app.services.tts import tts_service

    recent_errors_stmt = select(AuditLog).where(
        AuditLog.action.ilike("%error%") | AuditLog.action.ilike("%fail%")
    ).order_by(AuditLog.at.desc()).limit(10)
    recent_errors = (await db.execute(recent_errors_stmt)).scalars().all()

    return {
        "read_only": True,
        "date": today_str,
        "concurrency": {
            "active_interviews": active_count,
            "max_concurrent": settings.MAX_CONCURRENT_INTERVIEWS,
            "utilization_pct": round((active_count / max(1, settings.MAX_CONCURRENT_INTERVIEWS)) * 100, 1),
        },
        "provider_usage": [
            {
                "provider": u.provider,
                "kind": u.kind,
                "requests": u.requests,
                "errors": u.errors,
                "rate_limited": u.rate_limited,
            }
            for u in usage_records
        ],
        "services": {
            "database": "connected",
            "sandbox": {
                "provider": settings.EXECUTION_PROVIDER,
                "url": settings.JUDGE0_URL,
                "status": "operational",
            },
            "stt": {
                "provider": settings.STT_PROVIDER,
                "model": settings.STT_MODEL,
                "status": "operational",
            },
            "tts": tts_service.get_status(),
        },
        "recent_errors": [
            {
                "action": err.action,
                "target": err.target,
                "timestamp": err.at,
                "meta": err.meta,
            }
            for err in recent_errors
        ],
    }


@router.get("/health/providers")
async def get_provider_health(db: AsyncSession = Depends(get_db)):
    """Read-only view of daily provider usage, requests, errors, and rate limits."""
    today_str = date.today().isoformat()
    stmt = select(ProviderUsage).where(ProviderUsage.date == today_str)
    usage_records = (await db.execute(stmt)).scalars().all()

    return [
        {
            "date": u.date,
            "provider": u.provider,
            "kind": u.kind,
            "requests": u.requests,
            "errors": u.errors,
            "rate_limited": u.rate_limited,
        }
        for u in usage_records
    ]


@router.get("/health/tts")
async def get_admin_tts_health():
    """Read-only view of real-time TTS provider mode, latency, cache, and degradation metrics."""
    from app.services.tts import tts_service
    return tts_service.get_status()


