from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field


class ClassroomCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=128)
    year: int = Field(..., ge=1, le=4)
    section: Optional[str] = Field(None, max_length=32)
    capacity: int = Field(..., gt=0, description="Strict maximum enrollment limit")


class FacultySlotResponse(BaseModel):
    id: str
    slot: int
    faculty_id: str
    faculty_name: str
    faculty_email: str


class ClassroomResponse(BaseModel):
    id: str
    name: str
    year: int
    section: Optional[str] = None
    capacity: int
    enrolled_count: int = 0
    faculty_slots: List[FacultySlotResponse] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AssignFacultyRequest(BaseModel):
    slot: int = Field(..., ge=1, le=2, description="Slot 1 or Slot 2")
    faculty_id: str = Field(..., description="UUID of approved faculty user")
