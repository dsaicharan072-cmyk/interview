import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import GUID, Base


class Turn(Base):
    __tablename__ = "turns"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    idx: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    speaker: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )  # 'ai' | 'candidate' | 'system'
    text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    normalized_text: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    language_detected: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True,
    )
    stt_confidence: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
    )
    interpretation: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
    )
    question_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID,
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship
    session: Mapped["InterviewSession"] = relationship("InterviewSession", back_populates="turns")

    __table_args__ = (
        CheckConstraint("speaker IN ('ai', 'candidate', 'system')", name="ck_turns_valid_speaker"),
        UniqueConstraint("session_id", "idx", name="uq_turns_session_idx"),
    )
