from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class MockInterviewCreate(BaseModel):
    job_role: str = Field(..., min_length=2, max_length=200)
    question_count: int = Field(default=5)


class MockAnswerSubmit(BaseModel):
    answer_text: str = Field(..., min_length=1)


class MockQuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    question_number: int
    question_text: str
    candidate_answer: str | None = None
    expected_answer: str | None = None
    ai_score: float | None = None
    ai_feedback: str | None = None


class MockFeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    mock_interview_id: UUID
    candidate_id: UUID
    rating: int
    comment: str | None = None
    created_at: datetime


class MockInterviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    candidate_id: UUID
    job_role: str
    question_count: int
    status: str
    final_score: float | None = None
    created_at: datetime
    completed_at: datetime | None = None


class MockInterviewDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    candidate_id: UUID
    job_role: str
    question_count: int
    status: str
    final_score: float | None = None
    strengths: str | None = None
    areas_to_improve: str | None = None
    recommended_prep: str | None = None
    overall_performance: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    questions: list[MockQuestionResponse] = []
    feedback: MockFeedbackResponse | None = None


class MockFeedbackCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)
