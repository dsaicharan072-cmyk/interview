import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import GUID, Base


class Scorecard(Base):
    __tablename__ = "scorecards"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        primary_key=True,
        default=uuid.uuid4,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("interview_sessions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    scores: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )  # 5 dimensions: problem_solving, code_quality, communication, concept_knowledge, complexity_awareness
    overall_recommendation: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )  # 'Strong' | 'Good' | 'Borderline' | 'Needs Improvement'
    summary: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )  # strengths, improvement_areas, study_suggestions
    integrity_summary: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    model_info: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
    )

    # Relationship
    session: Mapped["InterviewSession"] = relationship("InterviewSession", back_populates="scorecard")

    __table_args__ = (
        CheckConstraint(
            "overall_recommendation IN ('Strong', 'Good', 'Borderline', 'Needs Improvement')",
            name="ck_scorecards_valid_recommendation",
        ),
    )
