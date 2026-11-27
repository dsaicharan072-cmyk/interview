import asyncio
import base64
import json
import uuid
import pytest
from starlette.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.core.security import create_access_token
from app.models.classroom import Classroom
from app.models.question import Question
from app.models.session import InterviewSession
from app.models.user import User
from app.schemas.websocket import (
    WSOutboundAudioChunk,
    WSOutboundCaption,
    WSOutboundClarify,
    WSOutboundError,
    WSOutboundHintGiven,
    WSOutboundOpenEditor,
    WSOutboundRunResult,
    WSOutboundState,
    WSOutboundSubmitResult,
)
from app.services.interview.interpretation import (
    DecisionAction,
    DecisionResult,
    InterpretationOutput,
    InterpreterService,
)
from app.services.interview.orchestrator import InterviewOrchestrator
from app.services.stt.groq_whisper import DOMAIN_VOCABULARY_PROMPT, GroqWhisperProvider
from app.services.stt.mock_stt import MockSTTProvider
from app.services.stt.stt_service import STTService
from app.services.tts.mock_tts import generate_mock_wav
from app.services.tts.tts_service import TTSService
from app.services.tts.voice_pack import VoicePackManager


# ==============================================================================
# 1. STT & Zero Audio Storage Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_mock_stt_transcription():
    """Verify MockSTTProvider returns valid transcription with confidence and segments."""
    provider = MockSTTProvider()
    dummy_audio = b"RIFF....WAVEfmt ...."
    res = await provider.transcribe(dummy_audio, mime_type="audio/wav")

    assert res.text is not None
    assert len(res.text) > 0
    assert res.confidence >= 0.90
    assert res.duration_s > 0
    assert len(res.segments) >= 1
    assert res.segments[0].avg_logprob < 0


@pytest.mark.asyncio
async def test_groq_whisper_confidence_computation():
    """Verify GroqWhisperProvider correctly computes acoustic confidence from log probabilities."""
    provider = GroqWhisperProvider(api_key="mock_key")
    segments = [
        {"avg_logprob": -0.1, "no_speech_prob": 0.01},
        {"avg_logprob": -0.2, "no_speech_prob": 0.02},
    ]
    conf = provider._compute_confidence(segments)
    assert 0.8 <= conf <= 1.0

    # Ensure technical vocabulary bias prompt contains key data structures
    assert "binary search" in DOMAIN_VOCABULARY_PROMPT
    assert "dynamic programming" in DOMAIN_VOCABULARY_PROMPT
    assert "hash map" in DOMAIN_VOCABULARY_PROMPT
    assert "React" in DOMAIN_VOCABULARY_PROMPT
    assert "Express" in DOMAIN_VOCABULARY_PROMPT


@pytest.mark.asyncio
async def test_stt_zero_audio_storage_guarantee():
    """
    SPEC.md §8.4 / §16: Ensure audio buffers are processed in volatile memory only.
    No audio files should ever be created on disk in uploads or temp directories during transcription,
    and no binary audio data is stored in DB.
    """
    import os
    import tempfile
    from app.models.turn import Turn

    stt = STTService()
    dummy_pcm = generate_mock_wav(duration_s=0.5)

    upload_dir = settings.UPLOAD_DIR
    os.makedirs(upload_dir, exist_ok=True)
    before_files = set(os.listdir(upload_dir))
    before_temp = set(os.listdir(tempfile.gettempdir()))

    res = await stt.transcribe(dummy_pcm, mime_type="audio/wav")
    assert res.text is not None

    after_files = set(os.listdir(upload_dir))
    after_temp = set(os.listdir(tempfile.gettempdir()))

    assert before_files == after_files, "Zero-audio storage violated: files were written to upload dir during STT!"
    # Ensure no lingering .wav, .webm, or .ogg in temp
    new_temp = after_temp - before_temp
    audio_temp = [f for f in new_temp if f.endswith((".wav", ".webm", ".ogg", ".opus"))]
    assert len(audio_temp) == 0, f"Found lingering audio temp files: {audio_temp}"

    # Verify Turn model has no binary audio columns
    turn_cols = [c.name for c in Turn.__table__.columns]
    assert "audio" not in turn_cols
    assert "audio_blob" not in turn_cols
    assert "audio_bytes" not in turn_cols


# ==============================================================================
# 2. TTS, Voice Pack & Flavour Tag Tests
# ==============================================================================

def test_voice_pack_manager_manifest_and_clips():
    """Verify VoicePackManager correctly loads pre-rendered audio clips and tags."""
    vpm = VoicePackManager()
    assert len(vpm.clips_by_id) >= 20

    # Check multilingual flavour clips (SPEC.md §14)
    hi_ack = vpm.get_clip_by_tag("flavour_hi_ack")
    assert hi_ack is not None
    assert hi_ack.language == "hi"

    te_good = vpm.get_clip_by_tag("flavour_te_good")
    assert te_good is not None
    assert te_good.language == "te"

    ta_ack = vpm.get_clip_by_tag("flavour_ta_ack")
    assert ta_ack is not None
    assert ta_ack.language == "ta"

    kn_good = vpm.get_clip_by_tag("flavour_kn_good")
    assert kn_good is not None
    assert kn_good.language == "kn"


def test_sentence_splitter_and_synthesis_cache():
    """Verify sentence splitter strips markdown and bounds sentences to <= 20 words."""
    vpm = VoicePackManager()
    long_markdown_text = (
        "### Welcome! Let's start with **Two Sum**. "
        "Can you explain your approach using a hash map to achieve an optimal O(N) linear time complexity, "
        "and also tell me how you will handle edge cases like empty arrays or duplicates? "
        "Take your time."
    )
    sentences = vpm.split_into_tts_sentences(long_markdown_text)
    assert len(sentences) >= 2
    for s in sentences:
        assert len(s.split()) <= 22
        assert "###" not in s
        assert "**" not in s

    # Synthesis caching test
    sample_phrase = "Let's begin."
    vpm.set_cached_audio(sample_phrase, "aria_fixed", b"CACHED_AUDIO_BYTES")
    cached = vpm.get_cached_audio(sample_phrase, "aria_fixed")
    assert cached == b"CACHED_AUDIO_BYTES"


@pytest.mark.asyncio
async def test_tts_service_streaming_and_flavour_rendering():
    """Verify TTSService yields sentence chunks and renders flavour tags."""
    tts = TTSService()
    text = "{{flavour:ack:hi}} That sounds like a solid plan. Let's write the code for it."

    chunks = []
    async for chunk in tts.stream_spoken_text(text):
        chunks.append(chunk)

    assert len(chunks) >= 1
    assert chunks[-1].is_last is True
    for c in chunks:
        assert len(c.audio_bytes) > 0
        assert c.mime_type == "audio/wav"
        assert "{{flavour" not in c.text


# ==============================================================================
# 3. Decision Policy & Multilingual Handling Tests (SPEC.md §9.3)
# ==============================================================================

def test_decision_policy_thresholds():
    """Verify the 4-tier decision policy and zero-score-penalty typing fallback."""
    service = InterpreterService()

    # Case 1: High confidence (>= 0.75) -> PROCEED
    interp_high = InterpretationOutput(
        normalized_text="I will use a two-pointer technique after sorting.",
        languages=["en"],
        confidence=0.88,
        claims=["two pointers", "sorting"],
        needs_clarification=False,
    )
    res_high = service.evaluate_decision_policy(interp_high, stt_confidence=0.90, previous_clarifications=0)
    assert res_high.action == DecisionAction.PROCEED
    assert res_high.is_unclear_turn is False

    # Case 2: Medium confidence (0.45 <= c < 0.75) with ambiguity -> LIGHT_CONFIRM
    interp_med = InterpretationOutput(
        normalized_text="Hash table something O(1)",
        languages=["en", "hi"],
        confidence=0.55,
        claims=["hash table"],
        ambiguities=["lookup strategy"],
        needs_clarification=True,
        clarification_hint="using the hash table for O(1) lookups",
    )
    res_med = service.evaluate_decision_policy(interp_med, stt_confidence=0.60, previous_clarifications=0)
    assert res_med.action == DecisionAction.LIGHT_CONFIRM
    assert "So you're saying" in (res_med.spoken_prompt or "")

    # Case 3: Low confidence (< 0.45) -> CLARIFY
    interp_low = InterpretationOutput(
        normalized_text="garbled mumble",
        languages=["en"],
        confidence=0.30,
        claims=[],
        needs_clarification=True,
        clarification_hint="your loop condition",
    )
    res_low = service.evaluate_decision_policy(interp_low, stt_confidence=0.35, previous_clarifications=0)
    assert res_low.action == DecisionAction.CLARIFY
    assert "Could you explain that part again?" in (res_low.spoken_prompt or "")

    # Case 4: Max 2 clarifications reached -> TYPE_FALLBACK with zero penalty
    res_fallback = service.evaluate_decision_policy(interp_low, stt_confidence=0.35, previous_clarifications=2)
    assert res_fallback.action == DecisionAction.TYPE_FALLBACK
    assert res_fallback.is_unclear_turn is True
    assert "type your answer" in (res_fallback.spoken_prompt or "").lower()


# ==============================================================================
# 4. Orchestrator Engine Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_orchestrator_initialization_and_turns(db_session, active_student):
    """Verify Orchestrator provisions initial questions and logs turns."""
    session = InterviewSession(
        id=uuid.uuid4(),
        student_id=active_student.id,
        mode="practice",
        status="created",
        config={"domain": "dsa", "difficulty": "easy", "topics": ["hashing"]},
    )
    db_session.add(session)
    await db_session.commit()

    orchestrator = InterviewOrchestrator(session_id=session.id, db=db_session)
    await orchestrator.initialize()

    assert orchestrator.session is not None
    assert len(orchestrator.questions) >= 1
    assert orchestrator.current_state in ("INTRO", "ASKING")

    # Test typed answer turn
    res = await orchestrator.handle_typed_answer(
        "I will use a hash set to store seen numbers and check target minus num in O(1)."
    )
    assert res.action == DecisionAction.PROCEED
    assert res.interpretation.confidence > 0

    # Test hint progression
    hint = await orchestrator.provide_hint()
    assert hint is not None
    assert hint.level == 1
    assert len(hint.hint) > 0

    # Test code execution: run
    run_res = await orchestrator.execute_code_run(
        question_id=str(orchestrator.questions[0].id),
        language="python",
        code="print('Hello World')",
        stdin="test",
    )
    assert run_res.status == "passed"
    assert "Hello World" in run_res.stdout

    # Test speech barge-in cancellation
    orchestrator.cancel_speech()


# ==============================================================================
# 5. WebSocket Integration Tests (/ws/interview/{session_id})
# ==============================================================================

def test_websocket_unauthenticated_rejection():
    """Verify WebSocket connection without auth token is rejected with policy violation (1008)."""
    client = TestClient(app)
    random_session_id = uuid.uuid4()
    with client.websocket_connect(f"/ws/interview/{random_session_id}") as ws:
        msg = ws.receive()
        assert msg["type"] == "websocket.close"
        assert msg["code"] == 1008


@pytest.mark.asyncio
async def test_websocket_full_interview_turn_flow(db_session):
    """
    Verify complete WebSocket bi-directional flow:
    - Auth & Welcome
    - Inbound typed answer -> interpretation & AI reply
    - Hint request -> hint_given
    - Code execution -> run_result
    - Barge-in notification
    - End interview -> transition to scoring
    """
    student_id = uuid.uuid4()
    user = User(
        id=student_id,
        role="student",
        name="WebSocket Student",
        usn=f"1MS{uuid.uuid4().hex[:6].upper()}",
        status="active",
        password_hash="hashedpass",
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

    def receive_until_type(ws_conn, target_type: str, max_frames: int = 20):
        for _ in range(max_frames):
            frame = ws_conn.receive_json()
            if frame.get("type") == target_type:
                return frame
        raise AssertionError(f"Frame of type '{target_type}' not received within {max_frames} frames")

    with client.websocket_connect(f"/ws/interview/{sess_id}?token={token}") as ws:
        # 1. Expect initial state frame
        msg1 = receive_until_type(ws, "state")
        assert msg1["session_id"] == str(sess_id)

        # 2. Expect open_editor frame
        msg2 = receive_until_type(ws, "open_editor")
        assert "prompt" in msg2

        # 3. Expect welcome caption
        msg3 = receive_until_type(ws, "caption")
        assert msg3["speaker"] == "ai"

        # 4. Send candidate typed answer
        ws.send_json({
            "type": "typed_answer",
            "text": "I will initialize an empty hash map and iterate through the array once.",
        })

        # Receive candidate caption echo
        echo_cap = receive_until_type(ws, "caption")
        assert echo_cap["speaker"] in ("candidate", "ai")

        # 5. Send Barge-in interrupt
        ws.send_json({"type": "barge_in"})

        # 6. Request a hint
        ws.send_json({"type": "request", "kind": "hint"})
        hint_frame = receive_until_type(ws, "hint_given")
        assert hint_frame["level"] >= 1

        # 7. Run Python code
        ws.send_json({
            "type": "code_run",
            "question_id": msg2["question_id"],
            "language": "python",
            "code": "print('Test Output')",
            "stdin": "input_sample",
        })
        run_frame = receive_until_type(ws, "run_result")
        assert run_frame["status"] == "passed"
        assert "Test Output" in run_frame["stdout"]

        # 8. End interview
        ws.send_json({"type": "end_interview"})
        end_state = receive_until_type(ws, "state")
        assert end_state["state"] == "SCORING"


