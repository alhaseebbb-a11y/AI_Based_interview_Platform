from abc import ABC, abstractmethod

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
