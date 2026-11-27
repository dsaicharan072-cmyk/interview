from enum import Enum
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.core.config import settings
from app.services.llm.gateway import llm_gateway
from app.services.llm.interface import LLMMessage, LLMTier
from app.services.llm.prompts.interpreter_v1 import get_interpreter_prompt

logger = logging.getLogger(__name__)


class InterpretationOutput(BaseModel):
    """
    Structured interpretation output from the Language Interpreter (SPEC.md §9.2).
    """
    normalized_text: str = Field(
        ..., description="Faithful English rendering preserving technical terms and exact candidate claims"
    )
    languages: List[str] = Field(
        default_factory=lambda: ["en"],
        description="Detected spoken language codes (e.g. ['en', 'hi', 'te', 'ta', 'kn'])"
    )
    intent: str = Field(
        default="answer",
        description="Candidate intent: answer, hint_request, repeat_request, rephrase_request, skip, meta, off_topic, code_discussion"
    )
    confidence: float = Field(
        default=0.85, ge=0.0, le=1.0, description="Semantic understanding confidence score"
    )
    ambiguities: List[str] = Field(
        default_factory=list, description="Specific terms or claims that remain ambiguous"
    )
    claims: List[str] = Field(
        default_factory=list, description="Key technical assertions made by the candidate"
    )
    needs_clarification: bool = Field(
        default=False, description="Flag indicating if clarification is genuinely required"
    )
    clarification_hint: Optional[str] = Field(
        None, description="What specific aspect is ambiguous"
    )


class DecisionAction(str, Enum):
    PROCEED = "proceed"
    LIGHT_CONFIRM = "light_confirm"
    CLARIFY = "clarify"
    TYPE_FALLBACK = "type_fallback"


class DecisionResult(BaseModel):
    action: DecisionAction
    interpretation: InterpretationOutput
    spoken_prompt: Optional[str] = None
    clarifications_used: int = 0
    is_unclear_turn: bool = False


class InterpreterService:
    """
    Language Handling & Decision Policy Engine (SPEC.md §9).
    Translates code-mixed speech into normalized English and executes threshold-based decision policy.
    """

    async def interpret_utterance(
        self,
        current_question: str,
        raw_transcript: str,
        stt_confidence: float = 0.9,
        detected_language: str = "en",
        recent_context: Optional[str] = None,
    ) -> InterpretationOutput:
        """Call LLM fast tier to parse and normalize candidate utterance."""
        prompt = get_interpreter_prompt(
            current_question=current_question,
            raw_transcript=raw_transcript,
            stt_confidence=stt_confidence,
            detected_language=detected_language,
            recent_context=recent_context,
        )

        try:
            return await llm_gateway.generate_json(
                messages=[LLMMessage(role="user", content=prompt)],
                schema=InterpretationOutput,
                tier=LLMTier.FAST,
                temperature=0.1,
            )
        except Exception as e:
            logger.warning(f"Interpreter LLM failed ({e}). Returning direct transcription.")
            return InterpretationOutput(
                normalized_text=raw_transcript,
                languages=[detected_language] if detected_language else ["en"],
                intent="answer",
                confidence=stt_confidence,
                claims=[],
            )

    def evaluate_decision_policy(
        self,
        interpretation: InterpretationOutput,
        stt_confidence: float,
        previous_clarifications: int = 0,
    ) -> DecisionResult:
        """
        Decision policy (SPEC.md §9.3):
        - confidence >= 0.75 -> PROCEED silently.
        - 0.45 <= confidence < 0.75 -> LIGHT_CONFIRM only if ambiguity could alter evaluation.
        - confidence < 0.45 -> CLARIFY (max 2 per question).
        - After 2 clarifications: offer typing fallback with ZERO score penalty.
        """
        # Weighted combined confidence
        combined_conf = (interpretation.confidence * 0.6) + (stt_confidence * 0.4)

        # 1. Max clarifications ceiling reached -> offer typing fallback
        if previous_clarifications >= settings.MAX_CLARIFICATIONS_PER_QUESTION:
            return DecisionResult(
                action=DecisionAction.TYPE_FALLBACK,
                interpretation=interpretation,
                spoken_prompt=(
                    "I seem to be having trouble hearing clearly. "
                    "You can type your answer in the box below, or let me know if you'd like to move on."
                ),
                clarifications_used=previous_clarifications,
                is_unclear_turn=True,  # Evaluator gives ZERO penalty for unclear turns
            )

        # 2. High confidence -> proceed silently
        if combined_conf >= settings.INTERPRETER_CONF_PROCEED:
            return DecisionResult(
                action=DecisionAction.PROCEED,
                interpretation=interpretation,
                clarifications_used=previous_clarifications,
            )

        # 3. Medium confidence -> light confirm if ambiguity exists
        if combined_conf >= settings.INTERPRETER_CONF_CLARIFY:
            if interpretation.needs_clarification or interpretation.ambiguities:
                hint = interpretation.clarification_hint or "that approach"
                return DecisionResult(
                    action=DecisionAction.LIGHT_CONFIRM,
                    interpretation=interpretation,
                    spoken_prompt=f"So you're saying that {hint} — right?",
                    clarifications_used=previous_clarifications + 1,
                )
            return DecisionResult(
                action=DecisionAction.PROCEED,
                interpretation=interpretation,
                clarifications_used=previous_clarifications,
            )

        # 4. Low confidence -> clarify politely
        hint = interpretation.clarification_hint or "Could you clarify what you mean by that?"
        return DecisionResult(
            action=DecisionAction.CLARIFY,
            interpretation=interpretation,
            spoken_prompt=f"Could you explain that part again? {hint}",
            clarifications_used=previous_clarifications + 1,
        )


interpreter_service = InterpreterService()
