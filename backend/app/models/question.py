import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import GUID, Base


class Question(Base):
    __tablename__ = "questions"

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
    kind: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )  # 'concept'|'dsa_code'|'web_html_css'|'web_js'|'web_react'|'web_node_express'|'web_mongo'
    topic: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    difficulty: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )
    problem_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID,
        nullable=True,
    )
    hints_used: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    clarifications_used: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    session: Mapped["InterviewSession"] = relationship("InterviewSession", back_populates="questions")
    submissions: Mapped[list["Submission"]] = relationship(
        "Submission",
        back_populates="question",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint(
            "kind IN ('concept', 'dsa_code', 'web_html_css', 'web_js', 'web_react', 'web_node_express', 'web_mongo')",
            name="ck_questions_valid_kind",
        ),
    )
