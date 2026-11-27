import uuid
import pytest
from datetime import datetime, timezone
from sqlalchemy import select
from starlette.testclient import TestClient

from app.core import database as db_core
from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token
from app.main import app
from app.models.integrity import IntegrityEvent
from app.models.question import Question
from app.models.scorecard import Scorecard
from app.models.session import InterviewSession
from app.models.submission import Submission
from app.models.turn import Turn
from app.models.user import User
from app.services.interview.evaluator import (
    compute_weighted_overall,
    determine_recommendation,
    interview_evaluator,
    verify_evidence_quote,
)


def test_verify_evidence_quote():
    """Verify evidence quotes are strictly checked against transcript corpus."""
    corpus = "I used a hash map to achieve O(N) time complexity and handle duplicates."
    assert verify_evidence_quote("hash map to achieve", corpus) is True
    assert verify_evidence_quote("O(N) time complexity", corpus) is True
    assert verify_evidence_quote("fabricated quote not in transcript", corpus) is False
    assert verify_evidence_quote("", corpus) is False
    assert verify_evidence_quote("hi", corpus) is False  # Too short (< 3 chars)


def test_domain_weighting_dsa_vs_web():
    """Verify DSA and Web domain weighting differ per SPEC.md §12.1."""
    # Scores where problem_solving and complexity are high, but concept_knowledge is lower
    scores = {
        "problem_solving": 9.0,
        "code_quality": 8.0,
        "complexity_awareness": 9.0,
        "communication": 7.0,
        "concept_knowledge": 5.0,
    }
    dsa_overall = compute_weighted_overall("dsa", scores)
    web_overall = compute_weighted_overall("web", scores)
    dsa_rec = determine_recommendation(dsa_overall, total_hints=0, test_pass_rate=1.0)
    web_rec = determine_recommendation(web_overall, total_hints=0, test_pass_rate=1.0)

    # DSA weights problem_solving (30%), code_quality (35%), complexity (15%) more heavily
    assert dsa_overall > web_overall
    assert dsa_rec in ("Strong", "Good", "Borderline", "Needs Improvement")
    assert web_rec in ("Strong", "Good", "Borderline", "Needs Improvement")


@pytest.mark.asyncio
async def test_evaluator_generates_five_dimensions_and_recommendation(
    active_student: User,
):
    """Verify evaluator creates a complete Scorecard with 5 dimensions, strengths, and study suggestions."""
    async with AsyncSessionLocal() as db:
        sess_id = uuid.uuid4()
        q_id = uuid.uuid4()

        sess = InterviewSession(
            id=sess_id,
            student_id=active_student.id,
            mode="practice",
            status="scoring",
            config={"domain": "dsa", "topics": ["hashing"], "difficulty": "medium"},
            started_at=datetime.now(timezone.utc),
        )
        db.add(sess)

        # Add questions
        q = Question(
            id=q_id,
            session_id=sess_id,
            idx=1,
            kind="dsa_code",
            topic="hashing",
            difficulty="medium",
            payload={"statement": "Find two sum in array", "hints": ["Use a hash map"]},
            hints_used=0,
        )
        db.add(q)

        # Add candidate turn
        turn = Turn(
            session_id=sess_id,
            idx=1,
            speaker="candidate",
            text="I will iterate through nums and store complement in a hash map.",
            normalized_text="I will iterate through nums and store complement in a hash map.",
            language_detected="en",
            stt_confidence=0.95,
        )
        db.add(turn)

        # Add passing submission
        sub = Submission(
            session_id=sess_id,
            question_id=q_id,
            language="python",
            code="def two_sum(nums, target): return []",
            kind="submit",
            tests_passed=8,
            tests_total=8,
            result={"status": "passed"},
        )
        db.add(sub)
        await db.commit()

        # Run evaluation
        scorecard = await interview_evaluator.evaluate_session(sess_id)
        assert scorecard is not None
        assert scorecard.session_id == sess_id

        # Check dimensions
        expected_dims = [
            "problem_solving",
            "code_quality",
            "communication",
            "concept_knowledge",
            "complexity_awareness",
            "overall",
        ]
        for dim in expected_dims:
            assert dim in scorecard.scores
            val = scorecard.scores[dim]
            assert isinstance(val, (int, float))
            assert 0.0 <= val <= 10.0

        assert scorecard.overall_recommendation in (
            "Strong",
            "Good",
            "Borderline",
            "Needs Improvement",
        )
        assert "strengths" in scorecard.summary
        assert len(scorecard.summary["strengths"]) > 0
        assert "study_suggestions" in scorecard.summary
        assert len(scorecard.summary["study_suggestions"]) > 0

        # Verify session status is updated to completed
        await db.refresh(sess)
        assert sess.status == "completed"


@pytest.mark.asyncio
async def test_hint_dependent_failing_solution_cannot_be_strong(
    active_student: User,
):
    """
    SPEC §12.1 Invariant: A hint-dependent solution with failing tests cannot be 'Strong'.
    """
    async with AsyncSessionLocal() as db:
        sess_id = uuid.uuid4()
        q_id = uuid.uuid4()

        sess = InterviewSession(
            id=sess_id,
            student_id=active_student.id,
            mode="practice",
            status="scoring",
            config={"domain": "dsa", "topics": ["graphs"], "difficulty": "hard"},
            started_at=datetime.now(timezone.utc),
        )
        db.add(sess)

        # Add question with 2 hints used
        q = Question(
            id=q_id,
            session_id=sess_id,
            idx=1,
            kind="dsa_code",
            topic="graphs",
            difficulty="hard",
            payload={"statement": "Find shortest path"},
            hints_used=2,
        )
        db.add(q)

        # Add failing submission (e.g. 4/8 passed)
        sub = Submission(
            session_id=sess_id,
            question_id=q_id,
            language="python",
            code="def shortest_path(): pass",
            kind="submit",
            tests_passed=4,
            tests_total=8,
            result={"status": "failed"},
        )
        db.add(sub)
        await db.commit()

        scorecard = await interview_evaluator.evaluate_session(sess_id)
        assert scorecard is not None
        # Must NOT be Strong
        assert scorecard.overall_recommendation != "Strong"


@pytest.mark.asyncio
async def test_integrity_summary_in_published_mode(active_student: User):
    """
    SPEC §13: In published interviews, integrity events are aggregated into an integrity summary.
    """
    async with AsyncSessionLocal() as db:
        sess_id = uuid.uuid4()
        sess = InterviewSession(
            id=sess_id,
            student_id=active_student.id,
            mode="published",
            status="scoring",
            config={"domain": "dsa", "topics": ["dp"], "difficulty": "medium"},
            started_at=datetime.now(timezone.utc),
        )
        db.add(sess)

        # Add integrity events
        ev1 = IntegrityEvent(
            session_id=sess_id,
            type="tab_hidden",
            meta={"duration": 12.5},
            occurred_at=datetime.now(timezone.utc),
        )
        ev2 = IntegrityEvent(
            session_id=sess_id,
            type="large_paste",
            meta={"pasted_length": 250},
            occurred_at=datetime.now(timezone.utc),
        )
        db.add(ev1)
        db.add(ev2)
        await db.commit()

        scorecard = await interview_evaluator.evaluate_session(sess_id)
        assert scorecard is not None
        assert scorecard.integrity_summary is not None
        assert scorecard.integrity_summary["tab_switches"] >= 1
        assert scorecard.integrity_summary["large_pastes"] >= 1
        assert scorecard.integrity_summary["total_hidden_duration_s"] >= 12.0
        assert "tab switch" in scorecard.integrity_summary["wording"]


@pytest.mark.asyncio
async def test_websocket_end_interview_triggers_scoring_and_scorecard(db_session):
    """Verify WebSocket end_interview frame triggers scoring, generates scorecard, and returns scorecard_ready."""
    student_id = uuid.uuid4()
    user = User(
        id=student_id,
        role="student",
        usn=f"1MS{uuid.uuid4().hex[:6].upper()}",
        name="Test Evaluator Student",
        status="active",
    )
    db_session.add(user)
    sess_id = uuid.uuid4()
    sess = InterviewSession(
        id=sess_id,
        student_id=student_id,
        mode="practice",
        status="created",
        config={"domain": "dsa", "difficulty": "easy", "topics": ["hashing"]},
    )
    db_session.add(sess)
    await db_session.commit()

    token = create_access_token(str(student_id), "student")
    client = TestClient(app, cookies={"access_token": token})

    def receive_until_type(ws_conn, target_type: str, max_frames: int = 30):
        for _ in range(max_frames):
            frame = ws_conn.receive_json()
            if frame.get("type") == target_type:
                return frame
        raise AssertionError(f"Frame of type '{target_type}' not received within {max_frames} frames")

    with client.websocket_connect(f"/ws/interview/{sess_id}?token={token}") as ws:
        # Initial handshake
        receive_until_type(ws, "state")
        receive_until_type(ws, "open_editor")

        # Send end_interview
        ws.send_json({"type": "end_interview"})

        # Expect SCORING state
        scoring_frame = receive_until_type(ws, "state")
        assert scoring_frame["state"] == "SCORING"

        # Expect scorecard_ready frame
        ready_frame = receive_until_type(ws, "scorecard_ready")
        assert "scorecard_id" in ready_frame
        assert ready_frame.get("overall_recommendation") in (
            "Strong",
            "Good",
            "Borderline",
            "Needs Improvement",
        )
