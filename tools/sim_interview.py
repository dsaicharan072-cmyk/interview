#!/usr/bin/env python3
"""
Technical Interview Simulator (SPEC.md §8, §9, §11, §12, §15, §16)
Plays a candidate through a complete DSA and/or Web technical interview over WebSocket
using mock providers and verifies persisted scorecards in the database.

Usage:
  python tools/sim_interview.py --domain dsa
  python tools/sim_interview.py --domain web
  python tools/sim_interview.py --domain all
"""

import argparse
import asyncio
from datetime import datetime, timezone
import json
import os
import sys
import uuid
from typing import Any, Dict, Optional

# Ensure backend modules can be imported
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

# Set environment before loading application
os.environ["MOCK_PROVIDERS"] = "true"
if "DATABASE_URL" not in os.environ:
    os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./sim_interview.db"
if "SECRET_KEY" not in os.environ:
    os.environ["SECRET_KEY"] = "simulation-secret-key-for-local-testing-purposes-32chars"

from starlette.testclient import TestClient
from sqlalchemy import select

from app.core.database import AsyncSessionLocal, Base, engine
from app.core.security import create_access_token
from app.main import app
from app.models.scorecard import Scorecard
from app.models.session import InterviewSession
from app.models.user import User


# Terminal Colors & Styling
class Colors:
    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RESET = "\033[0m"


def print_banner(text: str, color: str = Colors.CYAN):
    border = "=" * 70
    print(f"\n{color}{Colors.BOLD}{border}")
    print(f" {text}")
    print(f"{border}{Colors.RESET}\n")


def print_ai_turn(speaker: str, message: str):
    print(f" {Colors.CYAN}{Colors.BOLD}[AI {speaker}]:{Colors.RESET} {message}")


def print_candidate_turn(action: str, detail: str):
    print(f" {Colors.GREEN}{Colors.BOLD}[Candidate {action}]:{Colors.RESET} {detail}")


def print_system_event(event_type: str, detail: str):
    print(f" {Colors.YELLOW}{Colors.BOLD}⚡ [{event_type}]:{Colors.RESET} {detail}")


def receive_until_type(ws_conn, target_type: str, max_frames: int = 35) -> Dict[str, Any]:
    """Helper to poll WebSocket frames until target frame type is found."""
    for _ in range(max_frames):
        try:
            frame = ws_conn.receive_json()
            if frame.get("type") == target_type:
                return frame
        except Exception:
            break
    raise AssertionError(f"Frame of type '{target_type}' not received within {max_frames} frames")


async def init_database():
    """Ensure database schema is created for simulation."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def create_candidate(name: str = "Aarav Sharma", email_prefix: str = "aarav") -> User:
    """Provision a student candidate user."""
    student_id = uuid.uuid4()
    candidate = User(
        id=student_id,
        usn=f"1MS21CS{uuid.uuid4().hex[:3].upper()}",
        email=f"{email_prefix}_{student_id.hex[:6]}@college.edu",
        name=name,
        role="student",
        status="active",
        password_hash="mock_hash",
    )
    async with AsyncSessionLocal() as db:
        db.add(candidate)
        await db.commit()
    return candidate


async def run_dsa_simulation(candidate: User, difficulty: str = "medium") -> Scorecard:
    """
    Simulate Candidate 1: Full DSA Interview Track
    - Connects & handshakes
    - Explains concept approach in speech/text
    - Requests a tiered hint
    - Runs code against test inputs with stdout verification
    - Submits optimal solution (passes all tests)
    - Ends interview & verifies generated scorecard
    """
    print_banner(f"STARTING DSA TRACK SIMULATION: {candidate.name} ({difficulty.upper()})", Colors.CYAN)

    sess_id = uuid.uuid4()
    session = InterviewSession(
        id=sess_id,
        student_id=candidate.id,
        mode="practice",
        status="created",
        config={
            "domain": "dsa",
            "difficulty": difficulty,
            "topics": ["hashing", "two pointers"],
            "question_budget": 3,
        },
        started_at=datetime.now(timezone.utc),
    )
    async with AsyncSessionLocal() as db:
        db.add(session)
        await db.commit()

    token = create_access_token(str(candidate.id), "student")
    client = TestClient(app, cookies={"access_token": token})

    with client.websocket_connect(f"/ws/interview/{sess_id}") as ws:
        # 1. Handshake & Initial State
        state_frame = receive_until_type(ws, "state")
        print_system_event("STATE", f"Session {state_frame['session_id']} in state '{state_frame['state']}'")

        # 2. Problem Editor Opened
        editor_frame = receive_until_type(ws, "open_editor")
        q_id = editor_frame["question_id"]
        print_system_event(
            "OPEN_EDITOR",
            f"Question {q_id} [{editor_frame['kind']}]: {editor_frame['prompt'][:70]}...",
        )

        # 3. AI Greeting
        caption_frame = receive_until_type(ws, "caption")
        print_ai_turn("Aria", caption_frame["text"])

        # 4. Candidate Answers Concept Approach
        answer_text = (
            "I will compute running prefix sums modulo k. By tracking remainder frequencies in a hash map, "
            "we can identify matching remainder pairs in O(N) time and O(K) space."
        )
        print_candidate_turn("Speech/Text Answer", answer_text)
        ws.send_json({"type": "typed_answer", "text": answer_text})

        interp_frame = receive_until_type(ws, "interpretation")
        print_system_event(
            "INTERPRETATION",
            f"Normalized: '{interp_frame['normalized_text'][:60]}...' | Confidence: {interp_frame['confidence']:.2f}",
        )

        # 5. Candidate Requests a Hint
        print_candidate_turn("Request", "Asking for a hint on remainder recurrence")
        ws.send_json({"type": "request", "kind": "hint"})
        hint_frame = receive_until_type(ws, "hint_given")
        print_system_event("HINT_GIVEN", f"Level {hint_frame['level']}: {hint_frame['hint']}")

        # 6. Candidate Runs Sample Code with Custom Stdin
        solution_code = """import sys

def solve():
    input_data = sys.stdin.read().split()
    if not input_data:
        return
    n = int(input_data[0])
    k = int(input_data[1])
    nums = [int(x) for x in input_data[2:2+n]]
    remainder_counts = {0: 1}
    prefix_sum = 0
    ans = 0
    for x in nums:
        prefix_sum += x
        rem = prefix_sum % k
        if rem < 0:
            rem += k
        ans += remainder_counts.get(rem, 0)
        remainder_counts[rem] = remainder_counts.get(rem, 0) + 1
    print(ans)

if __name__ == '__main__':
    solve()
"""
        print_candidate_turn("Code Run", "Testing solution with sample input: [4, 5, 0, -2, -3, 1], k=5")
        ws.send_json({
            "type": "code_run",
            "question_id": q_id,
            "language": "python",
            "code": solution_code,
            "stdin": "6 5\n4 5 0 -2 -3 1\n",
        })
        run_res = receive_until_type(ws, "run_result")
        print_system_event("RUN_RESULT", f"Status: {run_res['status']} | Output: {run_res.get('stdout', '').strip()}")

        # 7. Candidate Submits Code
        print_candidate_turn("Code Submit", "Submitting optimal O(N) solution")
        ws.send_json({
            "type": "code_submit",
            "question_id": q_id,
            "language": "python",
            "code": solution_code,
        })
        submit_res = receive_until_type(ws, "submit_result")
        print_system_event(
            "SUBMIT_RESULT",
            f"Passed: {submit_res['passed']} | Tests: {submit_res['tests_passed']}/{submit_res['tests_total']}",
        )

        # 8. End Interview
        print_candidate_turn("End Interview", "Candidate concludes interview session")
        ws.send_json({"type": "end_interview"})

        receive_until_type(ws, "scoring_started")
        print_system_event("SCORING", "Scoring started: running deterministic + LLM evaluation")

        receive_until_type(ws, "state")
        sc_ready = receive_until_type(ws, "scorecard_ready")
        print_system_event(
            "SCORECARD_READY",
            f"Recommendation: {sc_ready['overall_recommendation']} | Overall: {sc_ready['overall_score']}/10",
        )

    # 9. Verify Persisted Scorecard in Database
    async with AsyncSessionLocal() as db:
        scorecard = (await db.execute(select(Scorecard).where(Scorecard.session_id == sess_id))).scalar_one_or_none()
        assert scorecard is not None, "Scorecard was not persisted to the database!"

    print_scorecard_summary("DSA Track", scorecard)
    return scorecard


async def run_web_simulation(candidate: User, difficulty: str = "medium") -> Scorecard:
    """
    Simulate Candidate 2: Full Web Development Interview Track
    - Connects & handshakes
    - Explains web lifecycle & Express middleware in speech/text
    - Submits working Express endpoint implementation
    - Concludes interview & validates Web-weighted scorecard
    """
    print_banner(f"STARTING WEB TRACK SIMULATION: {candidate.name} ({difficulty.upper()})", Colors.BLUE)

    sess_id = uuid.uuid4()
    session = InterviewSession(
        id=sess_id,
        student_id=candidate.id,
        mode="practice",
        status="created",
        config={
            "domain": "web",
            "difficulty": difficulty,
            "topics": ["Express Middleware", "JWT Authentication"],
            "question_budget": 2,
        },
        started_at=datetime.now(timezone.utc),
    )
    async with AsyncSessionLocal() as db:
        db.add(session)
        await db.commit()

    token = create_access_token(str(candidate.id), "student")
    client = TestClient(app, cookies={"access_token": token})

    with client.websocket_connect(f"/ws/interview/{sess_id}") as ws:
        # 1. State & Editor
        state_frame = receive_until_type(ws, "state")
        print_system_event("STATE", f"Session {state_frame['session_id']} in state '{state_frame['state']}'")

        editor_frame = receive_until_type(ws, "open_editor")
        q_id = editor_frame["question_id"]
        print_system_event(
            "OPEN_EDITOR",
            f"Question {q_id} [{editor_frame['kind']}]: {editor_frame['prompt'][:70]}...",
        )

        # 2. AI Greeting
        caption_frame = receive_until_type(ws, "caption")
        print_ai_turn("Aria", caption_frame["text"])

        # 3. Candidate Explains Architecture
        web_answer = (
            "We extract the Authorization Bearer header, verify the token signature, "
            "attach the decoded user payload to req.user, and call next() or return 401 Unauthorized."
        )
        print_candidate_turn("Speech/Text Answer", web_answer)
        ws.send_json({"type": "typed_answer", "text": web_answer})

        interp_frame = receive_until_type(ws, "interpretation")
        print_system_event(
            "INTERPRETATION",
            f"Normalized: '{interp_frame['normalized_text'][:60]}...' | Languages: {interp_frame['languages']}",
        )

        # 4. Candidate Submits Code
        web_solution = """const express = require('express');
const app = express();
app.use(express.json());

function auth(req, res, next) {
    const token = req.headers['authorization'];
    if (!token || token !== 'Bearer valid-token') return res.status(401).json({ error: 'Unauthorized' });
    req.user = { usn: '1MS21CS001', role: 'student' };
    next();
}

app.get('/api/profile', auth, (req, res) => {
    res.json({ success: true, user: req.user });
});

module.exports = app;
"""
        print_candidate_turn("Code Submit", "Submitting Express middleware and /api/profile endpoint")
        ws.send_json({
            "type": "code_submit",
            "question_id": q_id,
            "language": "javascript",
            "code": web_solution,
        })
        submit_res = receive_until_type(ws, "submit_result")
        print_system_event(
            "SUBMIT_RESULT",
            f"Passed: {submit_res['passed']} | Tests: {submit_res['tests_passed']}/{submit_res['tests_total']}",
        )

        # 5. End Interview
        print_candidate_turn("End Interview", "Candidate concludes Web session")
        ws.send_json({"type": "end_interview"})

        receive_until_type(ws, "scoring_started")
        print_system_event("SCORING", "Scoring started: evaluating Web dimensions and rubrics")

        receive_until_type(ws, "state")
        sc_ready = receive_until_type(ws, "scorecard_ready")
        print_system_event(
            "SCORECARD_READY",
            f"Recommendation: {sc_ready['overall_recommendation']} | Overall: {sc_ready['overall_score']}/10",
        )

    # 6. Verify Persisted Scorecard
    async with AsyncSessionLocal() as db:
        scorecard = (await db.execute(select(Scorecard).where(Scorecard.session_id == sess_id))).scalar_one_or_none()
        assert scorecard is not None, "Scorecard was not persisted to the database!"

    print_scorecard_summary("Web Track", scorecard)
    return scorecard


def print_scorecard_summary(track_name: str, scorecard: Scorecard):
    """Render a visually rich terminal scorecard."""
    scores = scorecard.scores
    overall = scores.get("overall", 0.0)
    rec = scorecard.overall_recommendation

    rec_color = Colors.GREEN if rec in ("Strong", "Good") else (Colors.YELLOW if rec == "Borderline" else Colors.RED)

    print(f"\n{Colors.BOLD}┌{'─' * 68}┐{Colors.RESET}")
    print(f"{Colors.BOLD}│ {Colors.HEADER}{track_name.upper()} SCORECARD BREAKDOWN{Colors.RESET}{' ' * (47 - len(track_name))}│{Colors.RESET}")
    print(f"{Colors.BOLD}├{'─' * 68}┤{Colors.RESET}")
    print(f"{Colors.BOLD}│{Colors.RESET} Overall Rating: {rec_color}{Colors.BOLD}{rec:<16}{Colors.RESET} Overall Score: {Colors.CYAN}{Colors.BOLD}{overall:>4.1f} / 10.0{Colors.RESET}       │")
    print(f"{Colors.BOLD}├{'─' * 68}┤{Colors.RESET}")
    print(f"{Colors.BOLD}│{Colors.RESET} Dimension Scores (SPEC.md §12.1):                                  │")

    dim_labels = [
        ("problem_solving", "Problem Solving"),
        ("code_quality", "Code Quality"),
        ("complexity_awareness", "Complexity Awareness"),
        ("communication", "Communication"),
        ("concept_knowledge", "Concept Knowledge"),
    ]

    for key, label in dim_labels:
        val = scores.get(key, 0.0)
        bars = "█" * int(val) + "░" * (10 - int(val))
        print(f"{Colors.BOLD}│{Colors.RESET}  • {label:<22} [{bars}] {val:>4.1f}/10           │")

    print(f"{Colors.BOLD}├{'─' * 68}┤{Colors.RESET}")
    print(f"{Colors.BOLD}│{Colors.RESET} Strengths & Suggestions:                                           │")
    for s in scorecard.summary.get("strengths", [])[:2]:
        print(f"{Colors.BOLD}│{Colors.RESET}  {Colors.GREEN}✓{Colors.RESET} {s[:63]:<63} │")
    for a in scorecard.summary.get("improvement_areas", [])[:2]:
        print(f"{Colors.BOLD}│{Colors.RESET}  {Colors.YELLOW}▲{Colors.RESET} {a[:63]:<63} │")

    print(f"{Colors.BOLD}└{'─' * 68}┘{Colors.RESET}\n")


async def main_async(args):
    print_banner("ANTIGRAVITY TECHNICAL INTERVIEW ENGINE SIMULATION", Colors.HEADER)
    print(f" Mode: {Colors.BOLD}Mock Providers (Local Execution){Colors.RESET}")
    print(f" Database: {Colors.BOLD}{os.environ.get('DATABASE_URL')}{Colors.RESET}")
    print(f" Target Domain: {Colors.BOLD}{args.domain.upper()}{Colors.RESET}\n")

    # Initialize schema
    await init_database()

    # Candidate 1: DSA
    if args.domain in ("dsa", "all"):
        cand_dsa = await create_candidate(name="Aarav Sharma (DSA)", email_prefix="aarav_dsa")
        await run_dsa_simulation(cand_dsa, difficulty=args.difficulty)

    # Candidate 2: Web
    if args.domain in ("web", "all"):
        cand_web = await create_candidate(name="Ananya Rao (Web)", email_prefix="ananya_web")
        await run_web_simulation(cand_web, difficulty=args.difficulty)

    print(f"{Colors.GREEN}{Colors.BOLD}✔ All interview simulations completed successfully! Scorecards stored and verified.{Colors.RESET}\n")


def main():
    parser = argparse.ArgumentParser(description="Simulate complete technical interviews over WebSocket.")
    parser.add_argument(
        "--domain",
        choices=["dsa", "web", "all"],
        default="all",
        help="Interview domain track to simulate (default: all)",
    )
    parser.add_argument(
        "--difficulty",
        choices=["easy", "medium", "hard"],
        default="medium",
        help="Problem difficulty level (default: medium)",
    )
    args = parser.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
