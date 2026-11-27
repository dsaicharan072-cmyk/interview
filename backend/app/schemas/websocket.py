from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


# ==============================================================================
# Inbound Client Messages (SPEC.md §8.5)
# ==============================================================================

class WSInboundMessage(BaseModel):
    type: str = Field(..., description="Message type")
    payload: Dict[str, Any] = Field(default_factory=dict)


class WSInboundHello(BaseModel):
    resume: bool = False


class WSInboundUtterance(BaseModel):
    audio_base64: str
    mime_type: str = "audio/webm"
    client_vad_ms: int = 0


class WSInboundTypedAnswer(BaseModel):
    text: str


class WSInboundCodeRun(BaseModel):
    question_id: str
    language: str
    code: str
    stdin: Optional[str] = None


class WSInboundCodeSubmit(BaseModel):
    question_id: str
    language: str
    code: str


class WSInboundCodeSnapshot(BaseModel):
    question_id: str
    code: str


class WSInboundIntegrityEvent(BaseModel):
    type: str  # message type 'integrity_event'
    event_type: Optional[str] = None  # tab_hidden, window_blur, copy, paste, fullscreen_exit
    meta: Dict[str, Any] = Field(default_factory=dict)


class WSInboundRequest(BaseModel):
    kind: Literal["hint", "repeat", "rephrase", "skip"]


# ==============================================================================
# Outbound Server Messages (SPEC.md §8.5)
# ==============================================================================

class WSOutboundState(BaseModel):
    type: str = "state"
    state: str
    session_id: str


class WSOutboundCaption(BaseModel):
    type: str = "caption"
    speaker: Literal["ai", "candidate", "system"]
    text: str
    final: bool = True


class WSOutboundInterpretation(BaseModel):
    type: str = "interpretation"
    normalized_text: str
    confidence: float
    languages: List[str]


class WSOutboundAudioChunk(BaseModel):
    type: str = "ai_audio"
    sentence_id: int
    audio_base64: str
    mime_type: str = "audio/wav"
    last: bool = False


class WSOutboundOpenEditor(BaseModel):
    type: str = "open_editor"
    question_id: str
    kind: str
    prompt: str
    title: Optional[str] = None
    starter_code: Dict[str, str]
    language_options: List[str] = Field(default_factory=lambda: ["python", "javascript", "cpp", "c"])
    visible_tests: List[Dict[str, Any]] = Field(default_factory=list)
    constraints: Optional[List[str]] = None
    input_format: Optional[str] = None
    output_format: Optional[str] = None
    harness: Optional[str] = None


class WSOutboundRunResult(BaseModel):
    type: str = "run_result"
    status: str
    tests_passed: int
    tests_total: int
    stdout: str
    stderr: Optional[str] = None


class WSOutboundSubmitResult(BaseModel):
    type: str = "submit_result"
    status: str
    tests_passed: int
    tests_total: int
    passed: bool


class WSOutboundHintGiven(BaseModel):
    type: str = "hint_given"
    level: int
    hint: str


class WSOutboundClarify(BaseModel):
    type: str = "clarify"
    text: str


class WSOutboundError(BaseModel):
    type: str = "error"
    code: str
    message: str
    recoverable: bool = True
