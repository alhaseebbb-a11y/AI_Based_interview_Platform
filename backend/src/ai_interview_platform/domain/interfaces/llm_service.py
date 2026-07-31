from abc import ABC, abstractmethod
from typing import Any

from ai_interview_platform.application.dto.schemas import (
    LLMAnswerEvaluation,
    LLMResumeScreening,
)


class LLMService(ABC):
    @abstractmethod
    async def screen_resume(
        self, job_description: str, resume_text: str
    ) -> LLMResumeScreening:
        """Screen a resume against a job description and return match_score and reason."""

    @abstractmethod
    async def generate_questions(
        self, job_description: str, resume_text: str, num_questions: int = 10
    ) -> list[str]:
        """Generate exactly num_questions tailored technical interview questions."""


    @abstractmethod
    async def evaluate_answer(
        self, job_description: str, question_text: str, answer_text: str
    ) -> LLMAnswerEvaluation:
        """Evaluate candidate answer quality returning score (0.0-1.0) and feedback."""

    @abstractmethod
    async def generate_mock_questions(
        self, job_role: str, resume_text: str, num_questions: int = 5
    ) -> list[str]:
        """Generate num_questions tailored to job_role and candidate resume."""

    @abstractmethod
    async def evaluate_mock_answer(
        self, job_role: str, question_text: str, answer_text: str
    ) -> dict[str, Any]:
        """Evaluate mock answer returning score (0-10), expected_answer, and feedback."""

    @abstractmethod
    async def generate_mock_overall_analysis(
        self, job_role: str, q_and_a_list: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Generate overall mock interview performance analysis."""
