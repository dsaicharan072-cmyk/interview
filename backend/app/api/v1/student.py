import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, require_role
from app.api.v1.faculty import DSA_TOPICS, WEB_TOPICS
from app.core.config import settings
from app.core.database import get_db
from app.core.security import hash_password, verify_password
from app.models.classroom import Classroom, ClassroomFaculty
from app.models.enrollment import Enrollment
from app.models.scorecard import Scorecard
from app.models.session import InterviewSession
from app.models.template import InterviewTemplate
from app.models.turn import Turn
from app.models.user import User

from app.schemas.student import (
    ChangePasswordRequest,
    PracticeSetupValidateRequest,
    StudentClassroomResponse,
    StudentClassroomTemplateItem,
    StudentProfileResponse,
    StudentScorecardItem,
)
from app.services.storage_service import storage_service

router = APIRouter(tags=["Student"])


# -----------------------------------------------------------------------------
# 1. PROFILE & DETAILS
# -----------------------------------------------------------------------------

@router.get("/me", response_model=StudentProfileResponse)
@router.get("/profile", response_model=StudentProfileResponse)
async def get_my_profile(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve own profile details and enrolled classroom."""
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Student endpoint only.")

    enrollment_stmt = (
        select(Enrollment, Classroom)
        .join(Classroom, Classroom.id == Enrollment.classroom_id)
        .where(Enrollment.student_id == user.id)
    )
    row = (await db.execute(enrollment_stmt)).first()
    classroom_info = None
    if row:
        _, classroom = row
        # Fetch faculty mentors
        fac_stmt = (
            select(ClassroomFaculty, User)
            .join(User, User.id == ClassroomFaculty.faculty_id)
            .where(ClassroomFaculty.classroom_id == classroom.id)
        )
        faculty_rows = (await db.execute(fac_stmt)).all()
        faculty_names = [f_user.name for _, f_user in faculty_rows]

        classroom_info = {
            "id": str(classroom.id),
            "name": classroom.name,
            "year": classroom.year,
            "section": classroom.section,
            "faculty": faculty_names,
        }

    photo_url = f"/api/v1/students/{user.id}/photo" if user.photo_path else None

    return StudentProfileResponse(
        id=str(user.id),
        name=user.name,
        usn=user.usn or "",
        email=user.email,
        role=user.role,
        department=user.department,
        year=user.year,
        photo_url=photo_url,
        classroom=classroom_info,
    )


@router.get("/{student_id}/profile", response_model=StudentProfileResponse)
async def get_student_profile_by_id(
    student_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve student profile by ID.
    Strict RBAC Isolation:
    - A student CANNOT read another student's profile (403 Forbidden).
    - Faculty must have a slot in the student's classroom (403 Forbidden otherwise).
    - Admin has read-only access.
    """
    if user.role == "student" and user.id != student_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you cannot view another student's profile.",
        )

    target_student = await db.get(User, student_id)
    if not target_student or target_student.role != "student":
        raise HTTPException(status_code=404, detail="Student not found.")

    # Faculty slot verification
    enrollment_stmt = (
        select(Enrollment, Classroom)
        .join(Classroom, Classroom.id == Enrollment.classroom_id)
        .where(Enrollment.student_id == student_id)
    )
    row = (await db.execute(enrollment_stmt)).first()
    classroom_info = None

    if row:
        _, classroom = row
        if user.role == "faculty":
            slot_stmt = select(ClassroomFaculty).where(
                ClassroomFaculty.classroom_id == classroom.id,
                ClassroomFaculty.faculty_id == user.id,
            )
            has_slot = (await db.execute(slot_stmt)).scalar_one_or_none()
            if not has_slot:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied: you do not instruct this student's classroom.",
                )

        fac_stmt = (
            select(ClassroomFaculty, User)
            .join(User, User.id == ClassroomFaculty.faculty_id)
            .where(ClassroomFaculty.classroom_id == classroom.id)
        )
        faculty_rows = (await db.execute(fac_stmt)).all()
        classroom_info = {
            "id": str(classroom.id),
            "name": classroom.name,
            "year": classroom.year,
            "section": classroom.section,
            "faculty": [f_user.name for _, f_user in faculty_rows],
        }
    elif user.role == "faculty":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: student is not enrolled in your classroom.",
        )

    photo_url = f"/api/v1/students/{target_student.id}/photo" if target_student.photo_path else None

    return StudentProfileResponse(
        id=str(target_student.id),
        name=target_student.name,
        usn=target_student.usn or "",
        email=target_student.email,
        role=target_student.role,
        department=target_student.department,
        year=target_student.year,
        photo_url=photo_url,
        classroom=classroom_info,
    )


# -----------------------------------------------------------------------------
# 2. PHOTO UPLOAD & SERVING (EXIF STRIPPED, AUTHENTICATED ROUTE)
# -----------------------------------------------------------------------------

@router.post("/me/photo")
@router.post("/profile/photo")
async def upload_my_photo(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload and sanitize student profile photo:
    - JPEG, PNG, or WebP
    - Max 2 MB limit
    - Content-sniffing for magic bytes
    - Re-encoded using Pillow (EXIF and malicious metadata stripped)
    - Resized to max 512x512
    - Stored with random filename via STORAGE_BACKEND
    - Served via authenticated route /api/v1/students/{id}/photo
    """
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can upload profile photos here.")

    data = await file.read()

    try:
        sanitized_bytes, filename = storage_service.process_and_sanitize_image(data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    # Save via storage service
    storage_service.save_photo(sanitized_bytes, filename)

    # Clean up old photo if present
    if user.photo_path and not user.photo_path.startswith("http"):
        storage_service.delete_photo(user.photo_path)

    user.photo_path = filename
    await db.commit()

    photo_url = f"/api/v1/students/{user.id}/photo"
    return {"photo_url": photo_url, "photo_path": photo_url}


@router.get("/{student_id}/photo")
async def get_student_photo(
    student_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Serve student profile photo through an authenticated route.
    Strict RBAC Isolation:
    - Student A cannot view student B's photo (403 Forbidden).
    - Faculty can only view photos of students in their assigned classroom slots.
    - Admin has read-only access.
    """
    # Student cannot view another student's photo
    if user.role == "student" and user.id != student_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you cannot view another student's photo.",
        )

    target_student = await db.get(User, student_id)
    if not target_student or not target_student.photo_path:
        raise HTTPException(status_code=404, detail="Photo not found.")

    # Faculty slot check
    if user.role == "faculty":
        enrollment_stmt = select(Enrollment).where(Enrollment.student_id == student_id)
        enrollment = (await db.execute(enrollment_stmt)).scalar_one_or_none()
        if not enrollment:
            raise HTTPException(status_code=403, detail="Access denied: student not in your classroom.")

        slot_stmt = select(ClassroomFaculty).where(
            ClassroomFaculty.classroom_id == enrollment.classroom_id,
            ClassroomFaculty.faculty_id == user.id,
        )
        has_slot = (await db.execute(slot_stmt)).scalar_one_or_none()
        if not has_slot:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: you are not assigned to this student's classroom.",
            )

    photo_bytes = storage_service.read_photo(target_student.photo_path)
    if not photo_bytes:
        raise HTTPException(status_code=404, detail="Photo file not found on storage backend.")

    return Response(
        content=photo_bytes,
        media_type="image/jpeg",
        headers={
            "Cache-Control": "private, max-age=3600",
            "Content-Disposition": "inline",
        },
    )


# -----------------------------------------------------------------------------
# 3. PASSWORD CHANGE
# -----------------------------------------------------------------------------

@router.post("/me/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Change student's own password with verification of current password."""
    if not verify_password(payload.old_password, user.password_hash or ""):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    if len(payload.new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 8 characters long.",
        )

    user.password_hash = hash_password(payload.new_password)
    user.failed_logins = 0
    await db.commit()

    return {"message": "Password updated successfully."}


# -----------------------------------------------------------------------------
# 4. CLASSROOM PAGE DATA (NO ROSTER, ONLY PUBLISHED TEMPLATES & STATUS)
# -----------------------------------------------------------------------------

@router.get("/me/classroom", response_model=StudentClassroomResponse)
async def get_my_classroom_data(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Fetch classroom page data for the authenticated student.
    SPEC §7.3: The published interviews from their faculty with status:
    'not started' | 'in progress' | 'completed', availability windows.
    CRITICAL: No roster, no other students returned.
    """
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Student endpoint only.")

    enrollment_stmt = (
        select(Enrollment, Classroom)
        .join(Classroom, Classroom.id == Enrollment.classroom_id)
        .where(Enrollment.student_id == user.id)
    )
    row = (await db.execute(enrollment_stmt)).first()
    if not row:
        return StudentClassroomResponse(enrolled=False, classroom=None, templates=[])

    enrollment, classroom = row

    # Fetch faculty mentors
    fac_stmt = (
        select(ClassroomFaculty, User)
        .join(User, User.id == ClassroomFaculty.faculty_id)
        .where(ClassroomFaculty.classroom_id == classroom.id)
    )
    faculty_rows = (await db.execute(fac_stmt)).all()
    faculty_names = [f_user.name for _, f_user in faculty_rows]

    classroom_dict = {
        "id": str(classroom.id),
        "name": classroom.name,
        "year": classroom.year,
        "section": classroom.section,
        "faculty": faculty_names,
    }

    # Fetch published templates
    tpl_stmt = select(InterviewTemplate).where(
        InterviewTemplate.classroom_id == classroom.id,
        InterviewTemplate.status == "published",
    ).order_by(InterviewTemplate.created_at.desc())
    templates = (await db.execute(tpl_stmt)).scalars().all()

    now = datetime.now(timezone.utc)
    template_items: List[StudentClassroomTemplateItem] = []

    for t in templates:
        # Check student's session for this published template
        sess_stmt = (
            select(InterviewSession)
            .options(selectinload(InterviewSession.scorecard))
            .where(
                InterviewSession.student_id == user.id,
                InterviewSession.template_id == t.id,
                InterviewSession.mode == "published",
            )
        )
        session = (await db.execute(sess_stmt)).scalar_one_or_none()

        status_text = "not_started"
        can_resume = False
        session_id_str = None
        scorecard_id_str = None
        overall_score = None
        overall_rec = None

        if session:
            session_id_str = str(session.id)
            if session.status in ("in_progress", "created"):
                status_text = "in_progress"
                can_resume = True
            elif session.status == "disconnected":
                # Check 15-minute resume window (§8.3)
                disconnect_age = (now - (session.updated_at or session.created_at)).total_seconds()
                if disconnect_age <= 900:  # 15 minutes
                    status_text = "in_progress"
                    can_resume = True
                else:
                    status_text = "completed"
                    can_resume = False
            elif session.status in ("completed", "abandoned", "scoring"):
                status_text = "completed"
                can_resume = False

            if session.scorecard:
                scorecard_id_str = str(session.scorecard.id)
                overall_score = session.scorecard.scores.get("overall") if session.scorecard.scores else None
                overall_rec = session.scorecard.overall_recommendation

        # Availability window check
        is_avail = True
        if t.available_from and now < t.available_from:
            is_avail = False
        if t.available_until and now > t.available_until:
            is_avail = False

        template_items.append(
            StudentClassroomTemplateItem(
                id=str(t.id),
                title=t.title,
                domain=t.domain,
                topics=t.topics if isinstance(t.topics, list) else [],
                difficulty=t.difficulty,
                seniority=t.seniority,
                question_budget=t.question_budget,
                focus_notes=t.focus_notes,
                version=t.version,
                status=status_text,
                can_resume=can_resume,
                session_id=session_id_str,
                scorecard_id=scorecard_id_str,
                overall_score=overall_score,
                overall_recommendation=overall_rec,
                available_from=t.available_from,
                available_until=t.available_until,
                is_available_now=is_avail,
            )
        )

    return StudentClassroomResponse(
        enrolled=True,
        classroom=classroom_dict,
        templates=template_items,
    )


# -----------------------------------------------------------------------------
# 5. PRACTICE SETUP VALIDATION & TOPICS
# -----------------------------------------------------------------------------

@router.get("/topics")
async def get_student_topics():
    """Retrieve technical topics catalogue per SPEC §10.1."""
    return {
        "dsa_topics": DSA_TOPICS,
        "web_topics": WEB_TOPICS,
    }


@router.post("/practice/validate")
async def validate_practice_setup(
    payload: PracticeSetupValidateRequest,
    user: User = Depends(get_current_user),
):
    """
    Validate practice configuration before starting.
    Ensures domain, topics, difficulty, and question budget conform to SPEC §10.1.
    """
    valid_topics = DSA_TOPICS if payload.domain == "dsa" else WEB_TOPICS
    invalid_topics = [t for t in payload.topics if t not in valid_topics]

    if invalid_topics:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid topic(s) selected for domain '{payload.domain}': {', '.join(invalid_topics)}",
        )

    return {"valid": True, "config": payload.model_dump()}


# -----------------------------------------------------------------------------
# 6. SCORECARD HISTORY (OWN ONLY)
# -----------------------------------------------------------------------------

@router.get("/me/scorecards", response_model=List[StudentScorecardItem])
@router.get("/scorecards", response_model=List[StudentScorecardItem])
async def get_my_scorecards(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve scorecard history for the authenticated student (own only).
    """
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Student endpoint only.")

    stmt = (
        select(Scorecard, InterviewSession, InterviewTemplate)
        .join(InterviewSession, Scorecard.session_id == InterviewSession.id)
        .outerjoin(InterviewTemplate, InterviewSession.template_id == InterviewTemplate.id)
        .where(InterviewSession.student_id == user.id)
        .order_by(Scorecard.generated_at.desc())
    )
    rows = (await db.execute(stmt)).all()

    results: List[StudentScorecardItem] = []
    for sc, sess, tpl in rows:
        results.append(
            StudentScorecardItem(
                id=str(sc.id),
                session_id=str(sess.id),
                mode=sess.mode,
                template_title=tpl.title if tpl else None,
                domain=sess.config.get("domain", "dsa"),
                overall_score=sc.scores.get("overall") if sc.scores else None,
                overall_recommendation=sc.overall_recommendation,
                scores=sc.scores or {},
                summary=sc.summary or {},
                generated_at=sc.generated_at,
            )
        )

    return results


@router.get("/scorecards/{scorecard_id}")
async def get_scorecard_details(
    scorecard_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve single scorecard.
    Strict RBAC Isolation:
    - Student can only view their own scorecards (403 Forbidden).
    - Faculty can only view scorecards of students in their assigned classroom (403 Forbidden).
    - Admin has read-only access.
    """
    stmt = (
        select(Scorecard, InterviewSession, InterviewTemplate)
        .join(InterviewSession, Scorecard.session_id == InterviewSession.id)
        .outerjoin(InterviewTemplate, InterviewSession.template_id == InterviewTemplate.id)
        .where(Scorecard.id == scorecard_id)
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Scorecard not found.")

    sc, sess, tpl = row

    if user.role == "student" and sess.student_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you cannot view another student's scorecard.",
        )

    if user.role == "faculty":
        # Check faculty classroom slot
        enr_stmt = select(Enrollment).where(Enrollment.student_id == sess.student_id)
        enrollment = (await db.execute(enr_stmt)).scalar_one_or_none()
        if not enrollment:
            raise HTTPException(status_code=403, detail="Access denied: student has no classroom.")

        slot_stmt = select(ClassroomFaculty).where(
            ClassroomFaculty.classroom_id == enrollment.classroom_id,
            ClassroomFaculty.faculty_id == user.id,
        )
        has_slot = (await db.execute(slot_stmt)).scalar_one_or_none()
        if not has_slot:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: you do not instruct this student's classroom.",
            )

    student = await db.get(User, sess.student_id)
    turns_stmt = select(Turn).where(Turn.session_id == sess.id).order_by(Turn.idx)
    turns = (await db.execute(turns_stmt)).scalars().all()

    return {
        "id": str(sc.id),
        "session_id": str(sess.id),
        "student_id": str(sess.student_id),
        "mode": sess.mode,
        "template_title": tpl.title if tpl else None,
        "domain": sess.config.get("domain", "dsa") if sess.config else "dsa",
        "started_at": sess.started_at,
        "ended_at": sess.ended_at,
        "student": {
            "id": str(student.id) if student else str(sess.student_id),
            "name": student.name if student else "Candidate",
            "usn": student.usn if student else "",
            "department": student.department if student else "",
            "year": student.year if student else None,
        },
        "config": sess.config,
        "overall_score": sc.scores.get("overall") if sc.scores else None,
        "overall_recommendation": sc.overall_recommendation,
        "scores": sc.scores,
        "summary": sc.summary,
        "integrity_summary": sc.integrity_summary if sess.mode == "published" else None,
        "generated_at": sc.generated_at,
        "model_info": sc.model_info,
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
    }

