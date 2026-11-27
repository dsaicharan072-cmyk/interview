import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import CheckConstraint, DateTime, Integer, String, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import GUID, Base
from app.models.base import TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        primary_key=True,
        default=uuid.uuid4,
    )
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )  # 'admin' | 'faculty' | 'student'
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
        index=True,
    )
    usn: Mapped[Optional[str]] = mapped_column(
        String(64),
        unique=True,
        nullable=True,
        index=True,
    )
    password_hash: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="pending_approval",
        index=True,
    )  # 'pending_approval' | 'active' | 'rejected' | 'disabled' | 'awaiting_activation'

    department: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
    )
    year: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )  # 1 to 4 for students
    photo_path: Mapped[Optional[str]] = mapped_column(
        String(512),
        nullable=True,
    )

    activation_code_hash: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )
    activation_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    failed_logins: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    locked_until: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    enrollment: Mapped[Optional["Enrollment"]] = relationship(
        "Enrollment",
        back_populates="student",
        uselist=False,
        cascade="all, delete-orphan",
    )
    faculty_slots: Mapped[list["ClassroomFaculty"]] = relationship(
        "ClassroomFaculty",
        back_populates="faculty",
        cascade="all, delete-orphan",
    )
    sessions: Mapped[list["InterviewSession"]] = relationship(
        "InterviewSession",
        back_populates="student",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('admin', 'faculty', 'student')",
            name="ck_users_valid_role",
        ),
        CheckConstraint(
            "status IN ('pending_approval', 'active', 'rejected', 'disabled', 'awaiting_activation')",
            name="ck_users_valid_status",
        ),
        CheckConstraint(
            "year IS NULL OR (year >= 1 AND year <= 4)",
            name="ck_users_valid_year",
        ),
    )
