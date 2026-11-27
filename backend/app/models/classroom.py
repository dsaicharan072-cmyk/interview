import uuid
from typing import Optional
from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import GUID, Base
from app.models.base import TimestampMixin


class Classroom(Base, TimestampMixin):
    __tablename__ = "classrooms"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    year: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    section: Mapped[Optional[str]] = mapped_column(
        String(32),
        nullable=True,
    )
    capacity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    # Relationships
    faculty_slots: Mapped[list["ClassroomFaculty"]] = relationship(
        "ClassroomFaculty",
        back_populates="classroom",
        cascade="all, delete-orphan",
    )
    enrollments: Mapped[list["Enrollment"]] = relationship(
        "Enrollment",
        back_populates="classroom",
        cascade="all, delete-orphan",
    )
    templates: Mapped[list["InterviewTemplate"]] = relationship(
        "InterviewTemplate",
        back_populates="classroom",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint("capacity > 0", name="ck_classrooms_capacity_positive"),
        CheckConstraint("year >= 1 AND year <= 4", name="ck_classrooms_valid_year"),
        UniqueConstraint("name", "year", "section", name="uq_classrooms_name_year_section"),
    )


class ClassroomFaculty(Base, TimestampMixin):
    __tablename__ = "classroom_faculty"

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
    faculty_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    slot: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )  # Slot 1 or Slot 2

    # Relationships
    classroom: Mapped["Classroom"] = relationship("Classroom", back_populates="faculty_slots")
    faculty: Mapped["User"] = relationship("User", back_populates="faculty_slots")

    __table_args__ = (
        CheckConstraint("slot IN (1, 2)", name="ck_classroom_faculty_slot_valid"),
        UniqueConstraint("classroom_id", "slot", name="uq_classroom_faculty_slot"),
        UniqueConstraint("classroom_id", "faculty_id", name="uq_classroom_faculty_member"),
    )
