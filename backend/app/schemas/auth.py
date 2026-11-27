import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    # Student logs in with USN; faculty/admin with email
    identifier: str = Field(..., description="USN for students or institutional email for faculty/admin")
    password: str = Field(..., min_length=8)


class StudentActivateRequest(BaseModel):
    usn: str = Field(..., description="Student University Seat Number")
    activation_code: Optional[str] = Field(None, description="Optional one-time activation code")
    password: str = Field(..., min_length=8, description="Chosen account password")


class FacultyRegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr = Field(...)
    department: str = Field(..., min_length=2, max_length=128)
    password: str = Field(..., min_length=8)


class UserResponse(BaseModel):
    id: uuid.UUID | str
    role: str
    name: str
    email: Optional[str] = None
    usn: Optional[str] = None
    status: str
    department: Optional[str] = None
    year: Optional[int] = None
    photo_path: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StatusResponse(BaseModel):
    id: str
    name: str
    role: str
    status: str
    message: str
