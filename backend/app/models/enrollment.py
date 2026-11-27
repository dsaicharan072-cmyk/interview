import uuid
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import GUID, Base
from app.models.base import TimestampMixin


class Enrollment(Base, TimestampMixin):
    __tablename__ = "enrollments"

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
    student_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,  # A student belongs to at most one active classroom
        index=True,
    )

    # Relationships
    classroom: Mapped["Classroom"] = relationship("Classroom", back_populates="enrollments")
    student: Mapped["User"] = relationship("User", back_populates="enrollment")

    __table_args__ = (
        UniqueConstraint("classroom_id", "student_id", name="uq_enrollments_classroom_student"),
    )
