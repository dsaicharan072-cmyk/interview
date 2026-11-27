import uuid
from datetime import datetime
from typing import Any, Optional
from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, JSON, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import GUID, Base
from app.models.base import TimestampMixin


class InterviewSession(Base, TimestampMixin):
    __tablename__ = "interview_sessions"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        primary_key=True,
        default=uuid.uuid4,
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    template_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID,
        ForeignKey("interview_templates.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    mode: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="practice",
        index=True,
    )  # 'practice' | 'published'
    config: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="created",
        index=True,
    )  # 'created' | 'in_progress' | 'disconnected' | 'scoring' | 'completed' | 'abandoned' | 'error'

    plan: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    ended_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    languages_seen: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
    )
    llm_usage: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=True,
    )
    is_published: Mapped[bool] = mapped_column(
        default=False,
        nullable=False,
    )

    # Relationships
    student: Mapped["User"] = relationship("User", back_populates="sessions")
    template: Mapped[Optional["InterviewTemplate"]] = relationship("InterviewTemplate", back_populates="sessions")
    turns: Mapped[list["Turn"]] = relationship(
        "Turn",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="Turn.idx",
    )
    questions: Mapped[list["Question"]] = relationship(
        "Question",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="Question.idx",
    )
    submissions: Mapped[list["Submission"]] = relationship(
        "Submission",
        back_populates="session",
        cascade="all, delete-orphan",
    )
    integrity_events: Mapped[list["IntegrityEvent"]] = relationship(
        "IntegrityEvent",
        back_populates="session",
        cascade="all, delete-orphan",
    )
    scorecard: Mapped[Optional["Scorecard"]] = relationship(
        "Scorecard",
        back_populates="session",
        uselist=False,
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint(
            "mode IN ('practice', 'published')",
            name="ck_sessions_valid_mode",
        ),
        CheckConstraint(
            "status IN ('created', 'in_progress', 'disconnected', 'scoring', 'completed', 'abandoned', 'error')",
            name="ck_sessions_valid_status",
        ),
        # Crucial partial unique index from SPEC §5:
        # Exactly one published attempt per (student, template)
        Index(
            "uq_student_template_published_attempt",
            "student_id",
            "template_id",
            unique=True,
            postgresql_where=text("mode = 'published'"),
            sqlite_where=text("mode = 'published'"),
        ),
    )
