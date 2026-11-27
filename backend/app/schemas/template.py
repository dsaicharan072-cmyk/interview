from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class TemplateCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    domain: str = Field(..., pattern="^(dsa|web)$")
    topics: List[str] = Field(..., min_length=1)
    difficulty: str = Field(..., pattern="^(easy|medium|hard)$")
    seniority: str = Field(..., pattern="^(fresher|junior|mid)$")
    question_budget: int = Field(default=4, ge=3, le=6)
    focus_notes: Optional[str] = Field(None, max_length=500)
    available_from: Optional[datetime] = None
    available_until: Optional[datetime] = None


class TemplateUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    domain: Optional[str] = Field(None, pattern="^(dsa|web)$")
    topics: Optional[List[str]] = Field(None, min_length=1)
    difficulty: Optional[str] = Field(None, pattern="^(easy|medium|hard)$")
    seniority: Optional[str] = Field(None, pattern="^(fresher|junior|mid)$")
    question_budget: Optional[int] = Field(None, ge=3, le=6)
    focus_notes: Optional[str] = Field(None, max_length=500)
    available_from: Optional[datetime] = None
    available_until: Optional[datetime] = None


class TemplateResponse(BaseModel):
    id: str
    classroom_id: str
    created_by: str
    author_name: Optional[str] = None
    title: str
    domain: str
    topics: List[str]
    difficulty: str
    seniority: str
    question_budget: int
    focus_notes: Optional[str] = None
    available_from: Optional[datetime] = None
    available_until: Optional[datetime] = None
    status: str
    published_at: Optional[datetime] = None
    version: int
    created_at: datetime
    sessions_count: int = 0
    completed_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class QuestionPreviewRequest(BaseModel):
    domain: str = Field(..., pattern="^(dsa|web)$")
    topics: List[str] = Field(..., min_length=1)
    difficulty: str = Field(..., pattern="^(easy|medium|hard)$")
    seniority: str = Field(default="fresher", pattern="^(fresher|junior|mid)$")
    focus_notes: Optional[str] = Field(None, max_length=500)


class QuestionPreviewResponse(BaseModel):
    title: str
    domain: str
    topic: str
    difficulty: str
    kind: str
    statement: str
    input_format: Optional[str] = None
    output_format: Optional[str] = None
    examples: List[Dict[str, Any]] = []
    constraints: List[str] = []
    starter_code: Dict[str, str] = {}
    rubric_snippet: Dict[str, Any] = {}


class StudentResultItem(BaseModel):
    student_id: str
    student_name: str
    student_usn: str
    photo_path: Optional[str] = None
    status: str  # not_started | in_progress | completed | abandoned
    session_id: Optional[str] = None
    overall_score: Optional[float] = None
    recommendation: Optional[str] = None
    scores: Optional[Dict[str, Any]] = None
    integrity_flags: int = 0
    integrity_breakdown: Dict[str, int] = {}
    completed_at: Optional[datetime] = None


class TemplateAnalyticsResponse(BaseModel):
    template: TemplateResponse
    total_enrolled: int
    completed_count: int
    in_progress_count: int
    not_started_count: int
    completion_rate: float
    average_score: Optional[float] = None
    dimension_averages: Dict[str, float] = {}
    weakest_topics: List[Dict[str, Any]] = []
    integrity_flag_summary: Dict[str, int] = {}
    results: List[StudentResultItem] = []


class TopicCatalogueResponse(BaseModel):
    dsa_topics: List[str]
    web_topics: List[str]
    dsa_languages: List[str]
    web_technologies: List[str]
    difficulties: List[str]
    seniorities: List[str]
    budget_range: Dict[str, int]
