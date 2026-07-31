from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID

from ai_interview_platform.infrastructure.database.models import (
    MockFeedbackModel,
    MockInterviewModel,
    MockQuestionModel,
)


class MockInterviewRepository(ABC):
    @abstractmethod
    async def create_mock_interview(
        self, candidate_id: UUID, job_role: str, question_count: int, resume_url: str | None = None
    ) -> MockInterviewModel:
        """Create a new candidate mock interview record."""

    @abstractmethod
    async def get_candidate_mock_interviews(
        self, candidate_id: UUID
    ) -> list[MockInterviewModel]:
        """Fetch all mock interviews belonging to a candidate."""

    @abstractmethod
    async def get_mock_interview(
        self, mock_id: UUID, candidate_id: UUID
    ) -> MockInterviewModel | None:
        """Fetch a specific mock interview by id ensuring candidate ownership."""

    @abstractmethod
    async def save_mock_questions(
        self, mock_id: UUID, question_texts: list[str]
    ) -> list[MockQuestionModel]:
        """Save generated questions for a mock interview."""

    @abstractmethod
    async def save_mock_answer_and_evaluate(
        self,
        mock_id: UUID,
        question_id: UUID,
        candidate_answer: str,
        expected_answer: str,
        score: float,
        feedback: str,
    ) -> MockQuestionModel:
        """Save candidate's answer, expected answer, score /10, and evaluation feedback."""

    @abstractmethod
    async def finalize_mock_interview(
        self, mock_id: UUID, overall_analysis: dict[str, Any]
    ) -> MockInterviewModel:
        """Calculate backend average final_score /10 and save overall analysis."""

    @abstractmethod
    async def save_mock_feedback(
        self, mock_id: UUID, candidate_id: UUID, rating: int, comment: str | None = None
    ) -> MockFeedbackModel:
        """Save feedback submitted for a completed candidate mock interview."""
