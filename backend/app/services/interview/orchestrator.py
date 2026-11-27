import asyncio
import base64
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import logging
import uuid
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models.integrity import IntegrityEvent
from app.models.question import Question
from app.models.scorecard import Scorecard
from app.models.session import InterviewSession
from app.models.submission import Submission
from app.models.turn import Turn
from app.schemas.websocket import (
    WSOutboundAudioChunk,
    WSOutboundCaption,
    WSOutboundClarify,
    WSOutboundHintGiven,
    WSOutboundInterpretation,
    WSOutboundOpenEditor,
    WSOutboundRunResult,
    WSOutboundState,
    WSOutboundSubmitResult,
)
from app.services.execution import judge0_provider
from app.services.interview.interpretation import (
    DecisionAction,
    DecisionResult,
    InterpretationOutput,
    interpreter_service,
)
from app.services.interview.interviewer import interviewer_agent
from app.services.interview.planner import InterviewPlan, PlanSlot, interview_planner
from app.services.llm.gateway import llm_gateway
from app.services.llm.interface import LLMMessage, LLMTier
from app.services.problems import problem_generator
from app.services.stt import stt_service
from app.services.tts import tts_service

logger = logging.getLogger(__name__)


class InterviewOrchestrator:
    """
    State Machine & Turn Pipeline Orchestrator (SPEC.md §8.2, §8.3, §8.4, §11, §15, §16).
    Controls the lifecycle of an interview session, multi-slot adaptive planning,
    STT/TTS coordination, language interpretation, tiered hints, code discussions,
    barge-in cancellation, and 15-minute resume window.
    """

    def __init__(self, session_id: uuid.UUID, db: Optional[AsyncSession] = None):
        self.session_id = session_id
        self.db = db
        self.session: Optional[InterviewSession] = None
        self.current_state = "CREATED"
        self.questions: List[Question] = []
        self.current_question_idx = 0
        self.clarifications_on_current = 0
        self.hints_used_on_current = 0
        self._turn_counter = 0
        self._active_tts_task: Optional[asyncio.Task] = None
        self.plan: Optional[InterviewPlan] = None
        self.languages_seen: Dict[str, int] = {}
        self.llm_calls_count: int = 0
        self.latest_code_snapshot: str = ""
        self._turn_lock = asyncio.Lock()

    @asynccontextmanager
    async def _get_db(self):
        if self.db:
            yield self.db
        else:
            async with AsyncSessionLocal() as db:
                yield db

    async def initialize(self):
        """Load session, initialize/resume plan, and provision initial question."""
        async with self._get_db() as db:
            stmt = select(InterviewSession).where(InterviewSession.id == self.session_id)
            self.session = (await db.execute(stmt)).scalar_one_or_none()
            if not self.session:
                raise ValueError(f"Session {self.session_id} not found")

            # Restore languages seen
            self.languages_seen = dict(self.session.languages_seen or {})

            # Restore or create InterviewPlan (SPEC §8.2)
            config = self.session.config or {}
            if self.session.plan:
                try:
                    self.plan = InterviewPlan.model_validate(self.session.plan)
                except Exception:
                    self.plan = None

            if not self.plan:
                self.plan = interview_planner.create_plan(
                    domain=config.get("domain", "dsa"),
                    topics=config.get("topics", ["hashing"]),
                    base_difficulty=config.get("difficulty", "medium"),
                    seniority=config.get("seniority", "junior"),
                    question_budget=config.get("question_budget", 4),
                    focus_notes=config.get("focus_notes"),
                )
                self.session.plan = self.plan.model_dump()
                await db.commit()

            # Load existing questions
            q_stmt = (
                select(Question)
                .where(Question.session_id == self.session_id)
                .order_by(Question.idx)
            )
            self.questions = list((await db.execute(q_stmt)).scalars().all())

            # If no questions yet, provision slot 0
            if not self.questions:
                await self._provision_question_for_current_slot(db=db)

            # Restore max turn counter if resuming
            t_stmt = select(func.max(Turn.idx)).where(Turn.session_id == self.session_id)
            max_idx = (await db.execute(t_stmt)).scalar() or 0
            self._turn_counter = max_idx

            # Restore persisted state machine state if resuming
            if self.session.config and "orchestrator_state" in self.session.config:
                self.current_state = self.session.config["orchestrator_state"]
            else:
                self.current_state = "INTRO" if self.session.status == "created" else "ASKING"
            self.session.status = "in_progress"
            await db.commit()

    async def transition_to(self, new_state: str, ws_send_callback=None):
        """Transition orchestrator state machine and persist to DB (SPEC.md §8.3)."""
        self.current_state = new_state
        async with self._get_db() as db:
            stmt = select(InterviewSession).where(InterviewSession.id == self.session_id)
            sess = (await db.execute(stmt)).scalar_one_or_none()
            if sess:
                cfg = dict(sess.config or {})
                cfg["orchestrator_state"] = new_state
                sess.config = cfg
                if new_state in ("SCORING", "scoring"):
                    sess.status = "scoring"
                elif new_state in ("DONE", "COMPLETED", "completed"):
                    sess.status = "completed"
                elif new_state in ("DISCONNECTED", "disconnected"):
                    sess.status = "disconnected"
                else:
                    sess.status = "in_progress"
                await db.commit()
        if ws_send_callback:
            await ws_send_callback(
                WSOutboundState(state=new_state, session_id=str(self.session_id)).model_dump()
            )

    def validate_resume_window(self) -> Tuple[bool, str]:
        """
        SPEC.md §8.3 Disconnect Policy:
        Published session can be resumed for up to 15 minutes after a drop.
        """
        if not self.session or self.session.mode != "published":
            return True, "OK"

        now = datetime.now(timezone.utc)
        # Check last update / disconnect time
        ref_time = self.session.updated_at or self.session.started_at or now
        if ref_time.tzinfo is None:
            ref_time = ref_time.replace(tzinfo=timezone.utc)

        elapsed = (now - ref_time).total_seconds()
        if elapsed > 15 * 60:
            return False, "15-minute resume window has expired for this published interview."
        return True, "OK"

    def is_safety_cap_exceeded(self) -> bool:
        """SPEC §8.6 Safety cap: default 45 mins to prevent runaway cost."""
        if not self.session or not self.session.started_at:
            return False
        now = datetime.now(timezone.utc)
        st = self.session.started_at
        if st.tzinfo is None:
            st = st.replace(tzinfo=timezone.utc)
        elapsed_mins = (now - st).total_seconds() / 60.0
        return elapsed_mins >= settings.INTERVIEW_SAFETY_CAP_MINUTES

    def is_llm_cap_exceeded(self) -> bool:
        """SPEC §15 Quota protection: cap LLM calls per session."""
        return self.llm_calls_count >= settings.MAX_LLM_CALLS_PER_SESSION

    async def _provision_question_for_current_slot(self, db: Optional[AsyncSession] = None):
        """Generate/fetch question matching the current plan slot."""
        if not self.plan or not self.plan.slots:
            return

        slot_idx = self.plan.current_slot_idx
        if slot_idx >= len(self.plan.slots):
            return

        slot = self.plan.slots[slot_idx]
        domain = self.plan.domain

        async def _run_prov(active_db: AsyncSession):
            if domain == "dsa":
                prob = await problem_generator.generate_dsa_problem(
                    topic=slot.topic,
                    difficulty=slot.difficulty,
                    db=active_db,
                )
                hidden_tests = []
                for inp in prob.test_inputs[2:]:
                    ref_res = await judge0_provider.run("python", prob.reference_solution, inp)
                    hidden_tests.append({
                        "input": inp,
                        "expected_output": ref_res.stdout.strip() if ref_res.status == "passed" else "",
                    })
                q = Question(
                    id=uuid.uuid4(),
                    session_id=self.session_id,
                    idx=slot.idx,
                    kind=slot.kind,
                    topic=prob.topic,
                    difficulty=prob.difficulty,
                    payload={
                        "title": prob.title,
                        "statement": prob.statement,
                        "input_format": prob.input_format,
                        "output_format": prob.output_format,
                        "constraints": prob.constraints,
                        "starter_code": prob.starter_code,
                        "visible_tests": [t.model_dump() for t in prob.visible_tests[:2]],
                        "hidden_tests": hidden_tests,
                        "hints": prob.hints,
                        "rubric_snippet": prob.rubric_snippet,
                    },
                )
            else:
                task = await problem_generator.generate_web_task(
                    kind=slot.kind,
                    topic=slot.topic,
                    difficulty=slot.difficulty,
                    db=active_db,
                )
                q = Question(
                    id=uuid.uuid4(),
                    session_id=self.session_id,
                    idx=slot.idx,
                    kind=task.kind,
                    topic=task.topic,
                    difficulty=task.difficulty,
                    payload={
                        "title": task.title,
                        "statement": task.statement,
                        "input_format": task.input_format,
                        "output_format": task.output_format,
                        "constraints": task.constraints,
                        "starter_code": task.starter_code,
                        "visible_tests": [],
                        "hints": [
                            f"Review core principles of {task.topic}",
                            "Check function signatures and error boundaries",
                            "Ensure clean separation of concerns",
                        ],
                        "rubric_snippet": task.rubric_snippet,
                    },
                )

            active_db.add(q)
            await active_db.commit()
            await active_db.refresh(q)
            self.questions.append(q)
            self.current_question_idx = len(self.questions) - 1
            self.clarifications_on_current = 0
            self.hints_used_on_current = 0

        if db:
            await _run_prov(db)
        else:
            async with self._get_db() as active_db:
                await _run_prov(active_db)

    def get_current_question(self) -> Optional[Question]:
        if 0 <= self.current_question_idx < len(self.questions):
            return self.questions[self.current_question_idx]
        return None

    async def advance_to_next_slot(self, performance: str = "neutral") -> Optional[Question]:
        """
        Record current slot outcome, adapt difficulty, and advance to next slot.
        """
        if self.plan:
            interview_planner.record_slot_outcome(
                self.plan, self.plan.current_slot_idx, performance=performance
            )
            self.plan.current_slot_idx += 1
            if self.session:
                self.session.plan = self.plan.model_dump()
                async with self._get_db() as db:
                    stmt = (
                        update(InterviewSession)
                        .where(InterviewSession.id == self.session_id)
                        .values(plan=self.plan.model_dump())
                    )
                    await db.execute(stmt)
                    await db.commit()

            if self.plan.current_slot_idx < len(self.plan.slots):
                await self._provision_question_for_current_slot()
                return self.get_current_question()
        return None

    async def _record_turn(
        self,
        speaker: str,
        text: str,
        normalized_text: Optional[str] = None,
        language_detected: str = "en",
        stt_confidence: float = 1.0,
        interpretation: Optional[Dict[str, Any]] = None,
    ) -> Turn:
        async def _do_record() -> Turn:
            async with self._turn_lock:
                curr_q = self.get_current_question()
                async with self._get_db() as db:
                    t_stmt = select(func.max(Turn.idx)).where(Turn.session_id == self.session_id)
                    current_max = (await db.execute(t_stmt)).scalar() or 0
                    self._turn_counter = max(self._turn_counter, current_max) + 1
                    turn = Turn(
                        session_id=self.session_id,
                        idx=self._turn_counter,
                        speaker=speaker,
                        text=text,
                        normalized_text=normalized_text or text,
                        language_detected=language_detected,
                        stt_confidence=stt_confidence,
                        interpretation=interpretation or {},
                        question_id=curr_q.id if curr_q else None,
                    )
                    db.add(turn)

                    # Update languages_seen in session
                    if speaker == "candidate" and language_detected:
                        self.languages_seen[language_detected] = (
                            self.languages_seen.get(language_detected, 0) + 1
                        )
                        await db.execute(
                            update(InterviewSession)
                            .where(InterviewSession.id == self.session_id)
                            .values(languages_seen=self.languages_seen)
                        )

                    await db.commit()
                    return turn
        return await asyncio.shield(_do_record())

    def handle_barge_in(self):
        """Barge-in: candidate started speaking while AI was talking."""
        if self._active_tts_task and not self._active_tts_task.done():
            self._active_tts_task.cancel()
            logger.info("Speech barge-in triggered: cancelled active TTS streaming task.")

    def cancel_speech(self):
        """Alias for handle_barge_in."""
        self.handle_barge_in()

    async def record_integrity_event(self, event_type: str, meta: Dict[str, Any]):
        """Record browser proctoring integrity event (published interviews only)."""
        if self.session and self.session.mode != "published":
            return

        async with self._get_db() as db:
            event = IntegrityEvent(
                session_id=self.session_id,
                type=event_type,
                meta=meta,
                occurred_at=datetime.now(timezone.utc),
            )
            db.add(event)
            await db.commit()

    async def handle_candidate_utterance(
        self,
        audio_bytes: bytes,
        mime_type: str = "audio/webm",
        ws_send_callback=None,
    ) -> DecisionResult:
        """Process candidate speech utterance through STT -> Interpretation -> Decision Policy."""
        curr_q = self.get_current_question()
        q_context = curr_q.payload.get("statement", "") if curr_q else "General technical discussion"

        # 1. Transcribe audio (Zero storage: audio discarded immediately after transcription)
        stt_res = await stt_service.transcribe(audio_bytes, mime_type=mime_type)

        if ws_send_callback:
            await ws_send_callback(
                WSOutboundCaption(speaker="candidate", text=stt_res.text, final=True).model_dump()
            )

        # 2. Interpret speech and detect language / intent
        interp = await interpreter_service.interpret_utterance(
            current_question=q_context,
            raw_transcript=stt_res.text,
            stt_confidence=stt_res.confidence,
            detected_language=stt_res.language,
        )

        if ws_send_callback:
            await ws_send_callback(
                WSOutboundInterpretation(
                    normalized_text=interp.normalized_text,
                    confidence=interp.confidence,
                    languages=interp.languages,
                ).model_dump()
            )

        # 3. Decision Policy (SPEC §9.3)
        decision = interpreter_service.evaluate_decision_policy(
            interpretation=interp,
            stt_confidence=stt_res.confidence,
            previous_clarifications=self.clarifications_on_current,
        )

        if decision.action == DecisionAction.CLARIFY:
            self.clarifications_on_current += 1
            if curr_q:
                curr_q.clarifications_used = self.clarifications_on_current

        # 4. Record Candidate Turn in DB
        await self._record_turn(
            speaker="candidate",
            text=stt_res.text,
            normalized_text=interp.normalized_text,
            language_detected=stt_res.language,
            stt_confidence=stt_res.confidence,
            interpretation=interp.model_dump(),
        )

        return decision

    async def handle_typed_answer(
        self,
        text: str,
        ws_send_callback=None,
    ) -> DecisionResult:
        """Process typed fallback answer from candidate."""
        curr_q = self.get_current_question()
        q_context = curr_q.payload.get("statement", "") if curr_q else "General technical discussion"

        if ws_send_callback:
            await ws_send_callback(
                WSOutboundCaption(speaker="candidate", text=text, final=True).model_dump()
            )

        interp = await interpreter_service.interpret_utterance(
            current_question=q_context,
            raw_transcript=text,
            stt_confidence=1.0,
            detected_language="en",
        )

        if ws_send_callback:
            await ws_send_callback(
                WSOutboundInterpretation(
                    normalized_text=interp.normalized_text,
                    confidence=interp.confidence,
                    languages=interp.languages,
                ).model_dump()
            )

        await self._record_turn(
            speaker="candidate",
            text=text,
            normalized_text=interp.normalized_text,
            language_detected="en",
            stt_confidence=1.0,
            interpretation=interp.model_dump(),
        )

        return DecisionResult(
            action=DecisionAction.PROCEED,
            interpretation=interp,
            is_unclear_turn=False,
            spoken_prompt="Thank you for typing your response. Let's examine your logic.",
        )

    async def stream_ai_response(self, text: str, ws_send_callback):
        """
        Stream synthesized spoken sentences to candidate over WebSocket.
        Handles barge-in cancellation and sentence-by-sentence audio chunks.
        """
        await self._record_turn(speaker="ai", text=text)
        await ws_send_callback(
            WSOutboundCaption(speaker="ai", text=text, final=True).model_dump()
        )

        async def _run_stream():
            try:
                async for chunk in tts_service.stream_spoken_text(text):
                    b64_audio = base64.b64encode(chunk.audio_bytes).decode("ascii")
                    await ws_send_callback(
                        WSOutboundAudioChunk(
                            sentence_id=chunk.sentence_id,
                            audio_base64=b64_audio,
                            mime_type=chunk.mime_type,
                            last=chunk.is_last,
                        ).model_dump()
                    )
            except asyncio.CancelledError:
                logger.info("TTS streaming task cancelled gracefully by barge-in.")
                raise

        self._active_tts_task = asyncio.create_task(_run_stream())
        try:
            await self._active_tts_task
        except asyncio.CancelledError:
            if self._active_tts_task and not self._active_tts_task.done():
                self._active_tts_task.cancel()
            raise
        finally:
            self._active_tts_task = None

    async def execute_code_run(
        self,
        question_id: str,
        language: str,
        code: str,
        stdin: Optional[str] = None,
    ) -> WSOutboundRunResult:
        """Run candidate code against sample visible test cases or custom stdin."""
        self.latest_code_snapshot = code
        curr_q = self.get_current_question()
        visible_tests = curr_q.payload.get("visible_tests", []) if curr_q else []

        if stdin is not None:
            res = await judge0_provider.run(language=language, source=code, stdin=stdin)
            return WSOutboundRunResult(
                status=res.status,
                tests_passed=1 if res.status == "passed" else 0,
                tests_total=1,
                stdout=res.stdout,
                stderr=res.stderr,
            )

        passed = 0
        last_stdout = ""
        last_stderr = ""
        overall_status = "passed"

        for vt in visible_tests:
            res = await judge0_provider.run(language=language, source=code, stdin=vt.get("input", ""))
            if res.status == "passed":
                expected = vt.get("expected_output", "").strip()
                if expected and res.stdout.strip() != expected:
                    overall_status = "wrong_answer"
                else:
                    passed += 1
            else:
                overall_status = res.status
                last_stderr = res.stderr
            last_stdout = res.stdout

        return WSOutboundRunResult(
            status=overall_status,
            tests_passed=passed,
            tests_total=len(visible_tests),
            stdout=last_stdout,
            stderr=last_stderr if overall_status != "passed" else None,
        )

    async def execute_code_submit(
        self,
        question_id: str,
        language: str,
        code: str,
    ) -> Tuple[WSOutboundSubmitResult, str]:
        """
        Submit candidate code against hidden test cases. Never leaks hidden tests!
        Invokes LLM Code Reviewer per SPEC §11 and returns conversational follow-up.
        """
        self.latest_code_snapshot = code
        curr_q = self.get_current_question()
        visible = curr_q.payload.get("visible_tests", []) if curr_q else []
        hidden = curr_q.payload.get("hidden_tests", []) if curr_q else []
        all_tests = visible + hidden

        passed = 0
        for tc in all_tests:
            inp = tc.get("input", "") or tc.get("stdin", "")
            exp = tc.get("expected_output", "")
            res = await judge0_provider.run(language=language, source=code, stdin=inp)
            if res.status == "passed":
                if exp and res.stdout.strip() != exp.strip():
                    pass
                else:
                    passed += 1

        total = len(all_tests)
        is_all_passed = passed == total and total > 0

        # Run Code Reviewer per SPEC §11
        prob_title = curr_q.payload.get("title", "Technical Problem") if curr_q else "Problem"
        prob_stmt = curr_q.payload.get("statement", "") if curr_q else ""
        review_data = await interviewer_agent.review_code_submission(
            problem_title=prob_title,
            problem_statement=prob_stmt,
            candidate_code=code,
            tests_passed=passed,
            tests_total=total,
            language=language,
        )

        # Persist submission in DB
        async with self._get_db() as db:
            sub = Submission(
                session_id=self.session_id,
                question_id=curr_q.id if curr_q else uuid.UUID(question_id),
                language=language,
                code=code,
                kind="submit",
                tests_passed=passed,
                tests_total=total,
                result={
                    "status": "passed" if is_all_passed else "failed",
                    "review": review_data,
                },
            )
            db.add(sub)
            await db.commit()

        submit_frame = WSOutboundSubmitResult(
            status="passed" if is_all_passed else "failed",
            tests_passed=passed,
            tests_total=total,
            passed=is_all_passed,
        )
        followup_speech = review_data.get("spoken_followup", "Let's review your approach.")
        return submit_frame, followup_speech

    async def provide_hint(self) -> Optional[WSOutboundHintGiven]:
        """Provide next tiered hint (1 nudge -> 2 structural -> 3 near-solution)."""
        curr_q = self.get_current_question()
        if not curr_q:
            return None

        hints = curr_q.payload.get("hints", [])
        if not hints:
            hints = [
                "Consider which data structure allows constant-time lookups.",
                "Try using a hash table to store elements you have already seen.",
                "Store each value's complement in the hash map as you iterate.",
            ]

        if self.hints_used_on_current < len(hints):
            hint_text = hints[self.hints_used_on_current]
            self.hints_used_on_current += 1
            curr_q.hints_used = self.hints_used_on_current
            async with self._get_db() as db:
                stmt = select(Question).where(Question.id == curr_q.id)
                q_row = (await db.execute(stmt)).scalar_one_or_none()
                if q_row:
                    q_row.hints_used = self.hints_used_on_current
                    await db.commit()
            return WSOutboundHintGiven(level=self.hints_used_on_current, hint=hint_text)
        return None

    def get_silence_prompt(self) -> str:
        """SPEC §8.6 silence handling: prompt after silence without feeling like a timer."""
        return interviewer_agent.get_silence_prompt()

    async def evaluate_and_complete_session(self) -> Scorecard:
        """Evaluate session per SPEC.md §12 and generate final scorecard."""
        from app.services.interview.evaluator import interview_evaluator
        scorecard = await interview_evaluator.evaluate_session(self.session_id)
        return scorecard
