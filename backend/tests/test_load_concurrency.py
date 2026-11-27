import asyncio
from datetime import datetime, timezone
import json
import time
import uuid
import pytest
from starlette.testclient import TestClient
from sqlalchemy import select

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token
from app.main import app
from app.models.session import InterviewSession
from app.models.user import User
from app.api.v1.websocket import active_sessions


def receive_until_type(ws_conn, target_type: str, max_frames: int = 30):
    for _ in range(max_frames):
        try:
            frame = ws_conn.receive_json()
            if frame.get("type") == target_type:
                return frame
        except Exception:
            break
    raise AssertionError(f"Frame of type '{target_type}' not received within {max_frames} frames")


@pytest.mark.asyncio
async def test_admission_control_waiting_room_and_admission(db_session):
    """
    SPEC.md §15: Admission control via MAX_CONCURRENT_INTERVIEWS.
    When capacity is reached, new candidate receives 'waiting_room' frame with queue position.
    When an active slot frees up, queued candidate is admitted automatically.
    """
    orig_max = settings.MAX_CONCURRENT_INTERVIEWS
    settings.MAX_CONCURRENT_INTERVIEWS = 2
    active_sessions.clear()

    try:
        # Create 3 students & 3 sessions
        users = []
        sessions = []
        for i in range(3):
            u_id = uuid.uuid4()
            u = User(
                id=u_id,
                usn=f"1MS{uuid.uuid4().hex[:6].upper()}",
                email=f"load_student_{i}_{u_id.hex[:6]}@college.edu",
                name=f"Load Student {i}",
                role="student",
                status="active",
                password_hash="hashed_pw",
            )
            s_id = uuid.uuid4()
            s = InterviewSession(
                id=s_id,
                student_id=u_id,
                mode="published",
                status="created",
                config={"domain": "dsa", "difficulty": "medium", "topics": ["arrays"]},
                started_at=datetime.now(timezone.utc),
            )
            users.append(u)
            sessions.append(s)
            db_session.add(u)
            db_session.add(s)
        await db_session.commit()

        token1 = create_access_token(str(users[0].id), "student")
        token2 = create_access_token(str(users[1].id), "student")
        token3 = create_access_token(str(users[2].id), "student")

        client1 = TestClient(app, cookies={"access_token": token1})
        client2 = TestClient(app, cookies={"access_token": token2})
        client3 = TestClient(app, cookies={"access_token": token3})

        # Connect session 1 and 2 - both admitted
        with client1.websocket_connect(f"/ws/interview/{sessions[0].id}") as ws1:
            state1 = receive_until_type(ws1, "state")
            assert state1["state"] in ("INTRO", "ASKING")
            assert len(active_sessions) >= 1

            with client2.websocket_connect(f"/ws/interview/{sessions[1].id}") as ws2:
                state2 = receive_until_type(ws2, "state")
                assert state2["state"] in ("INTRO", "ASKING")
                assert len(active_sessions) == 2

                # Connect session 3 while capacity is 2 -> receives waiting room!
                # We test that the first message sent is waiting_room
                with client3.websocket_connect(f"/ws/interview/{sessions[2].id}") as ws3:
                    frame = ws3.receive_json()
                    assert frame.get("type") == "waiting_room"
                    assert frame.get("position") == 1
                    assert "occupied" in frame.get("message", "").lower()

                    # Now close ws1 to free up a slot
                    ws1.close()

                    # ws3 should detect slot freed and receive state frame!
                    state3 = receive_until_type(ws3, "state", max_frames=20)
                    assert state3["state"] in ("INTRO", "ASKING")
                    ws3.close()

                ws2.close()

    finally:
        settings.MAX_CONCURRENT_INTERVIEWS = orig_max
        active_sessions.clear()


@pytest.mark.asyncio
async def test_waiting_room_capacity_exceeded_timeout(db_session):
    """
    SPEC.md §15: If all slots remain occupied and waiting room timeout expires,
    the connection is rejected with CAPACITY_EXCEEDED error.
    """
    orig_max = settings.MAX_CONCURRENT_INTERVIEWS
    settings.MAX_CONCURRENT_INTERVIEWS = 1
    active_sessions.clear()

    try:
        # User 1 and session 1
        u1_id = uuid.uuid4()
        u1 = User(
            id=u1_id,
            usn=f"1MS{uuid.uuid4().hex[:6].upper()}",
            email=f"cap_user1_{u1_id.hex[:6]}@college.edu",
            name="Cap User 1",
            role="student",
            status="active",
            password_hash="pw",
        )
        s1 = InterviewSession(
            id=uuid.uuid4(),
            student_id=u1_id,
            mode="published",
            status="created",
            config={"domain": "dsa"},
            started_at=datetime.now(timezone.utc),
        )
        # User 2 and session 2
        u2_id = uuid.uuid4()
        u2 = User(
            id=u2_id,
            usn=f"1MS{uuid.uuid4().hex[:6].upper()}",
            email=f"cap_user2_{u2_id.hex[:6]}@college.edu",
            name="Cap User 2",
            role="student",
            status="active",
            password_hash="pw",
        )
        s2 = InterviewSession(
            id=uuid.uuid4(),
            student_id=u2_id,
            mode="published",
            status="created",
            config={"domain": "dsa"},
            started_at=datetime.now(timezone.utc),
        )
        db_session.add_all([u1, s1, u2, s2])
        await db_session.commit()

        token1 = create_access_token(str(u1.id), "student")
        token2 = create_access_token(str(u2.id), "student")
        client1 = TestClient(app, cookies={"access_token": token1})
        client2 = TestClient(app, cookies={"access_token": token2})

        with client1.websocket_connect(f"/ws/interview/{s1.id}") as ws1:
            receive_until_type(ws1, "state")
            # Active sessions has 1 (max capacity)

            with client2.websocket_connect(f"/ws/interview/{s2.id}") as ws2:
                # First frame is waiting_room
                f1 = ws2.receive_json()
                assert f1.get("type") == "waiting_room"

                # Wait for timeout (3 seconds in websocket.py)
                err_frame = receive_until_type(ws2, "error", max_frames=10)
                assert err_frame.get("code") == "CAPACITY_EXCEEDED"
                assert "capacity limit reached" in err_frame.get("message", "").lower()

            ws1.close()

    finally:
        settings.MAX_CONCURRENT_INTERVIEWS = orig_max
        active_sessions.clear()


@pytest.mark.asyncio
async def test_concurrent_load_simulation(db_session):
    """
    Simulate N concurrent mock interview interactions and measure latency & throughput.
    Ensures no database deadlocks, state leakage, or crashes under concurrent load.
    """
    num_sessions = 8
    orig_max = settings.MAX_CONCURRENT_INTERVIEWS
    settings.MAX_CONCURRENT_INTERVIEWS = 15
    active_sessions.clear()

    try:
        users = []
        sessions = []
        for i in range(num_sessions):
            uid = uuid.uuid4()
            sid = uuid.uuid4()
            u = User(
                id=uid,
                usn=f"1MS{uuid.uuid4().hex[:6].upper()}",
                email=f"load_user_{i}_{uid.hex[:4]}@college.edu",
                name=f"Load User {i}",
                role="student",
                status="active",
                password_hash="pw",
            )
            s = InterviewSession(
                id=sid,
                student_id=uid,
                mode="published",
                status="created",
                config={"domain": "dsa", "topics": ["arrays"]},
                started_at=datetime.now(timezone.utc),
            )
            users.append(u)
            sessions.append(s)
            db_session.add_all([u, s])
        await db_session.commit()

        start_time = time.time()

        # Run concurrent interview executions
        def run_single_interview(user, session):
            token = create_access_token(str(user.id), "student")
            client = TestClient(app, cookies={"access_token": token})
            with client.websocket_connect(f"/ws/interview/{session.id}") as ws:
                receive_until_type(ws, "state")
                editor_frame = receive_until_type(ws, "open_editor")
                q_id = editor_frame["question_id"]
                receive_until_type(ws, "caption")

                # Submit code
                ws.send_json({
                    "type": "code_run",
                    "question_id": q_id,
                    "code": "def solution(nums):\n    return sum(nums)",
                    "language": "python",
                    "stdin": "",
                })
                # Receive run results
                receive_until_type(ws, "run_result")

                # Submit final code
                ws.send_json({
                    "type": "code_submit",
                    "question_id": q_id,
                    "code": "def solution(nums):\n    return sum(nums)",
                    "language": "python",
                })
                receive_until_type(ws, "submit_result")

                # End interview
                ws.send_json({"type": "end_interview"})
                # Must receive scorecard_ready frame
                receive_until_type(ws, "scorecard_ready")
                ws.close()

        # Run synchronously in threads / executor to simulate concurrent client connections
        loop = asyncio.get_event_loop()
        tasks = [
            loop.run_in_executor(None, run_single_interview, users[i], sessions[i])
            for i in range(num_sessions)
        ]
        await asyncio.gather(*tasks)

        elapsed = time.time() - start_time
        throughput = num_sessions / elapsed
        print(f"\n[LOAD TEST RESULT] Completed {num_sessions} concurrent mock interviews in {elapsed:.2f}s ({throughput:.2f} interviews/sec)")

        # Verify all sessions transitioned to completed and scorecards generated
        async with AsyncSessionLocal() as db:
            for s in sessions:
                db_s = (await db.execute(select(InterviewSession).where(InterviewSession.id == s.id))).scalar_one()
                assert db_s.status == "completed"

    finally:
        settings.MAX_CONCURRENT_INTERVIEWS = orig_max
        active_sessions.clear()
