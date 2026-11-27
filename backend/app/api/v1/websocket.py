import asyncio
import base64
from datetime import datetime, timezone
import json
import logging
import uuid
from typing import Dict, Optional, Set
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status
try:
    from starlette.websockets import WebSocketDisconnected
    DisconnectExceptions = (WebSocketDisconnect, WebSocketDisconnected)
except ImportError:
    DisconnectExceptions = (WebSocketDisconnect,)
from pydantic import ValidationError
from sqlalchemy import select, update

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.security import decode_access_token
from app.models.session import InterviewSession
from app.models.user import User
from app.schemas.websocket import (
    WSInboundCodeRun,
    WSInboundCodeSnapshot,
    WSInboundCodeSubmit,
    WSInboundHello,
    WSInboundIntegrityEvent,
    WSInboundRequest,
    WSInboundTypedAnswer,
    WSInboundUtterance,
    WSOutboundClarify,
    WSOutboundError,
    WSOutboundOpenEditor,
    WSOutboundState,
)
from app.services.interview.interpretation import DecisionAction, DecisionResult
from app.services.interview.orchestrator import InterviewOrchestrator

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])

# Concurrency tracker for Admission Control (SPEC §15)
active_sessions: Set[uuid.UUID] = set()
MAX_FRAME_SIZE_BYTES = 1024 * 1024  # 1 MB


async def authenticate_ws(websocket: WebSocket) -> Optional[User]:
    """Authenticate WebSocket connection via cookie or token query parameter."""
    token = websocket.cookies.get("access_token")
    if not token:
        token = websocket.query_params.get("token")

    if not token:
        logger.warning(
            f"authenticate_ws rejected: no token. Cookies received: {list(websocket.cookies.keys())}, "
            f"Headers: {dict(websocket.headers)}"
        )
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None

    payload = decode_access_token(token)
    if not payload:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None

    user_id = payload.get("sub")
    if not user_id:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None

    try:
        user_uuid = uuid.UUID(str(user_id))
        async with AsyncSessionLocal() as db:
            user = (await db.execute(select(User).where(User.id == user_uuid))).scalar_one_or_none()
            if not user or user.status != "active":
                await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                return None
            return user
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return None


@router.websocket("/ws/interview/{session_id}")
async def websocket_interview_endpoint(
    websocket: WebSocket,
    session_id: uuid.UUID,
):
    """
    Bi-directional interview conduction WebSocket endpoint (SPEC.md §8.5).
    Features:
    - Cookie-based authentication + session ownership check
    - Admission control and waiting room (MAX_CONCURRENT_INTERVIEWS)
    - 15-minute resume window for published sessions
    - Strict Pydantic message validation & frame size caps
    - Heartbeat (ping/pong), speech barge-in, tiered hints, code discussions
    - End-of-interview scoring and scorecard delivery
    """
    await websocket.accept()

    user = await authenticate_ws(websocket)
    if not user:
        return

    # Helper callback to send frames
    is_disconnected = False

    async def send_frame(data: dict):
        if is_disconnected:
            return
        try:
            await websocket.send_json(data)
        except Exception as e:
            logger.warning(f"Error sending WebSocket frame ({type(e).__name__}): {repr(e)}")

    # Admission Control check (SPEC §15)
    is_resuming = session_id in active_sessions
    if not is_resuming and len(active_sessions) >= settings.MAX_CONCURRENT_INTERVIEWS:
        queue_pos = len(active_sessions) - settings.MAX_CONCURRENT_INTERVIEWS + 1
        await send_frame({
            "type": "waiting_room",
            "position": queue_pos,
            "message": "All interview slots are currently occupied. You are in queue.",
        })
        # Wait up to 3 seconds for a slot to free
        for _ in range(15):
            await asyncio.sleep(0.2)
            if len(active_sessions) < settings.MAX_CONCURRENT_INTERVIEWS:
                break
        else:
            await send_frame(
                WSOutboundError(
                    code="CAPACITY_EXCEEDED",
                    message="Interview capacity limit reached. Please try again shortly.",
                    recoverable=False,
                ).model_dump()
            )
            await websocket.close()
            return

    active_sessions.add(session_id)
    orchestrator: Optional[InterviewOrchestrator] = None
    welcome_task: Optional[asyncio.Task] = None

    try:
        async with AsyncSessionLocal() as db:
            # 1. Authorize session ownership
            stmt = select(InterviewSession).where(InterviewSession.id == session_id)
            session = (await db.execute(stmt)).scalar_one_or_none()

            if not session:
                await send_frame(
                    WSOutboundError(code="SESSION_NOT_FOUND", message="Session not found", recoverable=False).model_dump()
                )
                await websocket.close()
                return

            if session.student_id != user.id and user.role != "admin":
                await send_frame(
                    WSOutboundError(code="FORBIDDEN", message="Unauthorized session access", recoverable=False).model_dump()
                )
                await websocket.close()
                return

            if session.status in ("completed", "abandoned"):
                await send_frame(
                    WSOutboundError(code="SESSION_CLOSED", message="This interview session is already finalized", recoverable=False).model_dump()
                )
                await websocket.close()
                return

            # Disconnect / Resume Window Validation (SPEC §8.3: 15-minute window for published)
            if session.mode == "published" and session.status == "disconnected":
                now = datetime.now(timezone.utc)
                ref_time = session.updated_at or session.started_at or now
                if ref_time.tzinfo is None:
                    ref_time = ref_time.replace(tzinfo=timezone.utc)
                if (now - ref_time).total_seconds() > 15 * 60:
                    session.status = "abandoned"
                    await db.commit()
                    await send_frame(
                        WSOutboundError(
                            code="SESSION_EXPIRED",
                            message="15-minute resume window has expired for this published interview.",
                            recoverable=False,
                        ).model_dump()
                    )
                    await websocket.close()
                    return

        # 2. Instantiate Orchestrator
        orchestrator = InterviewOrchestrator(session_id=session_id)
        await orchestrator.initialize()

        # Send initial state
        await send_frame(
            WSOutboundState(state=orchestrator.current_state, session_id=str(session_id)).model_dump()
        )

        # Open editor for active question
        curr_q = orchestrator.get_current_question()
        if curr_q:
            payload = curr_q.payload
            await send_frame(
                WSOutboundOpenEditor(
                    question_id=str(curr_q.id),
                    kind=curr_q.kind,
                    prompt=payload.get("statement", ""),
                    title=payload.get("title"),
                    starter_code=payload.get("starter_code", {}),
                    visible_tests=payload.get("visible_tests", []),
                    constraints=payload.get("constraints"),
                    input_format=payload.get("input_format"),
                    output_format=payload.get("output_format"),
                ).model_dump()
            )

            # Send greeting utterance if new session
            if orchestrator.current_state == "INTRO":
                title = payload.get("title", curr_q.topic.title())
                stmt_text = payload.get("statement", "")
                summary = stmt_text.split("\n\n")[0] if "\n\n" in stmt_text else stmt_text
                if len(summary) > 220:
                    summary = summary[:220].rsplit(".", 1)[0] + "."

                welcome_msg = (
                    f"Hello! I am {settings.INTERVIEWER_NAME}, your AI technical interviewer today. "
                    f"Let's dive into our first problem: '{title}'. {summary} "
                    "I have opened the problem statement and code editor on your screen. "
                    "To start off, could you explain your approach and how you plan to solve this?"
                )
                welcome_task = asyncio.create_task(orchestrator.stream_ai_response(welcome_msg, send_frame))

        # 3. Main Message Loop
        message_history = []
        while True:
                # Check safety cap (SPEC §8.6)
                if orchestrator.is_safety_cap_exceeded():
                    await send_frame(
                        WSOutboundCaption(
                            speaker="ai",
                            text="We have reached the maximum time limit for this session. Let us wrap up and evaluate your work.",
                            final=True,
                        ).model_dump()
                    )
                    scorecard = await orchestrator.evaluate_and_complete_session()
                    await send_frame(WSOutboundState(state="COMPLETED", session_id=str(session_id)).model_dump())
                    await send_frame({
                        "type": "scorecard_ready",
                        "scorecard_id": str(scorecard.id),
                        "overall_recommendation": scorecard.overall_recommendation,
                        "overall_score": scorecard.scores.get("overall"),
                    })
                    break

                message = await websocket.receive()
                if message.get("type") == "websocket.disconnect":
                    raise WebSocketDisconnect(code=message.get("code", 1000))

                # Rate limiting & flooding protection (SPEC §16)
                now_t = asyncio.get_event_loop().time()
                message_history = [t for t in message_history if now_t - t < 5.0]
                if len(message_history) >= 40:
                    await send_frame(
                        WSOutboundError(code="RATE_LIMIT_EXCEEDED", message="Message flooding detected. Rate limit exceeded.", recoverable=False).model_dump()
                    )
                    await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
                    break
                message_history.append(now_t)

                # Frame size check (SPEC §16: 64 KB text cap, 2 MB audio cap)
                if "bytes" in message and message["bytes"]:
                    if len(message["bytes"]) > 2 * 1024 * 1024:
                        await send_frame(
                            WSOutboundError(code="FRAME_TOO_LARGE", message="Audio buffer exceeded 2 MB limit.", recoverable=True).model_dump()
                        )
                        continue

                    # Process binary audio
                    raw_audio = message["bytes"]
                    decision = await orchestrator.handle_candidate_utterance(
                        raw_audio, mime_type="audio/webm", ws_send_callback=send_frame
                    )
                    await handle_decision_flow(decision, orchestrator, send_frame)

                elif "text" in message and message["text"]:
                    if len(message["text"]) > 64 * 1024:
                        await send_frame(
                            WSOutboundError(code="FRAME_TOO_LARGE", message="Payload exceeded 64 KB limit.", recoverable=True).model_dump()
                        )
                        continue

                    try:
                        raw_data = json.loads(message["text"])
                    except Exception:
                        await send_frame(
                            WSOutboundError(code="INVALID_JSON", message="Malformed JSON text frame.", recoverable=True).model_dump()
                        )
                        continue

                    msg_type = raw_data.get("type", "")
                    logger.info(f"WS [{session_id}] received text message: {msg_type}")

                    if msg_type == "hello":
                        hello_data = WSInboundHello.model_validate(raw_data)
                        await send_frame(
                            WSOutboundState(state=orchestrator.current_state, session_id=str(session_id)).model_dump()
                        )

                    elif msg_type == "ping":
                        await send_frame({"type": "pong"})

                    elif msg_type == "utterance":
                        try:
                            utt_data = WSInboundUtterance.model_validate(raw_data)
                            audio_bytes = base64.b64decode(utt_data.audio_base64)
                            decision = await orchestrator.handle_candidate_utterance(
                                audio_bytes, mime_type=utt_data.mime_type, ws_send_callback=send_frame
                            )
                            await handle_decision_flow(decision, orchestrator, send_frame)
                        except ValidationError as ve:
                            await send_frame(
                                WSOutboundError(code="VALIDATION_ERROR", message=str(ve), recoverable=True).model_dump()
                            )

                    elif msg_type == "typed_answer":
                        try:
                            ta_data = WSInboundTypedAnswer.model_validate(raw_data)
                            decision = await orchestrator.handle_typed_answer(ta_data.text, ws_send_callback=send_frame)
                            await handle_decision_flow(decision, orchestrator, send_frame)
                        except ValidationError as ve:
                            await send_frame(
                                WSOutboundError(code="VALIDATION_ERROR", message=str(ve), recoverable=True).model_dump()
                            )

                    elif msg_type == "code_run":
                        try:
                            cr_data = WSInboundCodeRun.model_validate(raw_data)
                            if len(cr_data.code) > 64 * 1024:
                                await send_frame(
                                    WSOutboundError(code="CODE_TOO_LARGE", message="Source code exceeds 64 KB limit.", recoverable=True).model_dump()
                                )
                                continue
                            await orchestrator.transition_to("CODE_TASK", send_frame)
                            run_res = await orchestrator.execute_code_run(
                                question_id=cr_data.question_id,
                                language=cr_data.language,
                                code=cr_data.code,
                                stdin=cr_data.stdin,
                            )
                            await send_frame(run_res.model_dump())
                            if run_res.status == "passed":
                                run_speech = "Your code passed the visible test cases! When you are ready, click Submit Solution to verify against the complete test suite."
                            else:
                                run_speech = "Some test cases didn't pass yet. Review the execution output below your editor to inspect where the output differs."
                            asyncio.create_task(orchestrator.stream_ai_response(run_speech, send_frame))
                        except ValidationError as ve:
                            await send_frame(
                                WSOutboundError(code="VALIDATION_ERROR", message=str(ve), recoverable=True).model_dump()
                            )

                    elif msg_type == "code_submit":
                        try:
                            cs_data = WSInboundCodeSubmit.model_validate(raw_data)
                            if len(cs_data.code) > 64 * 1024:
                                await send_frame(
                                    WSOutboundError(code="CODE_TOO_LARGE", message="Source code exceeds 64 KB limit.", recoverable=True).model_dump()
                                )
                                continue
                            await orchestrator.transition_to("CODE_TASK", send_frame)
                            submit_res, followup_speech = await orchestrator.execute_code_submit(
                                question_id=cs_data.question_id,
                                language=cs_data.language,
                                code=cs_data.code,
                            )
                            await send_frame(submit_res.model_dump())
                            if followup_speech:
                                asyncio.create_task(orchestrator.stream_ai_response(followup_speech, send_frame))
                        except ValidationError as ve:
                            await send_frame(
                                WSOutboundError(code="VALIDATION_ERROR", message=str(ve), recoverable=True).model_dump()
                            )
                        except Exception as err:
                            logger.error(f"Error executing code submission: {err}", exc_info=True)
                            await send_frame(
                                WSOutboundError(code="SUBMIT_ERROR", message=f"Code submission error: {err}", recoverable=True).model_dump()
                            )

                    elif msg_type == "code_snapshot":
                        try:
                            snap_data = WSInboundCodeSnapshot.model_validate(raw_data)
                            orchestrator.latest_code_snapshot = snap_data.code
                        except ValidationError:
                            pass

                    elif msg_type == "integrity_event":
                        try:
                            ie_data = WSInboundIntegrityEvent.model_validate(raw_data)
                            ev_type = ie_data.event_type or raw_data.get("event_type") or ie_data.type
                            await orchestrator.record_integrity_event(ev_type, ie_data.meta)
                        except ValidationError:
                            pass

                    elif msg_type == "barge_in":
                        orchestrator.handle_barge_in()

                    elif msg_type == "request":
                        try:
                            req_data = WSInboundRequest.model_validate(raw_data)
                            if req_data.kind == "hint":
                                hint_res = await orchestrator.provide_hint()
                                if hint_res:
                                    await send_frame(hint_res.model_dump())
                                    asyncio.create_task(
                                        orchestrator.stream_ai_response(f"Here is a hint: {hint_res.hint}", send_frame)
                                    )
                            elif req_data.kind in ("repeat", "rephrase"):
                                q = orchestrator.get_current_question()
                                text = q.payload.get("statement", "") if q else "Please review the problem on screen."
                                asyncio.create_task(orchestrator.stream_ai_response(f"Certainly. {text}", send_frame))
                            elif req_data.kind == "skip":
                                await orchestrator.transition_to("NEXT_QUESTION", send_frame)
                                next_q = await orchestrator.advance_to_next_slot(performance="neutral")
                                if next_q:
                                    nxt_payload = next_q.payload
                                    await send_frame(
                                        WSOutboundOpenEditor(
                                            question_id=str(next_q.id),
                                            kind=next_q.kind,
                                            prompt=nxt_payload.get("statement", ""),
                                            title=nxt_payload.get("title"),
                                            starter_code=nxt_payload.get("starter_code", {}),
                                            visible_tests=nxt_payload.get("visible_tests", []),
                                            constraints=nxt_payload.get("constraints"),
                                            input_format=nxt_payload.get("input_format"),
                                            output_format=nxt_payload.get("output_format"),
                                        ).model_dump()
                                    )
                                    asyncio.create_task(
                                        orchestrator.stream_ai_response(
                                            f"Moving to the next problem: '{nxt_payload.get('title', next_q.topic)}'. I have updated your editor and test cases.", send_frame
                                        )
                                    )
                                else:
                                    asyncio.create_task(
                                        orchestrator.stream_ai_response("We have covered all topics.", send_frame)
                                    )
                        except ValidationError as ve:
                            await send_frame(
                                WSOutboundError(code="VALIDATION_ERROR", message=str(ve), recoverable=True).model_dump()
                            )

                    elif msg_type == "end_interview":
                        await orchestrator.transition_to("SCORING", send_frame)
                        await send_frame({"type": "scoring_started"})
                        await orchestrator.stream_ai_response(
                            "Thank you! Your interview is complete. Preparing your scorecard now.", send_frame
                        )
                        # Run evaluation and generate scorecard per SPEC §12
                        scorecard = await orchestrator.evaluate_and_complete_session()
                        await orchestrator.transition_to("DONE", send_frame)
                        await send_frame({
                            "type": "scorecard_ready",
                            "session_id": str(session_id),
                            "scorecard_id": str(scorecard.id),
                            "overall_recommendation": scorecard.overall_recommendation,
                            "overall_score": scorecard.scores.get("overall"),
                        })
                        await asyncio.sleep(0.5)
                        try:
                            await websocket.close(code=1000, reason="Interview completed")
                        except Exception:
                            pass
                        break

                    elif msg_type == "ping":
                        await send_frame({"type": "pong"})

    except DisconnectExceptions as de:
        is_disconnected = True
        logger.info(f"Candidate disconnected from session {session_id}: code={getattr(de, 'code', None)}")
        if welcome_task and not welcome_task.done():
            welcome_task.cancel()
        orchestrator.handle_barge_in()
        try:
            import anyio
            with anyio.CancelScope(shield=True):
                async with AsyncSessionLocal() as db:
                    stmt = (
                        update(InterviewSession)
                        .where(InterviewSession.id == session_id)
                        .values(status="disconnected")
                    )
                    await db.execute(stmt)
                    await db.commit()
            logger.info(f"Persisted disconnect status for session {session_id}.")
        except Exception as err:
            logger.warning(f"Error persisting disconnect status: {err}")
    except Exception as exc:
        logger.error(f"WebSocket session error: {exc}", exc_info=True)
    finally:
        if welcome_task and not welcome_task.done():
            welcome_task.cancel()
            try:
                await welcome_task
            except (asyncio.CancelledError, Exception):
                pass
        if orchestrator:
            orchestrator.handle_barge_in()
        active_sessions.discard(session_id)


async def handle_decision_flow(
    decision: DecisionResult,
    orchestrator: InterviewOrchestrator,
    send_frame,
):
    """React to interpreter decision policy (SPEC.md §9.3)."""
    if decision.action == DecisionAction.CLARIFY:
        await send_frame(WSOutboundClarify(text=decision.spoken_prompt or "Could you clarify?").model_dump())
        if decision.spoken_prompt:
            asyncio.create_task(orchestrator.stream_ai_response(decision.spoken_prompt, send_frame))

    elif decision.action == DecisionAction.LIGHT_CONFIRM:
        if decision.spoken_prompt:
            asyncio.create_task(orchestrator.stream_ai_response(decision.spoken_prompt, send_frame))

    elif decision.action == DecisionAction.TYPE_FALLBACK:
        await send_frame(
            WSOutboundError(
                code="CLARIFICATION_LIMIT",
                message=decision.spoken_prompt or "Audio unclear. You can type your response.",
                recoverable=True,
            ).model_dump()
        )
        if decision.spoken_prompt:
            asyncio.create_task(orchestrator.stream_ai_response(decision.spoken_prompt, send_frame))

    elif decision.action == DecisionAction.PROCEED:
        ai_reply = "Good reasoning. Let's see how you would handle that in code."
        asyncio.create_task(orchestrator.stream_ai_response(ai_reply, send_frame))
