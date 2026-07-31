from abc import ABC, abstractmethod
from uuid import UUID

from ai_interview_platform.domain.entities.candidate import Candidate
from ai_interview_platform.domain.entities.job import Job


class JobRepository(ABC):
    @abstractmethod
    async def create(
        self,
        title: str,
        description: str,
        match_threshold: int,
        num_questions: int = 10,
    ) -> Job:
        """Persist a new job posting."""


    @abstractmethod
    async def list_all(self) -> list[Job]:
        """Return all jobs ordered by newest first."""

    @abstractmethod
    async def get_by_id(self, job_id: UUID) -> Job | None:
        """Return a job by identifier."""

    @abstractmethod
    async def get_candidates_for_job(self, job_id: UUID) -> list[Candidate]:
        """Return all candidates for a specific job."""

