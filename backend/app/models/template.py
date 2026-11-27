import uuid
from datetime import datetime
from typing import Any, Optional
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import GUID, Base
from app.models.base import TimestampMixin


class InterviewTemplate(Base, TimestampMixin):
    __tablename__ = "interview_templates"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        primary_key=True,
        default=uuid.uuid4,
    )
    classroom_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("classrooms.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    domain: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )  # 'dsa' | 'web'
    topics: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )
    difficulty: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )  # 'easy' | 'medium' | 'hard'
    seniority: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )  # 'fresher' | 'junior' | 'mid'
    question_budget: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=4,
    )  # 3 to 6
    focus_notes: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )
    available_from: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    available_until: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="draft",
        index=True,
    )  # 'draft' | 'published' | 'archived'
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    # Relationships
    classroom: Mapped["Classroom"] = relationship("Classroom", back_populates="templates")
    author: Mapped["User"] = relationship("User")
    sessions: Mapped[list["InterviewSession"]] = relationship("InterviewSession", back_populates="template")

    __table_args__ = (
        CheckConstraint("domain IN ('dsa', 'web')", name="ck_templates_valid_domain"),
        CheckConstraint("difficulty IN ('easy', 'medium', 'hard')", name="ck_templates_valid_difficulty"),
        CheckConstraint("seniority IN ('fresher', 'junior', 'mid')", name="ck_templates_valid_seniority"),
        CheckConstraint("question_budget >= 3 AND question_budget <= 6", name="ck_templates_valid_budget"),
        CheckConstraint("status IN ('draft', 'published', 'archived')", name="ck_templates_valid_status"),
    )
