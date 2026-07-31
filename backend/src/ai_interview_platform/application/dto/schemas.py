from datetime import datetime
from typing import List
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from ai_interview_platform.application.services.sanitizer import sanitize_text
from ai_interview_platform.domain.enums import CandidateStatus, ProctorEventType


class JobCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=10)
    match_threshold: int = Field(default=65, ge=0, le=100)
    num_questions: int = Field(default=10, ge=1, le=50, description="Number of interview questions (1–50)")

    @field_validator("title", "description")
    @classmethod
    def sanitize_fields(cls, value: str) -> str:
        return sanitize_text(value)


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str
    match_threshold: int
    num_questions: int
    created_at: datetime
    interview_url: str


class CandidateApply(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr

    @field_validator("name")
    @classmethod
    def sanitize_name(cls, value: str) -> str:
        return sanitize_text(value)


class AnswerSubmit(BaseModel):
    question_id: UUID
    answer_text: str = Field(..., min_length=5)

    @field_validator("answer_text")
    @classmethod
    def sanitize_answer(cls, value: str) -> str:
        return sanitize_text(value)


class ProctorEventCreate(BaseModel):
    event_type: ProctorEventType


class LLMResumeScreening(BaseModel):
    match_score: int = Field(description="Score from 0 to 100 based on resume match")
    reason: str = Field(description="One sentence explaining the score")


class LLMQuestionGeneration(BaseModel):
    questions: List[str] = Field(description="Array of tailored interview questions")


class LLMAnswerEvaluation(BaseModel):
    score: float = Field(description="Float between 0.0 and 1.0 representing answer quality")
    feedback: str = Field(description="Brief explanation of what the candidate did well or missed")


class FeedbackCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5, description="Overall rating from 1 to 5 stars")
    comment: str | None = Field(default=None, max_length=1000, description="Optional candidate comment (max 1000 chars)")

    @field_validator("comment")
    @classmethod
    def sanitize_comment(cls, value: str | None) -> str | None:
        if value is None:
            return None
        sanitized = sanitize_text(value).strip()
        return sanitized if sanitized else None


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    candidate_id: UUID
    rating: int
    comment: str | None = None
    created_at: datetime


class CandidateStatusResponse(BaseModel):
    status: CandidateStatus


class CandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_id: UUID
    name: str
    email: EmailStr
    resume_url: str | None = None
    status: CandidateStatus
    final_score: float | None = None
    media_url: str | None = None
    created_at: datetime
    feedback: FeedbackResponse | None = None


class CandidateApplyResponse(BaseModel):
    candidate_id: UUID
    status: CandidateStatus
    match_score: int
    reason: str
    questions: List[str] = Field(default_factory=list)



