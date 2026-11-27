import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.api.v1.faculty import DSA_TOPICS, WEB_TOPICS
from app.core.database import get_db
from app.models.classroom import ClassroomFaculty
from app.models.enrollment import Enrollment
from app.models.integrity import IntegrityEvent
from app.models.question import Question
from app.models.scorecard import Scorecard
from app.models.session import InterviewSession
from app.models.template import InterviewTemplate
from app.models.turn import Turn
from app.models.user import User

from app.schemas.session import (
    PracticeSessionCreate,
    SessionResponse,
    SessionResumeResponse,
    StartPublishedSessionRequest,
)

router = APIRouter(tags=["Interviews & Sessions"])


class IntegrityEventRequest(BaseModel):
    type: str = Field(..., pattern="^(tab_hidden|window_blur|copy|cut|paste|fullscreen_exit|large_paste|devtools_hint)$")
    meta: Optional[Dict[str, Any]] = None


# -----------------------------------------------------------------------------
# 1. PRACTICE SESSION CREATION
# -----------------------------------------------------------------------------

@router.post("/practice", response_model=SessionResponse)
async def create_practice_session(
    payload: PracticeSessionCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Launch an unlimited, not-time-based practice interview session (§7.3, §8.1).
    Validates domain, topics, difficulty, and question budget.
    Practice mode does NOT record proctoring integrity events.
    """
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can start practice sessions.")

    # Validate topics against standard catalogue
    valid_topics = DSA_TOPICS if payload.domain == "dsa" else WEB_TOPICS
    invalid_topics = [t for t in payload.topics if t not in valid_topics]
    if invalid_topics:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid topic(s): {', '.join(invalid_topics)}",
        )

    now = datetime.now(timezone.utc)
    session = InterviewSession(
        student_id=user.id,
        template_id=None,
        mode="practice",
        is_published=False,
        config={
            "domain": payload.domain,
            "topics": payload.topics,
            "difficulty": payload.difficulty,
            "seniority": payload.seniority,
            "question_budget": payload.question_budget,
        },
        status="created",
        started_at=now,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    return SessionResponse(
        id=str(session.id),
        student_id=str(session.student_id),
        template_id=None,
        mode=session.mode,
        status=session.status,
        config=session.config,
        started_at=session.started_at,
        ended_at=session.ended_at,
        can_resume=True,
        is_published=False,
        created_at=session.created_at,
    )


# -----------------------------------------------------------------------------
# 2. START PUBLISHED SESSION (EXACTLY ONE ATTEMPT & RACE CONDITION SAFE)
# -----------------------------------------------------------------------------

@router.post("/start-published", response_model=SessionResponse)
@router.post("/published/{template_id}", response_model=SessionResponse)
async def start_published_interview(
    template_id: Optional[uuid.UUID] = None,
    payload: Optional[StartPublishedSessionRequest] = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Start a published interview from the student's classroom template.
    SPEC §8.1: Exactly one attempt per (student, template).
    Enforced by DB partial unique index: uq_student_template_published_attempt.
    Handles concurrent double-clicks and race conditions gracefully.
    """
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can take published assessments.")

    target_template_id = template_id or (payload.template_id if payload else None)
    if not target_template_id:
        raise HTTPException(status_code=400, detail="Template ID is required.")

    # 1. Check template existence and status
    template_stmt = select(InterviewTemplate).where(InterviewTemplate.id == target_template_id)
    template = (await db.execute(template_stmt)).scalar_one_or_none()
    if not template or template.status != "published":
        raise HTTPException(status_code=404, detail="Published interview template not found.")

    # 2. Check student enrollment in classroom
    enrollment_stmt = select(Enrollment).where(
        Enrollment.classroom_id == template.classroom_id,
        Enrollment.student_id == user.id,
    )
    is_enrolled = (await db.execute(enrollment_stmt)).scalar_one_or_none()
    if not is_enrolled:
        raise HTTPException(status_code=403, detail="You are not enrolled in the classroom for this template.")

    # 3. Check availability window
    now = datetime.now(timezone.utc)
    if template.available_from and now < template.available_from:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assessment availability window has not opened yet.",
        )
    if template.available_until and now > template.available_until:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assessment availability window has closed.",
        )

    # 4. Check for existing published attempt
    existing_stmt = select(InterviewSession).where(
        InterviewSession.student_id == user.id,
        InterviewSession.template_id == target_template_id,
        InterviewSession.mode == "published",
    )
    existing_session = (await db.execute(existing_stmt)).scalar_one_or_none()

    if existing_session:
        # Check resume rules (§8.3)
        if existing_session.status in ("created", "in_progress"):
            return SessionResponse(
                id=str(existing_session.id),
                student_id=str(existing_session.student_id),
                template_id=str(existing_session.template_id),
                mode=existing_session.mode,
                status=existing_session.status,
                config=existing_session.config,
                started_at=existing_session.started_at,
                ended_at=existing_session.ended_at,
                can_resume=True,
                is_published=True,
                created_at=existing_session.created_at,
            )
        elif existing_session.status == "disconnected":
            disconnect_age = (now - (existing_session.updated_at or existing_session.created_at)).total_seconds()
            if disconnect_age <= 900:  # 15 minutes
                existing_session.status = "in_progress"
                await db.commit()
                return SessionResponse(
                    id=str(existing_session.id),
                    student_id=str(existing_session.student_id),
                    template_id=str(existing_session.template_id),
                    mode=existing_session.mode,
                    status=existing_session.status,
                    config=existing_session.config,
                    started_at=existing_session.started_at,
                    ended_at=existing_session.ended_at,
                    can_resume=True,
                    is_published=True,
                    created_at=existing_session.created_at,
                )
            else:
                existing_session.status = "abandoned"
                await db.commit()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Your single allowed attempt has expired (15-minute resume window passed).",
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Official published assessment already completed. Only one attempt is permitted.",
            )

    # 5. Create new published session (handling race conditions gracefully)
    session = InterviewSession(
        student_id=user.id,
        template_id=template.id,
        mode="published",
        is_published=True,
        config={
            "domain": template.domain,
            "topics": template.topics if isinstance(template.topics, list) else [],
            "difficulty": template.difficulty,
            "seniority": template.seniority,
            "question_budget": template.question_budget,
            "focus_notes": template.focus_notes,
        },
        status="in_progress",
        started_at=now,
    )
    db.add(session)

    try:
        await db.commit()
        await db.refresh(session)
    except IntegrityError:
        # Caught concurrent race condition (e.g., rapid double-click on start button)
        await db.rollback()
        concurrent_existing = (await db.execute(existing_stmt)).scalar_one_or_none()
        if concurrent_existing and concurrent_existing.status in ("created", "in_progress"):
            return SessionResponse(
                id=str(concurrent_existing.id),
                student_id=str(concurrent_existing.student_id),
                template_id=str(concurrent_existing.template_id),
                mode=concurrent_existing.mode,
                status=concurrent_existing.status,
                config=concurrent_existing.config,
                started_at=concurrent_existing.started_at,
                ended_at=concurrent_existing.ended_at,
                can_resume=True,
                is_published=True,
                created_at=concurrent_existing.created_at,
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate attempt detected: single published attempt limit enforced.",
        )

    return SessionResponse(
        id=str(session.id),
        student_id=str(session.student_id),
        template_id=str(session.template_id),
        mode=session.mode,
        status=session.status,
        config=session.config,
        started_at=session.started_at,
        ended_at=session.ended_at,
        can_resume=True,
        is_published=True,
        created_at=session.created_at,
    )


# -----------------------------------------------------------------------------
# 3. RESUME SESSION RULES (§8.1, §8.3, §21)
# -----------------------------------------------------------------------------

@router.post("/{session_id}/resume", response_model=SessionResumeResponse)
async def resume_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Resume an in-progress or disconnected interview session.
    SPEC §8.3: A published session can be resumed for up to 15 minutes after a disconnect;
    afterwards it is marked abandoned/finalised.
    Strict ownership: a student cannot resume another student's session.
    """
    if user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: only students can resume interview sessions.",
        )

    session = await db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    if session.student_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you cannot resume another student's session.",
        )

    if session.status in ("completed", "abandoned", "scoring"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Session has been finalized and cannot be resumed.",
        )

    now = datetime.now(timezone.utc)
    if session.status == "disconnected":
        disconnect_age = (now - (session.updated_at or session.created_at)).total_seconds()
        if disconnect_age > 900:  # 15 minutes
            session.status = "abandoned"
            session.ended_at = now
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resume window of 15 minutes has expired. This published attempt cannot be restarted.",
            )

    session.status = "in_progress"
    await db.commit()

    return SessionResumeResponse(
        session_id=str(session.id),
        status="in_progress",
        mode=session.mode,
        resumed=True,
    )


# -----------------------------------------------------------------------------
# 4. GET SESSION DETAILS (STRICT RBAC OWNERSHIP)
# -----------------------------------------------------------------------------

@router.get("/{session_id}")
async def get_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve interview session state and questions.
    Strict RBAC Isolation:
    - A student cannot read another student's session (403 Forbidden).
    - Faculty must be assigned to student's classroom slot (403 Forbidden).
    - Admin has read-only access.
    """
    session = await db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    if user.role == "student" and session.student_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: you cannot view another student's session.",
        )

    if user.role == "faculty":
        enrollment_stmt = select(Enrollment).where(Enrollment.student_id == session.student_id)
        enrollment = (await db.execute(enrollment_stmt)).scalar_one_or_none()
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

    questions_stmt = select(Question).where(Question.session_id == session_id).order_by(Question.idx)
    questions = (await db.execute(questions_stmt)).scalars().all()

    scorecard_stmt = select(Scorecard).where(Scorecard.session_id == session_id)
    scorecard = (await db.execute(scorecard_stmt)).scalar_one_or_none()

    return {
        "id": str(session.id),
        "student_id": str(session.student_id),
        "template_id": str(session.template_id) if session.template_id else None,
        "mode": session.mode,
        "status": session.status,
        "config": session.config,
        "started_at": session.started_at,
        "ended_at": session.ended_at,
        "questions": [
            {
                "id": str(q.id),
                "idx": q.idx,
                "kind": q.kind,
                "topic": q.topic,
                "difficulty": q.difficulty,
                "payload": q.payload,
            }
            for q in questions
        ],
        "scorecard": (
            {
                "id": str(scorecard.id),
                "overall_score": scorecard.scores.get("overall") if scorecard.scores else None,
                "overall_recommendation": scorecard.overall_recommendation,
                "scores": scorecard.scores,
                "summary": scorecard.summary,
            }
            if scorecard
            else None
        ),
    }


@router.get("/{session_id}/scorecard")
async def get_session_scorecard(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve comprehensive scorecard for a session.
    Enforces RBAC:
    - Student: can only view their own session scorecard (403 if other)
    - Faculty: can only view scorecards of students in classrooms where they hold a slot (403 if unassigned)
    - Admin: read-only access (logs audit entry)
    """
    session = await db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    if user.role == "student" and session.student_id != user.id:
        raise HTTPException(status_code=403, detail="Access denied: you cannot view another student's scorecard.")

    if user.role == "faculty":
        enr_stmt = select(Enrollment).where(Enrollment.student_id == session.student_id)
        enrollment = (await db.execute(enr_stmt)).scalar_one_or_none()
        if not enrollment:
            raise HTTPException(status_code=403, detail="Access denied: student has no classroom.")

        slot_stmt = select(ClassroomFaculty).where(
            ClassroomFaculty.classroom_id == enrollment.classroom_id,
            ClassroomFaculty.faculty_id == user.id,
        )
        has_slot = (await db.execute(slot_stmt)).scalar_one_or_none()
        if not has_slot:
            raise HTTPException(status_code=403, detail="Access denied: you do not instruct this student's classroom.")

    if user.role == "admin":
        from app.api.v1.admin import record_audit_log
        await record_audit_log(
            db,
            action="OBSERVE_SCORECARD",
            target=f"session:{session_id}",
            actor_id=user.id,
        )
        await db.commit()

    scorecard_stmt = select(Scorecard).where(Scorecard.session_id == session_id)
    scorecard = (await db.execute(scorecard_stmt)).scalar_one_or_none()
    if not scorecard:
        raise HTTPException(status_code=404, detail="Scorecard not yet generated for this session.")

    student = await db.get(User, session.student_id)
    turns_stmt = select(Turn).where(Turn.session_id == session_id).order_by(Turn.idx)
    turns = (await db.execute(turns_stmt)).scalars().all()

    return {
        "id": str(scorecard.id),
        "session_id": str(session.id),
        "mode": session.mode,
        "started_at": session.started_at,
        "ended_at": session.ended_at,
        "student": {
            "id": str(student.id) if student else str(session.student_id),
            "name": student.name if student else "Candidate",
            "usn": student.usn if student else "",
            "department": student.department if student else "",
            "year": student.year if student else None,
        },
        "config": session.config,
        "scores": scorecard.scores,
        "overall_recommendation": scorecard.overall_recommendation,
        "summary": scorecard.summary,
        "integrity_summary": scorecard.integrity_summary if session.mode == "published" else None,
        "model_info": scorecard.model_info,
        "generated_at": scorecard.generated_at,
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


# -----------------------------------------------------------------------------
# 5. INTEGRITY TELEMETRY
# -----------------------------------------------------------------------------


@router.post("/{session_id}/integrity")
async def record_integrity_event(
    session_id: uuid.UUID,
    payload: IntegrityEventRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Log client-side proctoring integrity event (tab switch, copy, paste).
    SPEC §8.1: In practice mode, integrity events are NOT recorded.
    """
    if user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: only candidate students can record session integrity telemetry.",
        )

    session = await db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    if session.student_id != user.id:
        raise HTTPException(status_code=403, detail="Access denied.")

    if session.mode != "published":
        return {"recorded": False, "reason": "Integrity monitoring disabled in practice mode."}

    event = IntegrityEvent(
        session_id=session_id,
        type=payload.type,
        meta=payload.meta,
    )
    db.add(event)
    await db.commit()
    return {"recorded": True, "type": event.type}
