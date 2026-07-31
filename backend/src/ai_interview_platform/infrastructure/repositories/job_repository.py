from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_interview_platform.domain.entities.candidate import Candidate
from ai_interview_platform.domain.entities.job import Job
from ai_interview_platform.domain.interfaces.job_repository import JobRepository
from ai_interview_platform.infrastructure.database.models import CandidateModel, JobModel
from ai_interview_platform.infrastructure.repositories.mappers import (
    candidate_model_to_entity,
    job_model_to_entity,
)


class SqlAlchemyJobRepository(JobRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        title: str,
        description: str,
        match_threshold: int,
        num_questions: int = 10,
    ) -> Job:
        model = JobModel(
            title=title,
            description=description,
            match_threshold=match_threshold,
            num_questions=num_questions,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return job_model_to_entity(model)

    async def list_all(self) -> list[Job]:
        result = await self._session.execute(
            select(JobModel).order_by(JobModel.created_at.desc())
        )
        return [job_model_to_entity(model) for model in result.scalars().all()]

    async def get_by_id(self, job_id: UUID) -> Job | None:
        result = await self._session.execute(
            select(JobModel).where(JobModel.id == job_id)
        )
        model = result.scalar_one_or_none()
        if model is None:
            return None
        return job_model_to_entity(model)

    async def get_candidates_for_job(self, job_id: UUID) -> list[Candidate]:
        result = await self._session.execute(
            select(CandidateModel)
            .where(CandidateModel.job_id == job_id)
            .order_by(CandidateModel.created_at.desc())
        )
        return [candidate_model_to_entity(model) for model in result.scalars().all()]

