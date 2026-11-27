from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ActivationCodeItem(BaseModel):
    usn: str
    name: str
    activation_code: str


class CSVUploadResult(BaseModel):
    total_rows: int
    imported_count: int
    over_capacity: bool = False
    errors: List[str] = []
    codes: List[ActivationCodeItem] = []


class StudentCardResponse(BaseModel):
    id: str
    name: str
    usn: str
    year: Optional[int] = None
    section: Optional[str] = None
    photo_path: Optional[str] = None
    status: str
    latest_score: Optional[float] = None
    latest_recommendation: Optional[str] = None
    latest_interview_status: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(..., description="Current password")
    new_password: str = Field(..., min_length=8, description="New password (minimum 8 characters)")


class PracticeSetupValidateRequest(BaseModel):
    domain: str = Field(..., pattern="^(dsa|web)$", description="Domain: dsa or web")
    topics: List[str] = Field(..., min_length=1, description="List of topics")
    difficulty: str = Field(..., pattern="^(easy|medium|hard)$", description="Difficulty: easy, medium, hard")
    seniority: str = Field(default="fresher", pattern="^(fresher|junior|mid)$", description="Seniority level")
    question_budget: int = Field(default=4, ge=3, le=6, description="Total question count (3 to 6)")


class StudentProfileResponse(BaseModel):
    id: str
    name: str
    usn: str
    email: Optional[str] = None
    role: str
    department: Optional[str] = None
    year: Optional[int] = None
    photo_url: Optional[str] = None
    classroom: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


class StudentClassroomTemplateItem(BaseModel):
    id: str
    title: str
    domain: str
    topics: List[str]
    difficulty: str
    seniority: str
    question_budget: int
    focus_notes: Optional[str] = None
    version: int = 1
    status: str = "not_started"  # 'not_started' | 'in_progress' | 'completed'
    can_resume: bool = False
    session_id: Optional[str] = None
    scorecard_id: Optional[str] = None
    overall_score: Optional[float] = None
    overall_recommendation: Optional[str] = None
    available_from: Optional[datetime] = None
    available_until: Optional[datetime] = None
    is_available_now: bool = True

    model_config = ConfigDict(from_attributes=True)


class StudentClassroomResponse(BaseModel):
    enrolled: bool
    classroom: Optional[Dict[str, Any]] = None
    templates: List[StudentClassroomTemplateItem] = []


class StudentScorecardItem(BaseModel):
    id: str
    session_id: str
    mode: str
    template_title: Optional[str] = None
    domain: str = "dsa"
    overall_score: Optional[float] = None
    overall_recommendation: Optional[str] = None
    scores: Dict[str, Any] = {}
    summary: Dict[str, Any] = {}
    generated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
