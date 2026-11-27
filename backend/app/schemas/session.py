import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class PracticeSessionCreate(BaseModel):
    domain: str = Field(..., pattern="^(dsa|web)$", description="Domain: dsa or web")
    topics: List[str] = Field(..., min_length=1, description="List of topics")
    difficulty: str = Field(..., pattern="^(easy|medium|hard)$", description="Difficulty level")
    seniority: str = Field(default="fresher", pattern="^(fresher|junior|mid)$", description="Seniority level")
    question_budget: int = Field(default=4, ge=3, le=6, description="Total question count (3 to 6)")


class StartPublishedSessionRequest(BaseModel):
    template_id: Optional[uuid.UUID] = Field(default=None, description="Target published template ID")


class SessionResumeRequest(BaseModel):
    pass


class SessionResponse(BaseModel):
    id: str
    student_id: str
    template_id: Optional[str] = None
    mode: str
    status: str
    config: Dict[str, Any] = {}
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    can_resume: bool = False
    is_published: bool = False
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class SessionResumeResponse(BaseModel):
    session_id: str
    status: str
    mode: str
    resumed: bool = True
