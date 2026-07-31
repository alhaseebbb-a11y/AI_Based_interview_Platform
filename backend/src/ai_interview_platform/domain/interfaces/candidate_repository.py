from abc import ABC, abstractmethod
from uuid import UUID

from ai_interview_platform.domain.entities.candidate import Candidate
from ai_interview_platform.domain.enums import CandidateStatus, ProctorEventType


class CandidateRepository(ABC):
    @abstractmethod
    async def create(
        self,
        job_id: UUID,
        name: str,
        email: str,
        resume_url: str | None = None,
        status: CandidateStatus = CandidateStatus.PENDING,
    ) -> Candidate:
        """Create a new candidate record."""

    @abstractmethod
    async def get_by_id(self, candidate_id: UUID) -> Candidate | None:
        """Fetch candidate by identifier."""

    @abstractmethod
    async def update_status(
        self, candidate_id: UUID, status: CandidateStatus
    ) -> Candidate:
        """Update candidate status."""

    @abstractmethod
    async def save_questions(
        self, job_id: UUID, candidate_id: UUID, questions: list[str]
    ) -> None:
        """Save generated questions for a candidate."""

    @abstractmethod
    async def get_questions(self, candidate_id: UUID) -> list[str]:
        """Fetch questions for a candidate."""

    @abstractmethod
    async def get_questions_with_ids(self, candidate_id: UUID) -> list[dict]:
        """Fetch question objects with UUIDs and order index."""

    @abstractmethod
    async def log_proctoring_event(
        self, candidate_id: UUID, event_type: ProctorEventType
    ) -> int:
        """Log a proctoring violation and return cumulative event count."""

    @abstractmethod
    async def save_answer(
        self, candidate_id: UUID, question_id: UUID, answer_text: str
    ) -> None:
        """Save a candidate answer response."""

    @abstractmethod
    async def update_media_url(
        self, candidate_id: UUID, media_url: str
    ) -> Candidate:
        """Save candidate WebRTC media recording URL."""

    @abstractmethod
    async def save_answer_evaluation(
        self, candidate_id: UUID, question_id: UUID, ai_score: float, ai_feedback: str
    ) -> None:
        """Save LLM evaluation score and feedback for a response."""

    @abstractmethod
    async def get_candidate_responses(self, candidate_id: UUID) -> list[dict]:
        """Fetch candidate answer responses with AI scores and feedback."""

    @abstractmethod
    async def finalize_candidate_score(self, candidate_id: UUID) -> float:
        """Calculate normalized final score and mark candidate as COMPLETED."""

    @abstractmethod
    async def save_feedback(
        self, candidate_id: UUID, rating: int, comment: str | None = None
    ) -> dict:
        """Save candidate feedback rating and optional comment."""

    @abstractmethod
    async def get_feedback(self, candidate_id: UUID) -> dict | None:
        """Fetch candidate feedback if submitted."""



